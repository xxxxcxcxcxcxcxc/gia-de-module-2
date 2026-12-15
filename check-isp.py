#!/usr/bin/env python3
"""Read-only exam checks. Run on ISP with Python 3.8+."""
import argparse, tempfile, ipaddress, json, os, re, shlex, shutil, subprocess, sys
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

NODES=('hq_srv','br_srv','hq_cli','br_cli','hq_rtr','br_rtr','web')

def passwords(path):
    if path.stat().st_mode & 0o077:
        raise ValueError('Ограничь доступ: chmod 600 '+str(path))
    data=json.loads(path.read_text(encoding='utf8'))
    if not isinstance(data,dict): raise ValueError('Нужен JSON-объект')
    for key in NODES:
        value=data.get(key)
        if not isinstance(value,str) or not value or any(ch in value for ch in ('\r','\n','\x00')):
            raise ValueError('Заполни пароль для '+key)
    return data

def ssh_options(node, via=None):
    base=['ssh','-o','ConnectTimeout=6','-o','NumberOfPasswordPrompts=1',
          '-o','StrictHostKeyChecking=accept-new','-o','PreferredAuthentications=password',
          '-o','PasswordAuthentication=yes','-o','ControlMaster=no','-o','ControlPath=none']
    opts=['env','EXAM_NODE='+node]+base
    if via:
        jump,port,target=via
        proxy=['env','EXAM_NODE='+jump]+base+['-p',str(port),'-W','%h:%p',target]
        opts+=['-o','ProxyCommand='+shlex.join(proxy)]
    return opts

def prepare_ssh(directory,path):
    # Both ssh processes get the path and an independent node name, never a password.
    helper=Path(directory)/'askpass'
    helper.write_text('#!/bin/sh\nexec '+shlex.join([sys.executable,str(Path(__file__).resolve()),'--askpass'])+' "$@"\n')
    helper.chmod(0o700)
    os.environ.update(SSH_ASKPASS=str(helper),SSH_ASKPASS_REQUIRE='force',
                      DISPLAY='exam:0',EXAM_FILE=str(path.resolve()))

def askpass():
    if len(sys.argv)!=3 or not sys.argv[2].lower().rstrip().endswith('password:'):return 1
    try:
        key=os.environ['EXAM_NODE']
        if key not in NODES[:-1]:return 1
        print(passwords(Path(os.environ['EXAM_FILE']))[key])
    except (OSError,ValueError,KeyError):return 1
    return 0

counts=Counter()
problems=[]
def report(status,n,msg):
    counts[status]+=1
    if status in ('FAIL','SKIP'):
        problems.append((status,n,msg))
    print('[%s] №%s %s'%(status,n,msg),flush=True)

def run(cmd,stdin=None,timeout=12):
    try:
        p=subprocess.run(cmd,input=stdin,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                         encoding='utf8',errors='replace',timeout=timeout, start_new_session=True,
                         stdin=subprocess.DEVNULL if stdin is None else None)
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

def main(directory):
    p=argparse.ArgumentParser(description='Проверка модуля 2 на ISP')
    p.add_argument('--config',default=Path(__file__).with_name('stand.json'))
    p.add_argument('--full',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--quick',action='store_true',help='только ISP и HTTP')
    p.add_argument('--passwords',type=Path,help='путь к passwords.json')
    p.add_argument('--interactive',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--check-config',action='store_true',help='только проверить файл адресов')
    a=p.parse_args()
    try:c=config(a.config)
    except (OSError,ValueError,TypeError,KeyError,AssertionError) as e:
        print('Ошибка stand.json:',e);return 2
    path=a.passwords or Path(a.config).with_name('passwords.json')
    try:secrets=passwords(path)
    except (OSError,ValueError) as e:
        print('Ошибка файла паролей:',e);return 2
    if a.check_config: print('Адреса и пароли заполнены, формат корректен');return 0
    a.full=not a.quick
    if a.full:prepare_ssh(directory,path)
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
    proxy('web','hq',200,secrets['web'])
    if a.full:
        for side in ('hq','br'):
            router=c[side+'_rtr']
            srv=c['server_user']+'@'+router
            isp=c[side+'_isp']
            timecheck=(4,'выбран один из адресов ISP',f"chronyc -n sources | awk '$1 == \"^*\" {{print $2}}' | grep -Fx -e {c['hq_isp']} -e {c['br_isp']}")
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
                 (5,'три Linux-узла отвечают Ansible ping',"""cd /etc/ansible && o=$(timeout 45 ansible linux -m ping </dev/null 2>&1) && test "$(printf '%s\n' "$o" | grep -c '"ping": "pong"')" -eq 3 && ! printf '%s\n' "$o" | grep -Ei 'FAILED|UNREACHABLE'"""),
                 (6,'db и tespapp запущены',"""for x in db tespapp; do test "$(docker inspect -f '{{.State.Running}}' "$x")" = true || exit 1; done"""),
                 (6,'публикация 8000 на 8080','docker port tespapp 8000/tcp | grep -F :8080'),
                 (6,'test может открыть testdb',"""docker exec db sh -c 'MYSQL_PWD="$MARIADB_PASSWORD" mariadb -u test testdb -e "SELECT 1"'""")]
                for g in ('hq','br'):
                    checks.append((1,'группа '+g+' и 5 участников',f'''members=$(samba-tool group listmembers {g}) && for i in 1 2 3 4 5; do echo "$members" | grep -Fxi "{g}user$i" || exit 1; done'''))
            remote(srv,checks,ssh_options(side+'_srv')+['-p',str(c['ssh_port'])],True)
            cli=c['client_user']+'@'+c[side+'_cli']
            via=(side+'_srv',c['ssh_port'],srv) if c['jump'] else None
            opts=ssh_options(side+'_cli',via)
            cc=[timecheck,(1,'доменный пользователь виден','id '+side+'user1 || id '+side+'user1@au-team.irpo'),
                (3,'монтирование NFS с HQ-SRV','findmnt -rn -M /mnt/nfs -o SOURCE,FSTYPE,OPTIONS | grep -F "'+c['hq_srv']+':/raid/nfs nfs" | grep -w rw'),
                (3,'автомонтирование NFS','findmnt --fstab -M /mnt/nfs')]
            if side=='hq':
                cc.append((11,'Яндекс Браузер установлен','rpm -q yandex-browser-stable'))
                for site,key in [('web','hq_isp'),('docker','br_isp')]:
                    cc.append((9,'разрешение '+c[site],f"getent ahostsv4 {c[site]} | awk '{{print $1}}' | grep -Fx {c[key]}"))
            remote(cli,cc,opts,False)
            rc,o,e=run(ssh_options(side+'_rtr')+[c['router_user']+'@'+router,'show ntp status'],timeout=35)
            print(side.upper()+'-RTR:',(o or e).strip()[:420])
            report('MANUAL' if not rc and o.strip() else 'SKIP',4,'сверь синхронизацию EcoRouter и источник '+isp)
    print('Вручную: доступ Ansible к роутерам через ios_command, доменный вход, sudo, права экспорта и запись NFS, форма сайта, запуск браузера, отчёт.')
    print('Итог:',dict(counts))
    if problems:
        print('\nОшибки и пропущенные проверки:')
        for status,n,msg in problems:
            print('[%s] №%s %s'%(status,n,msg))
    else:
        print('\nОшибок и пропущенных проверок нет.')
    return 1 if counts['FAIL'] else 2 if counts['SKIP'] else 0
if __name__=='__main__':
    if sys.argv[1:2]==['--askpass']:sys.exit(askpass())
    with tempfile.TemporaryDirectory(prefix='exam-ssh-') as tmp:
        sys.exit(main(tmp))
