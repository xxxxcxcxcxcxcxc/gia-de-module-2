# Модуль 2. Сетевое администрирование

Практикум ГИА ДЭ ПУ • 09.02.06 • Версия 1.1

Задания идут по порядку. Внутри каждого шага указана машина. Если работаешь за одной консолью, используй указатель ниже. Номера заданий взяты из образца ГИА, команды адаптированы под Альт и EcoRouter из методички 2027 года.

[Скрипт проверки](check-isp.py) · [Адреса стенда](stand.json) · [PDF](Module-2.pdf) · [Word](Module-2.docx)

## Содержание

- [1. Домен au-team.irpo](#step-1)
- [2. RAID 0 и монтирование /raid](#step-2)
- [3. Общая папка NFS](#step-3)
- [4. Синхронизация времени](#step-4)
- [5. Ansible](#step-5)
- [6. Docker и MariaDB](#step-6)
- [7. Apache, PHP и MariaDB](#step-7)
- [8. Проброс HTTP и SSH](#step-8)
- [9. Обратный прокси Nginx](#step-9)
- [10. Веб-аутентификация](#step-10)
- [11. Яндекс Браузер](#step-11)
- [Проверка с ISP](#step-12)
- [Частые ошибки и решения](#step-13)

## Карта адресов и указатель по машинам

|Машина|IP на учебном стенде|Задания|
|---|---|---|
|ISP|172.16.1.1 и 172.16.2.1 /28|4, 8–10, проверка|
|HQ-RTR|172.16.1.2/28 • LAN 10.10.100.1/27 и 10.10.200.1/28|4, 5, 8|
|BR-RTR|172.16.2.2/28 • LAN сверить на стенде|4, 5, 8|
|HQ-SRV|10.10.100.2/27|2–5, 7, 8|
|BR-SRV|10.20.20.2 • маску сверить|1, 4–6, 8|
|HQ-CLI|10.10.200.2/28 • DHCP|1, 3–5, 7, 9–11|
|BR-CLI|10.20.30.2 • маску сверить|1, 3–6, 9|

## Перед началом

На Linux выполни команды ниже. На EcoRouter используй show ip interface brief и show running-config. Сверь маски, адреса шлюзов и существующие правила. В примерах .1 в сетях 172.16.x.0 принадлежит ISP, .2 — маршрутизатору.

```bash
hostname -f
ip -br -4 addr
ip route
lsblk -f
```

Исправь адреса в примерах и в stand.json рядом со скриптом. У клиентов DHCP адрес может меняться. Если настройка уже выполнена, начни с проверки. Не пересоздавай рабочий домен или массив.

Linux-команды настройки выполняй от root. Вход на серверы — sshuser, порт 2026, затем sudo -i. Пароли в тексте относятся только к учебному варианту.

<a name="step-1"></a>

## 1. Домен au-team.irpo

### BR-SRV • 10.20.20.2

Сначала проверь домен. Если первый запрос возвращает сведения об au-team.irpo, пропусти развёртывание. При ошибке сначала исключи остановленную службу и проблему DNS. Проверь время по заданию 4.

```bash
samba-tool domain info 127.0.0.1
samba-tool group list
samba-tool user list
```

### Только на чистом BR-SRV

Проверь, что hostname -f возвращает br-srv.au-team.irpo. Вариант ниже использует Alterator из методички. Если команды alteratorctl в образе нет, используй альтернативу на следующей странице. Выбери только один способ.

```bash
apt-get update
apt-get install -y alterator-service-samba-ad
alteratorctl services deploy service-samba-ad \
  --mode=create --realm=au-team.irpo \
  --netBiosName=au-team \
  --mode.create.adminPassword='P@ssw0rd' \
  --dnsSettings.dnsBackend=SAMBA_INTERNAL \
  --dnsSettings.forwarders.0=77.88.8.8
alteratorctl services start service-samba-ad
```

Укажи на самом контроллере DNS 127.0.0.1 через настройки сети. Внешний пересыльщик 77.88.8.8 замени доступным DNS, если стенд изолирован.

### Обе группы и десять пользователей

Выполни в Bash только для новых записей. Если часть уже существует, создай недостающих отдельно. Проверь состав обеих групп.

```bash
for g in hq br; do
  samba-tool group add "$g"
  for i in {1..5}; do
    u="${g}user$i"
    samba-tool user add "$u" 'P@ssw0rd'
    samba-tool group addmembers "$g" "$u"
  done
  samba-tool group listmembers "$g"
done
```

В каждой группе должны быть пять своих пользователей с номерами от 1 до 5.

### Клиенты домена и права sudo

### BR-SRV • 10.20.20.2 • альтернативная установка

Для чистого Альт без Alterator установи task-samba-dc. Проверь конфликты с bind, smb, nmb, krb5kdc и slapd. На рабочем контроллере этот блок пропусти. Не удаляй каталоги Samba.

```bash
apt-get install -y task-samba-dc
samba-tool domain provision --interactive
```

Для Realm введи AU-TEAM.IRPO, для Domain — AU-TEAM, роль dc, DNS SAMBA_INTERNAL. Задай доступный пересыльщик и пароль Administrator. Сохрани старый krb5.conf, если он есть, перед копированием.

```bash
cp -a /etc/krb5.conf /root/krb5.conf.before-ad
cp /var/lib/samba/private/krb5.conf /etc/krb5.conf
systemctl enable --now samba
```

### HQ-CLI • 10.10.200.2 и BR-CLI • 10.20.30.2

Оставь клиентов в своих подсетях. Укажи DNS 10.20.20.2 в активном профиле сети или через DHCP. Если на стенде другой DNS, он должен разрешать записи домена. Проверь DNS и время на каждом клиенте.

```bash
host -t SRV _ldap._tcp.au-team.irpo
host -t SRV _kerberos._udp.au-team.irpo
chronyc sources -n
apt-get install -y task-auth-ad-sssd
```

В ЦУС открой «Пользователи → Аутентификация → Домен Active Directory». Введи au-team.irpo, выбери SSSD, укажи Administrator и пароль контроллера. Примени, перезагрузи. Проверь вход hquser1 на HQ-CLI и bruser1 на BR-CLI.

### HQ-CLI • ограничение команд

Проверь getent group hq и реальные пути команд через type -P cat grep id. В visudo добавь правило для имени, которое вернул getent. Ниже пример для короткого имени. Если Альт ограничивает запуск sudo группой wheel, проверь действующую политику и отсутствие полного доступа у группы.

```text
%hq ALL=(root) /bin/cat, /bin/grep, /usr/bin/id
```

Под hquser1 выполни sudo -l, sudo id, sudo cat /etc/hostname и sudo grep root /etc/passwd. Команда sudo ls /root должна получить отказ. Проверь, что другие правила не дают полный доступ.

<a name="step-2"></a>

## 2. RAID 0 и монтирование /raid

### HQ-SRV • 10.10.100.2

> Сначала определи, что уже настроено. На твоём скриншоте vdb и vdc уже входят в md0, а /raid смонтирован. На таком стенде не повторяй создание и форматирование.

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
cat /proc/mdstat
mdadm --detail /dev/md0
findmnt /raid
```

### Только для двух пустых дополнительных дисков

> [!WARNING]
> Сверь размер каждого диска (1 ГБ) и отсутствие файловых систем и разделов. Команды ниже стирают данные выбранных устройств. Подставь свои имена. Не трогай системный vda или диск с нужными данными.

```bash
apt-get install -y mdadm parted
wipefs -n /dev/vdb /dev/vdc
mdadm --create /dev/md0 --level=0 --raid-devices=2 \
  /dev/vdb /dev/vdc
mdadm --detail --scan
```

Сохрани строку ARRAY для md0 из вывода в /etc/mdadm.conf один раз. В образце ГИА требуется раздел. В методичке встречается ext4 на всём md0. Для нового массива выполни требование образца.

```bash
parted -s /dev/md0 mklabel gpt mkpart primary ext4 1MiB 100%
partprobe /dev/md0
lsblk -f /dev/md0
mkfs.ext4 /dev/md0p1
mkdir -p /raid
blkid /dev/md0p1
```

Добавь в /etc/fstab одну строку с реальным UUID файловой системы. Если раздел называется иначе, используй имя из lsblk.

```text
UUID=ВСТАВЬ_UUID /raid ext4 defaults 0 2
```

Сохрани файл и выполни в терминале

```bash
systemctl daemon-reload
mount /raid
findmnt /raid
```

Успех — RAID0 из двух дисков, ext4 на разделе, точка /raid. Если уже работающий md0 не содержит раздела, отметь расхождение. Переразметка потребует отдельной копии данных и восстановления.

<a name="step-3"></a>

## 3. Общая папка NFS

### HQ-SRV • 10.10.100.2

Проверь findmnt /raid до создания каталога. Убедись, что каталог будет расположен на массиве. Для учебной общей папки ниже разрешена запись обычным пользователям в пределах экспорта с защитой чужих файлов от удаления.

```bash
apt-get install -y nfs-server nfs-utils
mkdir -p /raid/nfs
chmod 1777 /raid/nfs
vim /etc/exports
```

На BR-CLI посмотри ip -4 route и возьми маршрут непосредственно подключённой сети. Подставь его вместо BR_CIDR, включая маску. Для HQ подтверждена сеть 10.10.200.0/28. Добавь один экспорт без пробела между адресом и скобками.

```text
/raid/nfs 10.10.200.0/28(rw,sync,root_squash) BR_CIDR(rw,sync,root_squash)
```

Не оставляй BR_CIDR в файле. Если задание ограничивает доступ двумя конкретными клиентами, вместо сетей указывают их IP. В данном образце требуются обе клиентские сети.

```bash
systemctl enable --now nfs-server
exportfs -ra
exportfs -v
```

### HQ-CLI • 10.10.200.2 и BR-CLI • 10.20.30.2

На каждом клиенте установи утилиты и создай точку монтирования.

```bash
apt-get install -y nfs-utils nfs-clients
mkdir -p /mnt/nfs
vim /etc/fstab
```

Отдельная строка в /etc/fstab на обеих машинах

```text
10.10.100.2:/raid/nfs /mnt/nfs nfs defaults,_netdev 0 0
```

Сохрани файл и выполни в терминале

```bash
systemctl daemon-reload
mount /mnt/nfs
findmnt /mnt/nfs
```

Под обычным пользователем создай на HQ-CLI файл командой touch /mnt/nfs/from-hq. Проверь его на BR-CLI, затем повтори с from-br в обратном направлении. Удали только свои тестовые файлы. В отчёт внеси путь, подсети, режим rw и результаты проверки.

<a name="step-4"></a>

## 4. Синхронизация времени

### ISP • 172.16.1.1 и 172.16.2.1

Установи chrony, если он отсутствует. В /etc/chrony.conf оставь один выбранный внешний источник. Убери конкурирующие server и pool. В примере ISP видит адреса маршрутизаторов после NAT.

```bash
apt-get install -y chrony
vim /etc/chrony.conf
```

Фрагмент конфигурации ISP

```text
server ntp0.ntp-servers.net iburst prefer minstratum 4
local stratum 5
allow 172.16.1.0/28
allow 172.16.2.0/28
```

Если запросы приходят с исходных адресов LAN, добавь allow для реальных сетей этих клиентов. local stratum 5 задаёт резервный режим. При внешней синхронизации итоговый уровень зависит от источника. Проверь фактический Stratum и доступность источника.

После сохранения на ISP выполни

```bash
systemctl enable --now chronyd
systemctl restart chronyd
chronyc tracking
chronyc sources -n
```

### Linux-клиенты • оба сервера и обе станции

В /etc/chrony.conf каждого узла замени источники одной строкой своего офиса. На HQ-SRV и HQ-CLI используй первую строку, на BR-SRV и BR-CLI — вторую.

```text
server 172.16.1.1 iburst
server 172.16.2.1 iburst
```

Включи и перезапусти chronyd, как на ISP. Дождись метки ^* у своего ISP в chronyc sources -n. При stratum 5 у ISP подключённый клиент обычно показывает 6 в chronyc tracking.

### HQ-RTR • 172.16.1.2 и BR-RTR • 172.16.2.2

На HQ выполни блок ниже. На BR замени только адрес NTP на 172.16.2.1.

```text
enable
configure terminal
ntp server 172.16.1.1
end
write memory
show ntp status
```

<a name="step-5"></a>

## 5. Ansible

### BR-SRV • 10.20.20.2

На твоём стенде Ansible 2.9.27 уже установлен. Для нового стенда установи ansible и sshpass. Проверь версию и каталог конфигурации.

```bash
ansible --version
mkdir -p /etc/ansible
cd /etc/ansible
vim hosts
```

Содержимое /etc/ansible/hosts для проверенной адресации. На клиентах в итоговом файле был логин user. Уточни его через whoami. Если порт отличается, добавь ansible_port для нужного узла.

```ini
[linux]
HQ-SRV ansible_host=10.10.100.2 ansible_user=sshuser ansible_port=2026
HQ-CLI ansible_host=10.10.200.2 ansible_user=user
BR-CLI ansible_host=10.20.30.2 ansible_user=user
[linux:vars]
ansible_python_interpreter=/usr/bin/python3
[routers]
HQ-RTR ansible_host=172.16.1.2
BR-RTR ansible_host=172.16.2.2
[routers:vars]
ansible_user=net_admin
ansible_connection=network_cli
ansible_network_os=ios
```

Для Ansible 2.9 используй доступные плагины этой версии. В новых установках из методички нужны совместимые ansible.netcommon и cisco.ios. Проверь ansible-doc ios_command. Не обновляй работающий стенд без необходимости.

### Доступ и проверка

Один раз зайди по SSH на каждый адрес от того же пользователя BR-SRV, сверь отпечатки. Пример для сервера и проверка списка ниже.

```bash
ssh -p 2026 sshuser@10.10.100.2
```

После выхода через exit вернись в /etc/ansible и проверь узлы.

```bash
ansible-inventory --host HQ-SRV
ansible linux -m ping -k
ansible routers -m ios_command -a "commands='show version'" -k
ansible all -m ping
```

### BR-SRV • 10.20.20.2 • вход без запроса пароля

Ключ -k запрашивает один пароль для всего запуска. Для итоговой команды без -k настрой доступ по ключам или защищённые переменные отдельно для каждой группы. Не сохраняй реальные пароли в публикуемом inventory.

Для Linux проверь наличие открытого ключа у того пользователя BR-SRV, который запускает Ansible. Если ключа ещё нет, создай его командой ssh-keygen -t ed25519. Не перезаписывай существующий ключ. Для ключа с парольной фразой используй ssh-agent.

```bash
ssh-copy-id -p 2026 sshuser@10.10.100.2
ssh-copy-id user@10.10.200.2
ssh-copy-id user@10.20.30.2
```

Если маршрутизаторы используют общий пароль, можно хранить его через Ansible Vault. В /etc/ansible выполни mkdir -p group_vars, затем ansible-vault create group_vars/routers.yml. В редакторе задай ansible_password со значением пароля net_admin. Запускай с --ask-vault-pass или настрой защищённый источник пароля Vault для автоматической проверки.

Проверь ansible all -m ping. Цель образца — пять pong без предупреждений. Для network_cli ответ ping сам по себе недостаточен для подтверждения работы CLI. Проверь также show version из предыдущего раздела на обоих устройствах.

<a name="step-6"></a>

## 6. Docker и MariaDB

### BR-SRV • импорт двух образов

```bash
apt-get install -y docker-engine docker-compose-v2
systemctl enable --now docker
lsblk -f
mkdir -p /mnt/additional
mount -o ro /dev/sr0 /mnt/additional
```

Монтируй только свободный привод с Additional.iso. Если образ уже подключён, подставь его фактическую точку монтирования. На разных ВМ привод может быть sr0 или sr1.

```bash
cd /mnt/additional/docker
cat readme.txt
docker load -i site_latest.tar
docker load -i mariadb_latest.tar
docker images
mkdir -p /home/de
cd /home/de
vim compose.yaml
```

На стенде загружены site:latest и mariadb:10.11. PostgreSQL для этого варианта не нужен.

### BR-SRV · Docker Compose

В /home/de/compose.yaml используй два пробела на уровень. Имя tespapp сохранено буквально из образца. Внутреннюю сеть 172.30.57.0/24 замени при пересечении с существующей сетью. У базы и DB_HOST должен быть один IP.

```yaml
services:
  db:
    image: mariadb:10.11
    container_name: db
    restart: unless-stopped
    environment:
      MARIADB_DATABASE: testdb
      MARIADB_USER: test
      MARIADB_PASSWORD: "P@ssw0rd"
      MARIADB_RANDOM_ROOT_PASSWORD: "1"
    volumes:
      - db_data:/var/lib/mysql
    networks:
      exam_net:
        ipv4_address: 172.30.57.10
  app:
    image: site:latest
    container_name: tespapp
    restart: unless-stopped
    depends_on:
      - db
    ports:
      - "8080:8000"
    environment:
      DB_TYPE: maria
      DB_HOST: 172.30.57.10
      DB_NAME: testdb
      DB_PORT: "3306"
      DB_USER: test
      DB_PASS: "P@ssw0rd"
    networks:
      - exam_net
volumes:
  db_data:
networks:
  exam_net:
    ipam:
      config:
        - subnet: 172.30.57.0/24
```

Сохрани файл. В терминале из /home/de выполни

```bash
docker compose config -q
docker compose up -d
docker compose ps
curl -i http://localhost:8080/
```

На новом томе сохрани сгенерированный пароль root из логов db в защищённом месте. На BR-CLI открой http://10.20.20.2:8080 и проверь данные. Оба контейнера должны оставаться Up.

<a name="step-7"></a>

## 7. Apache, PHP и MariaDB

### HQ-SRV • 10.10.100.2

Образ монтируется отдельно на каждой машине. На HQ-SRV он был в /mnt/sr0. Если уже смонтирован, пропусти mount. Если webdb уже заполнена, проверь таблицы перед импортом.

```bash
apt-get update
apt-get install -y lamp-server
systemctl enable --now mariadb
lsblk -f
mkdir -p /mnt/sr0
mount -o ro /dev/sr0 /mnt/sr0
ls -l /mnt/sr0/web
mariadb -u root
```

В консоли MariaDB на чистой базе выполни

```sql
CREATE DATABASE webdb;
CREATE USER 'web'@'localhost' IDENTIFIED BY 'P@ssw0rd';
GRANT ALL PRIVILEGES ON webdb.* TO 'web'@'localhost';
EXIT;
```

В оболочке импортируй дамп. По запросу введи P@ssw0rd. На нашем ISO картинка называется logo.png. Если есть каталог images, скопируй и его через cp -r.

```bash
cd /mnt/sr0/web
mariadb -u web -p webdb < dump.sql
mariadb -u web -p webdb -e 'SELECT COUNT(*) FROM employees'
cp index.php logo.png /var/www/html/
vim /var/www/html/index.php
```

В начале файла замени значения четырёх переменных. Оставь исходный вызов mysqli и остальной код.

```php
$servername = "localhost";
$username = "web";
$password = "P@ssw0rd";
$dbname = "webdb";
```

Проверь сайт и сделай логическую копию базы. Проверь успешное завершение mariadb-dump и размер файла.

```bash
systemctl enable --now httpd2
curl -sS http://localhost/ | head
umask 077
mariadb-dump -u root --databases webdb > /root/webdb_backup.sql
```

### HQ-CLI • 10.10.200.2

Открой http://10.10.100.2/ и проверь таблицу сотрудников. Добавь и удали свою тестовую запись. В отчёт внеси Apache, порт 80, webdb, пользователя web, импорт и снимок сайта.

<a name="step-8"></a>

## 8. Проброс HTTP и SSH

На обоих маршрутизаторах проверь show running-config. Убедись, что со стороны ISP задан ip nat outside, а со стороны сервера — ip nat inside. Если нужные правила уже есть, переходи к проверке. В команде сначала указываются внутренний адрес и порт, затем внешний адрес и порт.

### HQ-RTR • 172.16.1.2 → HQ-SRV 10.10.100.2

```text
enable
configure terminal
ip nat source static tcp 10.10.100.2 80 172.16.1.2 8080
ip nat source static tcp 10.10.100.2 2026 172.16.1.2 2026
exit
write memory
```

### BR-RTR • 172.16.2.2 → BR-SRV 10.20.20.2

```text
enable
configure terminal
ip nat source static tcp 10.20.20.2 8080 172.16.2.2 8080
ip nat source static tcp 10.20.20.2 2026 172.16.2.2 2026
exit
write memory
```

На BR-RTR порт назначения 8080 принадлежит хосту Docker. Дальше Docker отправляет запрос в контейнер на 8000. В HQ Apache сразу слушает 80. SSH обоих серверов слушает 2026.

### ISP • проверка извне

```bash
curl -sS http://172.16.1.2:8080/ | head
curl -sS http://172.16.2.2:8080/ | head
ssh -p 2026 sshuser@172.16.1.2
```

На сервере проверь hostname -s, затем выйди через exit. Повтори для второго офиса.

```bash
ssh -p 2026 sshuser@172.16.2.2
```

|Проверка с ISP|Ожидаемый результат|
|---|---|
|172.16.1.2, порт 8080|Таблица сотрудников HQ|
|172.16.2.2, порт 8080|Страница студентов BR|
|SSH через два внешних адреса|hq-srv и br-srv соответственно|

Если curl вернул HTML с ошибкой базы, HTTP уже ответил. Продолжи диагностику на сервере приложения.

<a name="step-9"></a>

## 9. Обратный прокси Nginx

### ISP • 172.16.1.1 и 172.16.2.1

```bash
apt-get update
apt-get install -y nginx
vim /etc/nginx/sites-available.d/proxy.conf
```

Создай два виртуальных хоста. Имя из запроса определяет, на какой маршрутизатор Nginx отправит запрос.

```text
server {
    listen 80;
    server_name web.au-team.irpo;
    location / {
        proxy_pass http://172.16.1.2:8080;
    }
}
server {
    listen 80;
    server_name docker.au-team.irpo;
    location / {
        proxy_pass http://172.16.2.2:8080;
    }
}
```

Активируй файл один раз. На этом стенде в /etc/nginx/nginx.conf внутри http понадобилась строка server_names_hash_bucket_size 64; для размещения длинных имён. Если директива уже есть, измени её значение.

```bash
ln -s /etc/nginx/sites-available.d/proxy.conf /etc/nginx/sites-enabled.d/
nginx -t
```

Если синтаксис верный, запусти службу и проверь оба имени до включения авторизации.

```bash
systemctl enable --now nginx
systemctl reload nginx
curl -sS -H 'Host: web.au-team.irpo' http://localhost/ | head
curl -sS -H 'Host: docker.au-team.irpo' http://localhost/ | head
```

### HQ-CLI • 10.10.200.2 и при необходимости BR-CLI

Проверь getent hosts для каждого имени. Если разрешение не настроено, добавь две строки в /etc/hosts клиента. Для централизованной настройки используй соответствующие записи A на обслуживающем DNS.

```text
172.16.1.1 web.au-team.irpo
172.16.2.1 docker.au-team.irpo
```

Проверь результат в терминале

```bash
getent hosts web.au-team.irpo
getent hosts docker.au-team.irpo
```

В браузере открой оба имени по HTTP без :8080. Должны появиться две разные страницы.

<a name="step-10"></a>

## 10. Веб-аутентификация

### ISP • 172.16.1.1 • защита web.au-team.irpo

```bash
apt-get install -y apache2-htpasswd
htpasswd -c /etc/nginx/.htpasswd WEB
```

Дважды введи P@ssw0rd. Ключ -c создаёт файл заново. Для существующего файла обновляй запись командой htpasswd /etc/nginx/.htpasswd WEB без -c.

В /etc/nginx/sites-available.d/proxy.conf замени только location внутри блока web.au-team.irpo. Блок docker.au-team.irpo оставь открытым.

```nginx
location / {
    auth_basic "Authorization";
    auth_basic_user_file /etc/nginx/.htpasswd;
    proxy_pass http://172.16.1.2:8080;
}
```

После сохранения проверь и примени настройки

```bash
nginx -t && systemctl reload nginx
```

### HQ-CLI • 10.10.200.2 • три проверки

```bash
curl -i http://web.au-team.irpo/
curl -i -u WEB http://web.au-team.irpo/
curl -i http://docker.au-team.irpo/
```

Сначала ожидается 401 с запросом логина. Затем после ввода пароля WEB — 200 и страница сотрудников. Docker должен вернуть 200 без запроса пароля. Проверь поведение в приватном окне браузера, чтобы исключить сохранённый вход.

<a name="step-11"></a>

## 11. Яндекс Браузер

### HQ-CLI • Яндекс Браузер

В терминале графической сессии войди в root, установи пакет и вернись к обычному пользователю.

```bash
su -
apt-get update
apt-get install -y yandex-browser-stable
rpm -q yandex-browser-stable
exit
yandex-browser-stable &
```

Открой оба сайта и сохрани снимок запущенного браузера. Если пакет отсутствует, проверь репозитории учебного образа и доступность DNS.

### Что приложить к отчёту

Укажи параметры NFS (задание 3), Apache и MariaDB (7), результат установки браузера (11). Сохрани файл под именем ФамилияУчастникаМодуль2 с расширением редактора. Не включай снимки с паролями.

<a name="step-12"></a>

## Проверка с ISP

Скопируй в одну папку на ISP [check-isp.py](check-isp.py), [stand.json](stand.json) и [passwords.example.json](passwords.example.json). Нужны Python 3.8+, OpenSSH с поддержкой accept-new, curl и утилиты стенда. Запускай от root. Инструкция ниже заменяет команды запуска в PDF и Word версии 1.0.

После прогона скрипт повторяет ошибки и пропущенные проверки. Проверка Ansible выполняет ping для трёх Linux-узлов, предупреждения об интерпретаторе не считаются ошибкой. Доступ Ansible к маршрутизаторам проверь отдельно через `ios_command`. В проверке времени принимается выбранный источник с любым из двух адресов ISP, указанных в stand.json.

При первом запуске создай локальный файл паролей, если его ещё нет. Заполни семь полей. Для hq_srv и br_srv нужен пароль sshuser, для hq_cli и br_cli — пароль user, для hq_rtr и br_rtr — пароль net_admin, для web — пароль WEB. Логины и адреса меняются в stand.json. Не отправляй заполненный файл в Git.

```bash
test -e passwords.json || install -m 600 passwords.example.json passwords.json
chmod 600 passwords.json
vim passwords.json
vim stand.json
python3 check-isp.py --check-config
python3 check-isp.py
```

По умолчанию запускается полная проверка без вопросов. Для проверки только ISP и HTTP передай --quick. Путь к другому файлу паролей можно указать через --passwords. Сверь IP до первого запуска. OpenSSH автоматически запоминает новые ключи хостов и отклоняет изменившиеся. Если временный каталог смонтирован с noexec, задай TMPDIR на доступный для запуска приватный каталог.

В stand.json поправь IP всех восьми узлов и порты. Поля hq_marker и br_marker содержат текст, который должен быть на соответствующей странице. Если заголовок приложения другой, подставь узнаваемую строку из его HTML.

### Что происходит при запуске

Быстрый режим проверяет время ISP, Nginx, запись WEB, ответы серверов через NAT и оба имени через заданные адреса ISP. Адрес подставляется через curl --resolve. Фактическое разрешение имён на HQ-CLI проверяется отдельно. Пароль WEB берётся из локального JSON.

Полный режим добавляет SSH через порт 2026 на адреса маршрутизаторов. На серверах нужен sshuser с sudo -n. Для клиентов по умолчанию используется переход через свой сервер с SSH forwarding. Если ISP имеет прямой маршрут к клиентам, выставь "jump": false. При переходе используются разные пароли сервера и клиента. Пароли не передаются в аргументах SSH.

Скрипт на BR-SRV запускает Ansible от root без -k. Если вручную нужен пароль или Vault, повтори проверку на BR-SRV с нужными параметрами. На EcoRouter удалённое исполнение show ntp status может не поддерживаться. Тогда введи команду в консоли.

### Как читать итог

OK означает, что конкретная проверка прошла. FAIL означает несоответствие или ошибку команды. SKIP указывает на отсутствие доступа или пропущенный шаг. MANUAL требует оценки вывода. Код 1 — ошибки, 2 — пропуски или неверный конфиг, 0 — автоматические тесты прошли. Итог не заменяет оценку эксперта.

Вручную проверь вход обеих групп, запрет лишних sudo-команд, точные сети экспорта, создание файла NFS, сохранение данных после перезагрузки, запись через сайт, браузер и отчёт.

<a name="step-13"></a>

## Частые ошибки и решения

### Домен, диски и время

**Группа hq не найдена.** На HQ-CLI проверь getent group hq, затем getent group hq@au-team.irpo. Проверь DNS SRV, время и systemctl status sssd. Для входа в домен не нужно менять подсеть клиента.

**После загрузки нет /mnt/nfs.** Сначала проверь findmnt /raid на HQ-SRV и exportfs -v. Затем проверь сеть BR-CLI, путь в /etc/fstab и mount -av на клиенте. Не создавай массив повторно.

**Chrony не выбирает источник.** В chronyc sources -n ищи ^*. При ^? проверь адрес своего ISP, доступность UDP 123 и allow для адреса, с которого фактически приходит запрос.

### Ansible

**Connection refused.** Проверь порт 2026 у сервера и 22 у клиентов. На целевой Linux-машине выполни ss -lntp и systemctl status sshd.

**Host Key checking.** Проверь, куда ведёт inventory. В нашем случае было ansible_hosts вместо ansible_host. Сверь отпечаток при обычном входе от того же пользователя. Заглавная -F ищет запись, строчная -f задаёт имя файла ключа.

```bash
ansible-inventory --host HQ-SRV
ssh-keygen -F '[10.10.100.2]:2026'
ssh -p 2026 sshuser@10.10.100.2
```

**Unable to automatically determine host network os.** Проверь [routers:vars], написание ansible_network_os=ios и адреса .2. Убедись, что ansible-inventory --host HQ-RTR показывает все переменные группы.

### Docker Compose

**Additional property exam_net is not allowed.** Выровняй нижние volumes и networks с services по левому краю. Внутренние сети сервисов сохраняют отступы. Допустимое имя ключа — depends_on.

**No configured subnet contains the IP address.** Вместо 172.130.57.10 нужен 172.30.57.10 в сети 172.30.57.0/24. Сверь DB_HOST. Перед повторным запуском выполни docker compose config -q.

**Empty reply from server.** Сверь порты в docker compose ps. На этом образе нужен 8080:8000. После правок примени docker compose up -d. Простой restart не применяет изменённый compose.yaml.

### BR-SRV • приложение перезапускается

**В /home/de проверь docker compose logs --tail=40 app.** Код 1044 указывает на отсутствие доступа к базе, 1045 — на отказ при входе. У нас после правки Compose в старом томе отсутствовал пользователь test. Переменные инициализации применяются при создании базы на пустом томе.

```bash
docker compose exec db mariadb -u root -p
```

**Введи первоначальный root-пароль этого тома.** В MariaDB проверь запись. Если её нет, создай пользователя и выдай права только на testdb. Если запись есть, сначала сверь пароль приложения и Host.

```sql
SELECT User, Host FROM mysql.user WHERE User='test';
CREATE DATABASE IF NOT EXISTS testdb;
CREATE USER IF NOT EXISTS 'test'@'%' IDENTIFIED BY 'P@ssw0rd';
GRANT ALL PRIVILEGES ON testdb.* TO 'test'@'%';
EXIT;
```

**В Compose сверь DB_USER, DB_NAME и DB_PASS.** Примени изменения, проверь логи и страницу. Не удаляй том ради смены учётных данных.

### HQ-SRV • ошибка подключения к MariaDB

Если текст Connection failed вернулся через проброс, проверь базу непосредственно на HQ-SRV. Для Альт на нашем стенде журнал располагался внутри /var/lib/mysql/log.

```bash
systemctl status mysqld
journalctl -u mysqld.service -n 40 --no-pager
tail -n 30 /var/lib/mysql/log/*
df -h
```

**При ошибке Data structure corruption в ibdata1 останови службу.** Сохрани отдельную копию всего каталога данных и журналов. Не удаляй ibdata1. Проверь наличие исправного дампа и восстанавливай в чистый экземпляр по заданию 7. Дамп ISO не содержит твоих новых записей. После штатного reboot база на нашем стенде запустилась. Причина повреждения не установлена.

### ISP и клиенты • сайт не открывается

При server_names_hash_bucket_size: 32 задай 64 в http и проверь nginx -t. При 502 проверь оба адреса .2:8080 с ISP. Если getent hosts молчит, сверь записи на клиенте и написание getent. Код 401 до входа на web ожидаем. После входа проверь регистр WEB и доступность файла паролей для Nginx.
