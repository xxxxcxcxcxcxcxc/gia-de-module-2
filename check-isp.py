#!/usr/bin/env python3
"""Read-only exam checks. Run on ISP with Python 3.8+."""
import argparse, getpass, ipaddress, json, os, re, shlex, shutil, subprocess, sys
from pathlib import Path
from base64 import b64encode
from collections import Counter

def config(path):
    c=json.loads(Path(path).read_text(encoding='utf8'))
    for side in ('hq','br'):
        for role in ('isp','rtr','srv','cli'):
            ipaddress.IPv4Address(c[side+'_'+role])
        if not isinstance(c[side+'_marker'],str) or not c[side+'_marker']: raise ValueError(side)
    for k in ('web','docker','server_user','router_user','client_user'):
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',c[k]): raise ValueError(k)
    for k in ('ssh_port','http_port'):
        if type(c[k]) is not int or not 1<=c[k]<=65535: raise ValueError(k)
    if type(c['jump']) is not bool: raise ValueError('jump')
    return c

counts=Counter()
def report(status,n,msg):
    counts[status]+=1
    print('[%s] №%s %s'%(status,n,msg),flush=True)

def run(cmd,stdin=None,timeout=12):
    try:
        p=subprocess.run(cmd,input=stdin,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                         encoding='utf8',errors='replace',timeout=timeout)
        return p.returncode,p.stdout,p.stderr
    except (OSError,subprocess.TimeoutExpired) as e:
        return 125,'',str(e)[:160]

def http(label,n,url,marker='',expected=200,resolve=None,secret=None):
    cmd=['curl','-sS','--noproxy','*','--max-time','7','-w','\n%{http_code}']
    if resolve: cmd+=['--resolve',resolve]
    data=None
    if secret is not None:
        auth=b64encode(('WEB:'+secret).encode()).decode()
        cmd+=['--config','-']
        data='header = "Authorization: Basic '+auth+'"\n'
    rc,body,err=run(cmd+[url],data)
    page,_,code=body.rpartition('\n')
    good=not rc and code==str(expected) and marker.casefold() in page.casefold()
    report('OK' if good else 'FAIL',n,label+' · '+(err.strip()[:120] if rc else 'HTTP '+code+
           (' · нет текста «'+marker+'»' if marker and marker.casefold() not in page.casefold() else '')))

def remote(target,checks,opts,admin):
    # Only the constant checks below are executed. No password is stored.
    script='export LC_ALL=C\n'
    for i,(_,_,cmd) in enumerate(checks):
        script+="if ( "+cmd+" ) >/dev/null 2>&1; then echo OK"+str(i)+"; else echo BAD"+str(i)+"; fi\n"
    command='sudo -n bash -s' if admin else 'bash -s'
    rc,out,err=run(opts+[target,command],script,100)
    for i,(n,title,cmd) in enumerate(checks):
        lines=out.splitlines()
        status='OK' if 'OK'+str(i) in lines else 'FAIL' if 'BAD'+str(i) in lines else 'SKIP'
        report(status,n,target+' · '+title)
    if rc:print('  SSH / sudo:',err.strip()[-220:] or 'нет ответа')

def main():
    p=argparse.ArgumentParser(description='Проверка модуля 2 на ISP')
    p.add_argument('--config',default=Path(__file__).with_name('stand.json'))
    p.add_argument('--full',action='store_true',help='SSH к серверам, клиентам и EcoRouter')
    p.add_argument('--interactive',action='store_true',help='разрешить интерактивный SSH и запрос пароля WEB')
    p.add_argument('--check-config',action='store_true',help='только проверить файл адресов')
    a=p.parse_args()
    try:c=config(a.config)
    except (OSError,ValueError,TypeError,KeyError,AssertionError) as e:
        print('Ошибка stand.json:',e);return 2
    if a.check_config: print('Формат stand.json корректен');return 0
    for cmd in ['curl','ssh'] if a.full else ['curl']:
        if not shutil.which(cmd):print('Нет команды',cmd);return 2
    for n,title,cmd in [(4,'ISP · chronyd активен','systemctl is-active --quiet chronyd'),
       (4,'ISP · stratum 5',"chronyc tracking | grep -Eq '^Stratum[ ]*:[ ]*5$'"),
       (9,'ISP · nginx активен','systemctl is-active --quiet nginx'),
       (9,'ISP · nginx -t','nginx -t'),(10,'ISP · запись WEB',"grep -q '^WEB:' /etc/nginx/.htpasswd")]:
        rc,_,err=run(['bash','-c',cmd])
        report('OK' if not rc else 'FAIL',n,title+(' · '+err.strip()[-120:] if rc else ''))
    for side in ('hq','br'):
        url='http://%s:%s/'%(c[side+'_rtr'],c['http_port'])
        http(side.upper()+' · '+url,'7/8' if side=='hq' else '6/8',url,c[side+'_marker'])
    def proxy(site,side,code,secret=None):
        host=c[site]
        http(host,'9/10','http://'+host+'/',c[side+'_marker'] if code==200 else '',code,
             host+':80:'+c[side+'_isp'],secret)
    proxy('docker','br',200)
    proxy('web','hq',401)
    if a.interactive and sys.stdin.isatty():
        pw=getpass.getpass('Пароль WEB для проверки сайта (Enter — пропуск): ')
        if pw:proxy('web','hq',200,pw)
        else:report('SKIP',10,'вход WEB')
    else:report('SKIP',10,'вход WEB · нужен --interactive')
    if not a.full:
        report('SKIP','1–8,11','внутренние проверки и SSH · нужен --full')
    else:
        ssh=['ssh','-o','ConnectTimeout=6','-o','NumberOfPasswordPrompts=1',
             '-o','BatchMode='+('no' if a.interactive else 'yes')]
        for side in ('hq','br'):
            router=c[side+'_rtr']
            srv=c['server_user']+'@'+router
            isp=c[side+'_isp']
            timecheck=(4,'выбран ISP',f"chronyc -n sources | awk '$1 == \"^*\" {{print $2}}' | grep -Fx {isp}")
            checks=[(8,'SSH на нужный сервер',"test \"$(hostname -s | tr A-Z a-z)\" = "+side+'-srv'),
                    (8,'адрес сервера','ip -4 -o addr | grep -F " '+c[side+'_srv']+'/"'),timecheck]
            if side=='hq':
                checks += [(2,'md0 RAID0, два устройства',"test $(cat /sys/block/md0/md/level) = raid0 && test $(cat /sys/block/md0/md/raid_disks) = 2 && test $(ls /sys/block/md0/slaves | wc -l) = 2"),
                  (2,'раздел md0, ext4 на /raid',"findmnt -rn -M /raid -o SOURCE,FSTYPE | grep -E '^/dev/md0p[0-9]+ ext4$'"),
                  (2,'/raid в fstab','findmnt --fstab -M /raid'),
                  (3,'экспорт /raid/nfs','exportfs -v | grep -F /raid/nfs'),
                  (7,'Apache и MariaDB','systemctl is-active --quiet httpd2 && systemctl is-active --quiet mysqld'),
                  (7,'таблица сотрудников','mariadb -u root -e "SELECT COUNT(*) FROM webdb.employees"')]
            else:
                checks += [(1,'домен Samba','samba-tool domain info 127.0.0.1 | grep -Fi au-team.irpo'),
                 (5,'пять узлов в inventory',"""cd /etc/ansible && for h in HQ-SRV HQ-CLI BR-CLI HQ-RTR BR-RTR; do ansible all --list-hosts | grep -iw "$h" || exit 1; done"""),
                 (5,'пять pong без запросов и предупреждений',"""cd /etc/ansible && o=$(timeout 45 ansible all -m ping </dev/null 2>&1) && test "$(echo "$o" | grep -c pong)" -eq 5 && ! echo "$o" | grep -Ei 'WARNING|FAILED|UNREACHABLE'"""),
                 (6,'db и tespapp запущены',"""for x in db tespapp; do test "$(docker inspect -f '{{.State.Running}}' "$x")" = true || exit 1; done"""),
                 (6,'публикация 8000 на 8080','docker port tespapp 8000/tcp | grep -F :8080'),
                 (6,'test может открыть testdb',"""docker exec db sh -c 'MYSQL_PWD="$MARIADB_PASSWORD" mariadb -u test testdb -e "SELECT 1"'""")]
                for g in ('hq','br'):
                    checks.append((1,'группа '+g+' и 5 участников',f'''members=$(samba-tool group listmembers {g}) && for i in 1 2 3 4 5; do echo "$members" | grep -Fxi "{g}user$i" || exit 1; done'''))
            remote(srv,checks,ssh+['-p',str(c['ssh_port'])],True)
            cli=c['client_user']+'@'+c[side+'_cli']
            opts=ssh[:]
            if c['jump']:
                opts+=['-o','ProxyCommand='+shlex.join(ssh+['-p',str(c['ssh_port']),'-W','%h:%p',srv])]
            cc=[timecheck,(1,'доменный пользователь виден','id '+side+'user1 || id '+side+'user1@au-team.irpo'),
                (3,'монтирование NFS с HQ-SRV','findmnt -rn -M /mnt/nfs -o SOURCE,FSTYPE,OPTIONS | grep -F "'+c['hq_srv']+':/raid/nfs nfs" | grep -w rw'),
                (3,'автомонтирование NFS','findmnt --fstab -M /mnt/nfs')]
            if side=='hq':
                cc.append((11,'Яндекс Браузер установлен','rpm -q yandex-browser-stable'))
                for site,key in [('web','hq_isp'),('docker','br_isp')]:
                    cc.append((9,'разрешение '+c[site],f"getent ahostsv4 {c[site]} | awk '{{print $1}}' | grep -Fx {c[key]}"))
            remote(cli,cc,opts,False)
            rc,o,e=run(ssh+[c['router_user']+'@'+router,'show ntp status'],timeout=35)
            print(side.upper()+'-RTR:',(o or e).strip()[:420])
            report('MANUAL' if not rc and o.strip() else 'SKIP',4,'сверь синхронизацию EcoRouter и источник '+isp)
    print('Вручную: доменный вход, sudo, права экспорта и запись NFS, форма сайта, запуск браузера, отчёт.')
    print('Итог:',dict(counts))
    return 1 if counts['FAIL'] else 2 if counts['SKIP'] else 0
if __name__=='__main__':sys.exit(main())
