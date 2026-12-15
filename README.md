# Модуль 2. Сетевое администрирование

Практикум ГИА ДЭ ПУ • 09.02.06 • Альт Linux и EcoRouter • Модуль 2

[Проверка по машинам](CHECKLIST.md) · [Найти ошибку](#step-13) · [Скрипт ISP](check-isp.py) · [Адреса](stand.json)

Для первой настройки иди по заданиям 1–11. Если стенд уже работает, начни с [короткой проверки](CHECKLIST.md). Команды и имена соответствуют образцу ГИА ДЭ ПУ и учебному стенду. IP и имена интерфейсов сверь со своими ВМ.

**Частые ситуации**

- [Домен не видит пользователя](#fix-ad) · [Ошибка DNS после перезагрузки](#fix-dns)
- [Как подставить UUID без переписывания](#uuid) · [NFS выдаёт `Stale file handle`](#fix-stale)
- [Все пять `pong` с предупреждениями](#fix-python) · [Время берётся с другого адреса](#fix-time)
- [Контейнер перезапускается](#fix-docker-db) · [Сайт открылся с ошибкой базы](#fix-db) · [Прокси отвечает 502](#fix-proxy)

Актуальная инструкция находится на этой странице. [PDF](Module-2.pdf) и [Word](Module-2.docx) сохраняют исходную редакцию 1.0.

## Справочник команд по материалам

|Раздел|Что в нём разобрано|
|---|---|
|[Модуль 1. Сеть и адресация](NETWORK.md)|Linux, EcoRouter, IP-адреса, маршрутизация и проверка сети|
|[Модуль 2. Задания 1–5](COMMANDS.md)|Как читать команды, Samba, графический ЦУС, RAID, NFS, время, Ansible|
|[Модуль 2. Задания 6–11](SERVICES.md)|Docker, базы данных, Apache, NAT, Nginx и браузер|
|[Варианты экзамена и модуль 3](VARIANTS.md)|Чем отличаются материалы и какие команды относятся к следующим заданиям|

**Автомонтирование без ручного набора** — [RAID на HQ-SRV](#uuid) и [NFS на двух клиентах](#auto-nfs).

### По каким файлам учиться

- **«Образец задания для ГИА ДЭ ПУ»** задаёт требования, имена, номера заданий и состав отчёта. Если примеры расходятся, для этого стенда ориентируйся на образец.
- **«Настройка ip адресов ДЭ»** и **«МЕТОДИЧКА_примерная на 2027год»** дают схему, команды и примеры экранов. Для [сети](NETWORK.md#map) сопоставь интерфейсы по их назначению.
- **«Разбор ДЭ 2 МОДУЛЬ»** и **«Разбор ДЭ 2 МОДУЛЬ (1)»** совпадают. Команды разобраны один раз в разделах [1–5](COMMANDS.md) и [6–11](SERVICES.md).
- **Demo_Exam_090206-1-2026_SysNet_Admin** содержит другие варианты. См. [команды для сети из PDF](NETWORK.md#pdf-net) и [различия с образцом](VARIANTS.md). Повторяющиеся команды объединены, а опасные операции разобраны отдельно.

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

<a name="map"></a>

## Карта адресов и указатель по машинам

|Машина|IP на учебном стенде|Задания|
|---|---|---|
|ISP|172.16.1.1 и 172.16.2.1 /28|4, 8–10, проверка|
|HQ-RTR|172.16.1.2/28 • LAN 10.10.100.1/27 и 10.10.200.1/28|4, 5, 8|
|BR-RTR|172.16.2.2/28 • LAN сверить на стенде|4, 5, 8|
|HQ-SRV|10.10.100.2/27|2–5, 7, 8|
|BR-SRV|10.20.20.2 • маску сверить|1, 4–6, 8|
|HQ-CLI|10.10.200.2/28 • DHCP|1, 3–5, 7, 9–11|
|BR-CLI|10.20.30.2/28 • ens3 на стенде|1, 3–6, 9|

В образце модуль 2 использует отдельный преднастроенный стенд. На BR-CLI этого стенда подтверждена маска `/28`. В модуле 1 для сети BR-CLI предусмотрено до восьми адресов, например `10.20.30.0/29`. Всегда бери сеть из своего варианта. [Адресация модуля 1](NETWORK.md).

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

Проверь, что hostname -f возвращает br-srv.au-team.irpo. Этот вариант из методички 2027 выполняется в **терминале BR-SRV** через утилиту `alteratorctl`. [Графический ЦУС на клиентах](#gui-ad) понадобится после запуска контроллера. Если команды `alteratorctl` в образе нет, используй вариант с `samba-tool` ниже. Выбери только один способ.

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

### BR-SRV • 10.20.20.2 • альтернативная установка

Если на чистом сервере нет утилиты `alteratorctl`, используй пакет `task-samba-dc`. Проверь конфликты с bind, smb, nmb, krb5kdc и slapd. На рабочем контроллере этот блок пропусти. Не удаляй каталоги Samba.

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

### HQ-CLI • 10.10.200.2 и BR-CLI • 10.20.30.2

Оставь клиентов в своих подсетях. Укажи DNS 10.20.20.2 в активном профиле сети или через DHCP. Если на стенде другой DNS, он должен разрешать записи домена. Проверь DNS и время на каждом клиенте. Если DNS отвечает `NXDOMAIN`, сначала [сравни два запроса](#fix-dns).

```bash
host -t SRV _ldap._tcp.au-team.irpo
host -t SRV _kerberos._udp.au-team.irpo
chronyc -n sources
apt-get install -y task-auth-ad-sssd
```

<a name="gui-ad"></a>

### HQ-CLI и BR-CLI • ввод в домен через графический ЦУС

На каждой станции открой **Центр управления системой (Alterator)** через меню приложений Альт. Все действия в этом шаге выполняются в окне на рабочем столе.

1. Перейди в **Пользователи → Аутентификация → Домен Active Directory**.
2. Заполни поля по таблице. Если видишь выбор службы, укажи **SSSD (в единственном домене)**.
3. Нажми **Применить**. В появившемся диалоге введи `Administrator` и пароль администратора домена, дождись подтверждения.
4. Перезагрузи станцию. На экране входа выбери «Нет в списке?» или вход другим пользователем. Войди под своей доменной учётной записью из таблицы.

|Поле|HQ-CLI|BR-CLI|
|---|---|---|
|Домен|`au-team.irpo`|`au-team.irpo`|
|Рабочая группа|`AU-TEAM`|`AU-TEAM`|
|Имя компьютера|`hq-cli`|`br-cli`|
|Проверочный вход|`hquser1`|`bruser1`|
|Группа в выводе `id`|`hq`|`br`|

В терминале после входа выполни `id` без аргументов. Если короткое имя не распознаётся, попробуй `bruser1@au-team.irpo` или `hquser1@au-team.irpo`. [Окна ЦУС в руководстве Альт 10.4](https://docs.altlinux.org/ru-RU/domain/10.4/html/alt-domain-p10/alterator-auth.html) · [Что делать при ошибке](#fix-ad).

### HQ-CLI • ограничение команд

Проверь `getent group hq` и реальные пути команд через `type -P cat grep id`. В visudo добавь правило для имени, которое вернул getent. Ниже пример для короткого имени. Если Альт ограничивает запуск sudo группой wheel, проверь действующую политику и отсутствие полного доступа у группы.

```text
%hq ALL=(root) /bin/cat, /bin/grep, /usr/bin/id
```

Под hquser1 выполни sudo -l, sudo id, sudo cat /etc/hostname и sudo grep root /etc/passwd. Команда sudo ls /root должна получить отказ. Проверь, что другие правила не дают полный доступ.

<a name="step-2"></a>

## 2. RAID 0 и монтирование /raid

### HQ-SRV • 10.10.100.2

> Сначала определи, что уже настроено. Если `vdb` и `vdc` уже входят в `md0` и `/raid` смонтирован, проверь источник через `findmnt`. [Если источник — сам md0, смотри порядок переноса](#fix-raid).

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
```

Если видны сигнатуры, остановись и проверь назначение дисков. Только на пустых дисках создай массив.

```bash
mdadm --create /dev/md0 --level=0 --raid-devices=2 \
  /dev/vdb /dev/vdc
mdadm --detail --scan
```

Сохрани строку ARRAY для md0 из вывода в /etc/mdadm.conf один раз. В образце ГИА требуется раздел. В методичке встречается ext4 на всём md0. Для нового массива выполни требование образца.

```bash
parted -s /dev/md0 mklabel gpt mkpart primary ext4 1MiB 100%
partprobe /dev/md0
lsblk -f /dev/md0
```

Убедись, что под `md0` появился пустой раздел `md0p1`. Форматируй его только при первичной настройке.

```bash
mkfs.ext4 /dev/md0p1
mkdir -p /raid
```

<a name="uuid"></a>

### HQ-SRV • UUID в fstab без ручного ввода

`blkid` может показать сразу два идентификатора. Для ext4 возьми `UUID` файловой системы. Следующий блок проверяет тип, оставляет копию `fstab` и не добавляет вторую запись для `/raid`.

```bash
dev=/dev/md0p1
uuid=$(blkid -s UUID -o value "$dev")
if [ -n "$uuid" ] && [ "$(blkid -s TYPE -o value "$dev")" = ext4 ]; then
    line="UUID=$uuid /raid ext4 defaults 0 2"
    if findmnt --fstab -rn -M /raid; then
        printf 'Сверь существующую строку с этой:\n%s\n' "$line"
    else
        cp -a /etc/fstab "/root/fstab.before-raid-$(date +%s)" &&
            printf '\n%s\n' "$line" >> /etc/fstab
    fi
else
    echo 'Проверь имя раздела и ext4 через lsblk -f'
fi
```

Если уже есть старая строка, сохрани копию `cp -a /etc/fstab /root/fstab.before-edit` и замени только её в `nano /etc/fstab`. Для подстановки без переписывания можно удалить старую строку `/raid` в редакторе и повторить блок выше. Перед монтированием проверь результат.

```bash
findmnt --verify --verbose
findmnt --fstab --evaluate -M /raid
```

Исправь ошибки до перезагрузки. Ожидается одна запись `/dev/md0p1`, `ext4`. Если раздел уже подключён, `mount` можно пропустить.

```bash
systemctl daemon-reload
mountpoint -q /raid || mount /raid
findmnt -M /raid -o SOURCE,FSTYPE,TARGET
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

Сверь клиентские сети командой `ip -4 route` на обеих станциях. На этом стенде обе маски `/28`. Замени старую строку `/raid/nfs` в `/etc/exports` на одну строку ниже. Между адресом и скобкой пробела нет.

```text
/raid/nfs 10.10.200.0/28(rw,sync,root_squash,no_subtree_check) 10.20.30.0/28(rw,sync,root_squash,no_subtree_check)
```

Старая сеть `10.10.200.0/25` разрешала лишние адреса. Опция `root_squash` ограничивает права клиентского root. Проверяй запись обычным пользователем. `no_subtree_check` явно задаёт поведение, которое на стенде выбиралось по умолчанию. [Параметры exports](https://man7.org/linux/man-pages/man5/exports.5.html).

```bash
systemctl enable --now nfs-server
exportfs -ra
exportfs -v
```

### HQ-CLI • 10.10.200.2 и BR-CLI • 10.20.30.2

<a name="auto-nfs"></a>

### Автоматическая запись NFS в fstab на обеих станциях

Выполни от root на **HQ-CLI и BR-CLI**. Укажи в `share` адрес HQ-SRV своего стенда. У NFS вместо UUID используется адрес сервера и путь экспорта. Блок создаёт каталог, сохраняет копию `fstab` перед добавлением и выводит существующую запись при повторном запуске.

```bash
apt-get install -y nfs-utils nfs-clients
mkdir -p /mnt/nfs
share=10.10.100.2:/raid/nfs
if findmnt --fstab -rn -M /mnt/nfs; then
    printf 'Сверь строку выше с этой:\n%s /mnt/nfs nfs defaults,_netdev 0 0\n' "$share"
else
    cp -a /etc/fstab "/root/fstab.before-nfs-$(date +%s)" &&
        printf '\n%s /mnt/nfs nfs defaults,_netdev 0 0\n' "$share" >> /etc/fstab
fi
```

Если существующий адрес или путь отличается, исправь эту строку в `nano /etc/fstab`. Убедись, что вторая строка не добавлена. Ожидается

```text
10.10.100.2:/raid/nfs /mnt/nfs nfs defaults,_netdev 0 0
```

Проверь таблицу и примени её. Убедись, что текущий источник совпадает с `share`, есть `rw` и видны файлы. Уже смонтированная старая папка останется подключённой до [повторного монтирования](#fix-stale).

```bash
findmnt --verify --verbose
findmnt --fstab -M /mnt/nfs
systemctl daemon-reload
mountpoint -q /mnt/nfs || mount /mnt/nfs
findmnt -M /mnt/nfs -o SOURCE,FSTYPE,OPTIONS
ls -la /mnt/nfs
```

Под обычным пользователем создай на HQ-CLI файл командой touch /mnt/nfs/from-hq. Проверь его на BR-CLI, затем повтори с from-br в обратном направлении. Удали только свои тестовые файлы. В отчёт внеси путь, подсети, режим rw и результаты проверки. [Если после замены массива папка недоступна](#fix-stale).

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
chronyc -n sources
```

### Linux-клиенты • оба сервера и обе станции

В образце участник выбирает **вышестоящий сервер для ISP**. Все шесть клиентов должны получать время от ISP. Адреса `172.16.1.1` и `172.16.2.1` принадлежат одному ISP. Для простой настройки выбери в `/etc/chrony.conf` **одну** строку по ближайшему интерфейсу. Первая подходит для HQ-SRV и HQ-CLI, вторая для BR-SRV и BR-CLI. Закомментируй конкурирующие внешние `server` и `pool`.

```text
server 172.16.1.1 iburst
server 172.16.2.1 iburst
```

Включи и перезапусти chronyd, как на ISP. В `chronyc -n sources` дождись метки `^*` у адреса ISP. При stratum 5 на ISP у клиента в `chronyc tracking` ожидается 6. Если уже указаны оба адреса ISP и выбран один из них, менять работающий профиль ради адреса офиса не требуется. [Что означают ^*, ^+ и ^?](#fix-time).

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

Пример проверялся с Ansible 2.9.27. Для нового стенда установи ansible и sshpass. Проверь версию и каталог конфигурации.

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

[routers]
HQ-RTR ansible_host=172.16.1.2
BR-RTR ansible_host=172.16.2.2
[routers:vars]
ansible_user=net_admin
ansible_connection=network_cli
ansible_network_os=ios

[all:vars]
ansible_python_interpreter=/usr/bin/python3
```

Для Ansible 2.9 используй доступные плагины этой версии. В новых установках из методички нужны совместимые ansible.netcommon и cisco.ios. Проверь ansible-doc ios_command. Не обновляй работающий стенд без необходимости.

### BR-SRV • проверка адресов и ключей

На BR-SRV используй того же пользователя, под которым будет запускаться Ansible. Скрипт с ISP запускает его от `root`. Сначала проверь пять имён, адреса и ключи этого пользователя.

```bash
cd /etc/ansible
ansible all --list-hosts
ansible-inventory --host HQ-SRV
ansible-inventory --host HQ-RTR
ls -la ~/.ssh
```

Если пары ключей нет, создай её командой `ssh-keygen -t ed25519`. Существующий закрытый ключ не перезаписывай. Для ключа с парольной фразой требуется доступный в этой сессии `ssh-agent`. Если используешь другой ключ, укажи его открытый файл после `-i` в каждой команде `ssh-copy-id`.

```bash
ssh-copy-id -p 2026 sshuser@10.10.100.2
ssh-copy-id user@10.10.200.2
ssh-copy-id user@10.20.30.2
ansible linux -m ping
```

При первом подключении сверь отпечаток ключа хоста по консоли соответствующей ВМ. Вводи пароль той учётной записи, что указана в команде. [Если SSH отказывает или просит пароль повторно](#fix-ssh).

### BR-SRV • что показать при сдаче

```bash
cd /etc/ansible
ansible all -m ping
ansible routers -m ios_command -a "commands='show version'" -k
```

1. Для №5 в образце нужны **пять ответов `pong` без ошибок и предупреждений**. Проверь каждое имя. Если остались фиолетовые строки, [проверь путь Python](#fix-python).
2. Вторая команда дополнительно проверяет вход на оба EcoRouter. При `network_cli` модуль может выполняться на управляющей машине. У каждого роутера ищи `SUCCESS` и строку `EcoRouterOS` в `stdout`. [Как Ansible выполняет сетевые модули](https://docs.ansible.com/projects/ansible/2.9/network/getting_started/network_differences.html).
3. Флаг `-k` запрашивает один SSH-пароль на запуск. Если у роутеров разные пароли, замени `routers` сначала на `HQ-RTR`, затем на `BR-RTR`. Для постоянного хранения учётных данных используй Ansible Vault. [Разбор отказа при входе](#fix-router).

Скрипт v1.1.2 проверяет присутствие имён и `ping` группы `linux`. Успешный запуск скрипта не подтверждает все условия задания №5.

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
ls -l
cat readme.txt
docker load -i site_latest.tar
docker load -i mariadb_latest.tar
docker images
mkdir -p /home/de
cd /home/de
vim compose.yaml
```

Для этого задания нужны `site:latest` и `mariadb:10.11`. Тег проверяй по `docker images` после импорта, имя архива `mariadb_latest.tar` может сбить с толку. В образце указана MariaDB. [Если ISO не видно или каталога нет](#fix-iso).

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
docker compose config -q && docker compose up -d
docker compose ps
curl -sS http://127.0.0.1:8080/ | grep -F "Все студенты"
```

На новом томе сохрани сгенерированный пароль root из логов db в защищённом месте. На BR-CLI открой http://10.20.20.2:8080 и проверь данные. Оба контейнера должны оставаться `Up`. [Если сайт не отвечает, проверь Compose и порт](#fix-docker). [Если в логах 1044 или 1045, проверь БД внутри контейнера](#fix-docker-db).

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
cp index.php /var/www/html/
if [ -f logo.png ]; then cp logo.png /var/www/html/; fi
if [ -d images ]; then cp -a images /var/www/html/; fi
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
curl -sS http://127.0.0.1/ | grep -F 'База данных сотрудников'
umask 077
backup="/root/webdb-$(date +%Y%m%d-%H%M%S).sql"
mariadb-dump -u root --databases webdb > "$backup" && test -s "$backup" && ls -lh "$backup"
```

Храни проверенную копию отдельно от ВМ. При ошибке `mariadb-dump` файл может быть неполным. [Проверка службы и восстановление после сбоя](#fix-db).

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
curl -sS http://172.16.1.2:8080/ | grep -F 'База данных сотрудников'
curl -sS http://172.16.2.2:8080/ | grep -F 'Все студенты'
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

Активируй файл один раз. На этом стенде в `/etc/nginx/nginx.conf` внутри `http { ... }` понадобилась строка `server_names_hash_bucket_size 64;` для размещения длинных имён. Если директива уже есть, измени её значение.

```bash
ln -s /etc/nginx/sites-available.d/proxy.conf /etc/nginx/sites-enabled.d/
nginx -t
```

Если синтаксис верный, запусти службу и проверь оба имени до включения авторизации.

```bash
systemctl enable --now nginx
systemctl reload nginx
curl -sS --resolve web.au-team.irpo:80:172.16.1.1 http://web.au-team.irpo/ | grep -F 'База данных сотрудников'
curl -sS --resolve docker.au-team.irpo:80:172.16.2.1 http://docker.au-team.irpo/ | grep -F 'Все студенты'
```

### HQ-CLI • 10.10.200.2 и при необходимости BR-CLI

В таблице 3 модуля 1 расположение имён на интерфейсах ISP обратное. Ниже схема **отдельного стенда модуля 2**, которую ожидает `check-isp.py` v1.1.2. При другом распределении адресов сверяй и конфигурацию, и проверку. Проверь `getent hosts` для каждого имени. Если разрешение не настроено, добавь две строки в /etc/hosts клиента. Для централизованной настройки используй соответствующие записи A на обслуживающем DNS.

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
if [ -f /etc/nginx/.htpasswd ]; then
    htpasswd /etc/nginx/.htpasswd WEB
else
    htpasswd -c /etc/nginx/.htpasswd WEB
fi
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

Для установки из [релиза v1.1.2](https://github.com/xxxxcxcxcxcxcxc/gia-de-module-2/releases/tag/v1.1.2) распакуй `ISP-check-v1.1.2.zip` в отдельный каталог. В нём уже есть `passwords.json` с публичными учебными значениями. При обновлении своего стенда замени только скрипт.

Если берёшь файлы из репозитория, скопируй в одну папку на ISP [check-isp.py](check-isp.py), [stand.json](stand.json) и [passwords.example.json](passwords.example.json). Нужны Python 3.8+, OpenSSH с поддержкой accept-new, curl и утилиты стенда. Запускай от root. Инструкция ниже заменяет команды запуска в PDF и Word версии 1.0.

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

В `stand.json` сверь восемь адресов на семи машинах и оба порта. Поля hq_marker и br_marker содержат текст, который должен быть на соответствующей странице. Если заголовок приложения другой, подставь узнаваемую строку из его HTML.

### Что происходит при запуске

Быстрый режим проверяет время ISP, Nginx, запись WEB, ответы серверов через NAT и оба имени через заданные адреса ISP. Адрес подставляется через curl --resolve. Фактическое разрешение имён на HQ-CLI проверяется отдельно. Пароль WEB берётся из локального JSON.

Полный режим добавляет SSH через порт 2026 на адреса маршрутизаторов. На серверах нужен sshuser с sudo -n. Для клиентов по умолчанию используется переход через свой сервер с SSH forwarding. Если ISP имеет прямой маршрут к клиентам, выставь "jump": false. При переходе используются разные пароли сервера и клиента. Пароли не передаются в аргументах SSH.

Скрипт на BR-SRV запускает Ansible от root без -k. Если вручную нужен пароль или Vault, повтори проверку на BR-SRV с нужными параметрами. На EcoRouter удалённое исполнение show ntp status может не поддерживаться. Тогда введи команду в консоли.

### Как читать итог

OK означает, что конкретная проверка прошла. FAIL означает несоответствие или ошибку команды. SKIP указывает на отсутствие доступа или пропущенный шаг. MANUAL требует оценки вывода. Код 1 — ошибки, 2 — пропуски или неверный конфиг, 0 — автоматические тесты прошли. Если есть одновременно `FAIL` и `SKIP`, код будет 1. При `MANUAL` код может быть 0. [Проверки, которые нужно закончить вручную](CHECKLIST.md).

Вручную проверь вход обеих групп, запрет лишних sudo-команд, точные сети экспорта, создание файла NFS, сохранение данных после перезагрузки, запись через сайт, браузер и отчёт.

<a name="step-13"></a>

## Частые ошибки и решения

Начни с `hostname -s`. На HQ-SRV общая папка находится в `/raid/nfs`, на клиентах в `/mnt/nfs`. У ISP адреса заканчиваются на `.1`, у внешних интерфейсов маршрутизаторов на `.2`.

|Что видишь|Где начать|Куда перейти|
|---|---|---|
|`NXDOMAIN`, DNS сбросился|HQ-CLI или BR-CLI|[Сравнить DNS и выбрать профиль](#fix-dns)|
|`такого пользователя нет`, `sssd inactive`, не работает sudo|клиент, затем BR-SRV|[Домен, SSSD и группы](#fix-ad)|
|`/raid` работает, проверка №2 красная|HQ-SRV|[Раздел, UUID и перенос данных](#fix-raid)|
|`access denied by server` или нет записи|HQ-SRV, затем клиент|[Сеть, экспорт и права](#fix-nfs)|
|`Stale file handle`, после перезапуска нет NFS|клиенты|[Повторное монтирование](#fix-stale)|
|`^?`, `Reach 0`, другой адрес ISP|клиент, затем ISP|[Источники времени](#fix-time)|
|`UNREACHABLE`, `Permission denied`, `Host Key checking`|BR-SRV|[SSH и ключи](#fix-ssh)|
|Пять `pong` и `[WARNING]`|BR-SRV|[Интерпретатор Python](#fix-python)|
|`Failed to authenticate`, `network os`|BR-SRV|[Вход на EcoRouter](#fix-router)|
|Нет `dump.sql`, образов или логотипа|HQ-SRV или BR-SRV|[Проверить ISO](#fix-iso)|
|Ошибки YAML, подсети и `Empty reply`|BR-SRV|[Compose и проброс порта](#fix-docker)|
|`Restarting`, 1044 или 1045|BR-SRV|[Пользователь test в MariaDB](#fix-docker-db)|
|`Connection failed`, `ibdata1`, сбой после перезагрузки|HQ-SRV|[Служба MariaDB и копии](#fix-db)|
|`curl (23)`, `401`, `502`, `getent` молчит|ISP, затем HQ-CLI|[Приложение → NAT → прокси → клиент](#fix-proxy)|
|Браузер установлен, но окно не появляется|HQ-CLI|[Запуск в графической сессии](#fix-browser)|
|`SKIP`, `MANUAL`, прежние названия проверок|ISP|[Разбор вывода скрипта](#fix-check)|

<a name="fix-dns"></a>

### №1 · Клиент не находит домен

На проблемном клиенте сравни обычный запрос и запрос напрямую к BR-SRV.

```bash
host -t SRV _ldap._tcp.au-team.irpo
host -t SRV _ldap._tcp.au-team.irpo 10.20.20.2
host -t A br-srv.au-team.irpo
```

- Если только второй запрос показывает `389 br-srv.au-team.irpo.`, запись есть. Исправь DNS клиента. Убедись, что имя контроллера разрешается в достижимый `10.20.20.2`.
- Если оба возвращают `NXDOMAIN`, на BR-SRV проверь `samba-tool domain info 127.0.0.1` и `host -t SRV _ldap._tcp.au-team.irpo 127.0.0.1`. Сверь имя домена, состояние Samba и зону.
- При `timed out` проверь маршрут до `10.20.20.2` и доступность DNS на сервере. На BR-SRV посмотри `ss -lntup` и службу, которая занимает порт 53.

**Если NetworkManager управляет сетью**, найди интерфейс маршрута и его активный профиль. На BR-CLI были сразу два подключения, маршрут шёл через `ens3`.

```bash
ip route get 10.20.20.2
nmcli -f NAME,DEVICE connection show --active
nmcli -f GENERAL.DEVICE,IP4.DNS device show
```

В консоли ВМ подставь свой интерфейс из поля `dev`. Команда берёт имя профиля целиком, включая пробелы. При `--` или пустом имени остановись и проверь, кто управляет интерфейсом.

```bash
iface=ens3
profile=$(nmcli -g GENERAL.CONNECTION device show "$iface")
printf '%s\n' "$profile"
```

Для найденного профиля выполни от root в той же оболочке. Повторная активация может прервать SSH. Пример для BR-CLI в модуле 2.

```bash
nmcli connection modify "$profile" ipv4.dns 10.20.20.2 ipv4.dns-search au-team.irpo ipv4.ignore-auto-dns yes
nmcli connection up "$profile" ifname "$iface"
host -t SRV _ldap._tcp.au-team.irpo
host -t SRV _kerberos._udp.au-team.irpo
```

После перезагрузки повтори оба запроса без явного адреса DNS. Если ошибка вернулась, проверь DNS второго подключения и `/etc/resolv.conf`. NetworkManager может перезаписать ручную правку этого файла. [Справка nmcli](https://networkmanager.dev/docs/api/latest/nmcli.html).

<a name="fix-ad"></a>

### №1 · DNS работает, а id не находит пользователя

На BR-CLI проверь учётную запись в двух форматах. Для HQ-CLI замени `bruser1` на `hquser1`.

```bash
hostname -f
chronyc -n sources
systemctl status sssd --no-pager -l
id bruser1
id bruser1@au-team.irpo
```

Если полное имя даёт UID и группы, используй этот формат для входа. Если оба запроса пусты, на BR-SRV выполни `samba-tool user show bruser1` и `samba-tool group listmembers br`. Наличие `/etc/sssd/sssd.conf` само по себе не подтверждает вступление в домен.

На BR-CLI помог [вход в домен через графический ЦУС](#gui-ad). Если машина уже в домене, сначала посмотри `journalctl -b -u sssd -n 40 --no-pager`, время и DNS. Запуск пустой конфигурации SSSD не присоединяет машину к домену.

**Если не работает sudo на HQ-CLI**, под `hquser1` проверь `id`, `getent group hq`, `getent group hq@au-team.irpo` и `sudo -l`. Под root проверь синтаксис через `visudo -c`. Если `sudo ls /root` разрешена, проверь членство в других привилегированных группах и правила в `/etc/sudoers.d`. [Разбор прав и ролей](COMMANDS.md#sudo).

<a name="fix-raid"></a>

### №2 · Массив собран, но раздел не найден

На **HQ-SRV** сравни текущее подключение и то, что должно подключаться при загрузке.

```bash
lsblk -f /dev/md0
findmnt -M /raid -o SOURCE,FSTYPE,TARGET
findmnt --fstab --evaluate -M /raid
cat /proc/mdstat
```

|Результат|Действие|
|---|---|
|`md0p1 ext4` смонтирован, в `fstab` старый UUID|[Исправь только запись](#uuid). Форматирование не требуется.|
|Раздел уже есть, но `findmnt -M /raid` пуст|Проверь `fstab` и выполни `mount /raid`. До подключения не создавай файлы в `/raid/nfs`.|
|`/dev/md0 ext4` без дочернего раздела|Файловая система занимает весь массив. В образце нужен отдельный раздел. Правка `fstab` не создаст его.|
|`md0` отсутствует|Проверь `lsblk -f`, `cat /proc/mdstat` и `mdadm --examine --scan`. Не запускай `mdadm --create` поверх существующих участников.|

**Перенос с целого md0 на раздел.** Этот порядок нужен только для случая с ext4 на всём массиве. Останови запись в общую папку. На обоих клиентах выйди из неё командой `cd /` и выполни `umount /mnt/nfs`. На HQ-SRV убедись, что `/raid` действительно смонтирован с `/dev/md0`, а на `/root` достаточно места на другом диске.

```bash
cd /
du -sh /raid
df -h /root /raid
findmnt -R /raid
```

Если вложенных подключений нет, в той же консоли HQ-SRV создай архив и сравни его с исходными файлами. Сохрани напечатанный путь.

```bash
umask 077
archive="/root/raid-$(date +%Y%m%d-%H%M%S).tar"
printf '%s\n' "$archive"
tar --acls --xattrs -cpf "$archive" -C /raid . &&
    tar --acls --xattrs -df "$archive" -C /raid &&
    tar -tf "$archive"
```

> [!WARNING]
> Новая таблица разделов и форматирование уничтожат прежнюю файловую систему. Если сравнение выявило отличия, архив неполный или отмонтирование завершилось ошибкой, остановись. Для важных данных проверь пробное восстановление на отдельный диск. RAID 0 не обеспечивает резервирование.

На HQ-SRV сохрани копию `/etc/exports`, временно закомментируй только экспорт `/raid/nfs` и выполни `exportfs -ra`. Проверь `exportfs -v`, затем `umount /raid`. При `target is busy` найди открытые файлы через `fuser -vm /raid`. После успешного отключения в [задании №2](#step-2) начни **с команды `parted` на уже собранном md0**. После разметки, создания ext4 на разделе и обновления UUID проверь `findmnt -M /raid`.

В той же оболочке проверь путь архива и восстанови данные только на смонтированный новый раздел. Если консоль менялась, укажи заново `archive` с полным путём к сохранённому файлу.

```bash
printf '%s\n' "$archive"
if [ "$(findmnt -rn -M /raid -o SOURCE)" = /dev/md0p1 ] && [ -s "$archive" ]; then
    tar --acls --xattrs -xpf "$archive" -C /raid &&
        tar --acls --xattrs -df "$archive" -C /raid &&
        ls -la /raid/nfs
else
    echo 'Проверь /raid и путь к архиву'
fi
```

После успешной проверки верни строку экспорта, выполни `exportfs -ra` и `exportfs -v`, подключи папки на обеих станциях. Храни копию до проверки после перезагрузки.

<a name="fix-nfs"></a>

### №3 · Доступ к NFS запрещён или запись не проходит

**HQ-SRV** должен экспортировать `/raid/nfs` из подключённого раздела. На нём выполни `findmnt -M /raid`, `exportfs -v` и `ls -ldn /raid/nfs`. Сверь обе сети с [примером](#step-3). При изменениях примени `exportfs -ra`. Предупреждение `Neither subtree_check nor no_subtree_check` устраняется явным `no_subtree_check` у каждой сети.

**На клиенте** выполни `ip route get 10.10.100.2`. Сверь `src` с экспортом. Если разрешена только сеть HQ, BR-CLI не получит доступ. При `access denied by server` проверь адрес и путь, а при тайм-ауте проверь маршрут и доступность NFSv4 на TCP 2049. Если `mount.nfs` отсутствует, установи клиентские пакеты из [№3](#step-3).

Если ресурс уже смонтирован, проверь от обычного пользователя на каждом клиенте. Блок создаёт уникальный файл и удаляет только его, когда чтение прошло успешно.

```bash
id
findmnt -M /mnt/nfs -o SOURCE,FSTYPE,OPTIONS
ls -ldn /mnt/nfs
if [ "$(findmnt -rn -M /mnt/nfs -o SOURCE)" = 10.10.100.2:/raid/nfs ]; then
    probe=$(mktemp /mnt/nfs/check.XXXXXX) &&
        hostname > "$probe" && cat "$probe" && rm -- "$probe"
fi
```

При `Permission denied` проверь `rw` и права самого каталога. Для учебной общей папки из №3 на сервере задан режим `1777`. Не меняй права рекурсивно на всём массиве.

<a name="fix-stale"></a>

### №3 · Stale file handle после замены файловой системы

Сначала на **HQ-SRV** проверь `findmnt -M /raid`, `ls -la /raid/nfs` и `exportfs -v`. После переразметки прежний дескриптор NFS на клиенте может стать недействительным. Восстанови подключение **на том клиенте, где появилась ошибка**.

```bash
hostname -s
cd /
findmnt --fstab -M /mnt/nfs
findmnt -M /mnt/nfs
```

Убедись, что это HQ-CLI или BR-CLI и в `fstab` есть [запись NFS](#auto-nfs). Закрой программы, работающие с папкой. Если старое подключение видно, выполни `umount /mnt/nfs`. При занятой точке сначала закрой процессы, которые покажет `fuser -vm /mnt/nfs`. После успешного отключения либо если подключения ещё нет, выполни от root на клиенте

```bash
mount /mnt/nfs && findmnt -M /mnt/nfs && ls -la /mnt/nfs
```

Проверь наличие исходных файлов и [запись](#fix-nfs). Если `mount` сообщает `can't find in /etc/fstab`, проверь имя машины. На HQ-SRV монтируется `/raid`, запись про `/mnt/nfs` нужна только клиентам. При сбое после перезагрузки проверь `journalctl -b -u mnt-nfs.mount --no-pager` и наличие `_netdev` в клиентской записи.

<a name="fix-time"></a>

### №4 · Время не синхронизируется

На ISP и Linux-клиенте выполни `chronyc -n sources` и `chronyc tracking`. Флаг `-n` перед командой оставит числовые адреса.

|Что видно|Как действовать|
|---|---|
|`^* 172.16.1.1` или `^* 172.16.2.1` на клиенте|Выбран ISP. Адрес другого офиса тоже ведёт на этот же сервер.|
|`^+`|Источник участвует в расчёте времени. Основной отмечен `^*`.|
|`^?` сразу после старта|Дай chronyd собрать несколько ответов. Повтори проверку через минуту.|
|`^?` и `Reach 0` сохраняются|Проверь `systemctl is-active chronyd`, адрес `server`, маршрут и UDP 123. На ISP выполни `chronyc clients` и сверь фактический адрес клиента с `allow`, учитывая NAT.|
|На клиенте выбраны внешние IP или мосты Docker|Проверь строки `server`, `pool`, `include`, `confdir` и `sourcedir` в `/etc/chrony.conf`. Уточни, откуда добавляются лишние источники. Для проверки оставь один адрес ISP по [№4](#step-4), затем перезапусти `chronyd`.|
|ISP показывает другой stratum|Проверь его собственный источник. `local stratum 5` задаёт резервный режим. `minstratum 4` в строке `server` задаёт нижнюю границу, поэтому при источнике выше 4 итоговый уровень может оказаться выше 5.|

На каждом EcoRouter выполни `show ntp status` и проверь синхронизацию с ISP. Если проверяющий скрипт печатает только приветствие Camellia, информации о времени в нём нет. [Обозначения chronyc](https://chrony-project.org/doc/4.5/chronyc.html) и [настройка chrony](https://chrony-project.org/doc/latest/chrony.conf.html).

<a name="fix-ssh"></a>

### №5 · Ansible не входит на Linux по SSH

Работай на **BR-SRV** из `/etc/ansible` под тем же пользователем, который запускает проверку. Для HQ-SRV внутри сети нужен `10.10.100.2:2026`. На клиентских ВМ порт `22`.

```bash
cd /etc/ansible
whoami
ansible-inventory --host HQ-SRV
ssh-keygen -F '[10.10.100.2]:2026'
ssh -p 2026 sshuser@10.10.100.2
```

|Сообщение|Самый короткий путь к исправлению|
|---|---|
|`Connection refused` при рабочем ICMP|Проверь IP и порт. На консоли целевой ВМ выполни `systemctl status sshd --no-pager` и `ss -lntp`. Если sshd остановлен, проверь `sshd -t` перед запуском.|
|`Host Key checking is enabled`|Сверь `ansible_host` и `ansible_port`, войди вручную по тому же адресу и порту. Сравни отпечаток с открытым ключом на сервере, затем подтверди доверие. `ssh-keygen -F` ищет запись, строчная `-f` при генерации задаёт имя файла.|
|`REMOTE HOST IDENTIFICATION HAS CHANGED`|Сначала убедись, что ВМ действительно пересоздали. Сверь новый отпечаток через консоль. Только после подтверждения замени запись именно этого адреса и порта в `known_hosts`.|
|`Permission denied (publickey,password)`|Проверь логин и домашний каталог запускающего пользователя. Для проверки паролем запусти отдельно `ansible HQ-SRV -m ping -k` и `ansible 'HQ-CLI:BR-CLI' -m ping -k`, если пароль клиентов общий. После [копирования ключей](#step-5) повтори без `-k`.|
|Вручную работает, с ISP — `FAIL`|На BR-SRV проверка идёт от root через `sudo -n`. Файл `passwords.json` используется на ISP. Доступ BR-SRV к другим ВМ настраивается отдельно. Проверь команды ниже под root.|

```bash
cd /etc/ansible
ssh -o BatchMode=yes -p 2026 sshuser@10.10.100.2 hostname -s
ssh -o BatchMode=yes user@10.10.200.2 hostname -s
ssh -o BatchMode=yes user@10.20.30.2 hostname -s
ansible linux -m ping
```

Ожидаются `hq-srv`, `hq-cli`, `br-cli` и три `pong`. Если в одной команде вход не проходит, исправляй доступ только для этой пары пользователя и адреса.

<a name="fix-python"></a>

### №5 · Пять pong, но есть предупреждения про Python

**BR-SRV.** Если предупреждение содержит `discovered Python interpreter at /usr/bin/python3`, проверь путь на трёх Linux-узлах и на самом BR-SRV. Для быстрой пробы укажи его на один запуск.

```bash
cd /etc/ansible
command -v python3
ansible linux -m raw -a 'command -v python3'
ansible all -m ping -e 'ansible_python_interpreter=/usr/bin/python3'
```

Если на всех четырёх машинах найден этот путь и предупреждение исчезло, перенеси параметр в `[all:vars]` в [файле hosts](#step-5). Удали дублирующее значение из `[linux:vars]`. Для машины с другим путём задай её собственную переменную в строке узла. Повтори `ansible all -m ping` без `-e`. На этом стенде для `network_cli` важен Python управляющего BR-SRV. Устанавливать Python на EcoRouter не требуется. [Выбор интерпретатора в Ansible 2.9](https://docs.ansible.com/projects/ansible/2.9/reference_appendices/interpreter_discovery.html).

<a name="fix-router"></a>

### №5 · Как проверить SSH на EcoRouter

**BR-SRV.** Сначала проверь переменные одного роутера. При `Unable to automatically determine host network os` сверь написание `[routers:vars]`, `ansible_connection=network_cli`, `ansible_network_os=ios` и `ansible_user=net_admin`. В `ansible_host` должны быть `172.16.1.2` и `172.16.2.2`.

```bash
ansible-inventory --host HQ-RTR
ssh net_admin@172.16.1.2
```

В приглашении `hq-rtr>` выполни `show version` и выйди через `exit`. При `Failed to authenticate` проверь каждый роутер с его собственным паролем.

```bash
ansible HQ-RTR -m ios_command -a "commands='show version'" -k
ansible BR-RTR -m ios_command -a "commands='show version'" -k
```

Если SSH работает, а Ansible отказывает, сверь фактический адрес, имя пользователя и наличие старых переменных пароля в `host_vars` или `group_vars`. Повтори проблемную команду с `-vvv` для диагностики. Ключ `-vvv` только добавляет подробности. Перед передачей вывода скрой секреты.

<a name="fix-iso"></a>

### №6–7 · Нет dump.sql или каталога docker

На **каждой серверной ВМ** проверь `lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS` и `findmnt -t iso9660,udf`. Если диск уже подключён, используй найденную точку. Если привода нет, проверь подключение Additional.iso в параметрах ВМ. Имя устройства после перезапуска может измениться.

```bash
lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS
findmnt -t iso9660,udf
```

Например, для свободного `/dev/sr0` с нужным образом и пустой точкой подключения

```bash
mkdir -p /mnt/sr0
mount -o ro /dev/sr0 /mnt/sr0
ls -l /mnt/sr0/web /mnt/sr0/docker
```

Для BR-SRV нужны два архива из `docker`. На HQ-SRV ищи `web/index.php` и `web/dump.sql`. Если на образе есть `logo.png`, проверь ссылку на неё в `index.php`. Если есть каталог `images`, сохрани структуру при копировании. Дамп БД оставь вне каталога сайта.

<a name="fix-docker"></a>

### №6 · Ошибка Compose, сети или порта

На **BR-SRV** используй имена сервисов `app` и `db` после `docker compose`. В `docker ps` имена контейнеров должны быть `tespapp` и `db`. Написание `tespapp` взято из образца. В раннем варианте встречалось `testapp`, что приводит к ошибке проверки имени.

```bash
cd /home/de
docker images
docker compose config -q
docker compose ps -a
docker compose logs --tail=40 app
```

|Ошибка|Что изменить в [compose.yaml](#step-6)|
|---|---|
|`services.networks Additional property exam_net is not allowed`|Нижние `networks:` и `volumes:` выровняй с `services:` по левому краю. Внутренние секции сервисов оставь с отступом.|
|`Additional property depend_on`|Ключ называется `depends_on:`. Под ним на следующем уровне должно быть `- db`.|
|`no configured subnet ... contain the IP address`|IP базы и `DB_HOST` должны совпадать. В `172.30.57.0/24` входит `172.30.57.10`. Лишняя цифра в `172.130.57.10` вывела адрес за пределы сети.|
|Образ не найден, начинается загрузка из интернета|Сверь имя и тег в `docker images`. В учебном архиве оказался `mariadb:10.11`.|
|`Empty reply from server` при статусе `Up`|Сверь `docker compose port app 8000`. Для нашего образа нужен `"8080:8000"`. Слева порт BR-SRV, справа порт внутри контейнера.|
|`port is already allocated`|Проверь `ss -lntp` и `docker ps`. Найди, кто занял 8080. Экзаменационный внешний порт должен остаться 8080.|

После правки выполни `docker compose config -q && docker compose up -d`. Простая перезагрузка контейнера не применит новый YAML.

**Если приложение падает только при первом запуске**, дождись готовности MariaDB. Короткая форма `depends_on` задаёт [порядок запуска](https://docs.docker.com/compose/how-tos/startup-order/). На чистом стенде можно начать с одной БД.

```bash
cd /home/de
docker compose up -d db
docker compose exec db mariadb -u test -p testdb -e 'SELECT 1'
```

После успешного `SELECT 1` выполни `docker compose up -d app` и проверь `curl -sS http://127.0.0.1:8080/ | grep -F 'Все студенты'`. Если код ошибки 1044 или 1045, переходи к проверке прав и учётной записи.

<a name="fix-docker-db"></a>

### №6 · MariaDB в контейнере, ошибки 1044 и 1045

**BR-SRV, каталог `/home/de`.** Код 1044 означает, что у пользователя нет доступа к выбранной БД. При 1045 сначала сверяй имя, пароль и допустимый хост. В нашей конфигурации прежний том содержал `web` и другую базу. [Переменные инициализации MariaDB](https://mariadb.com/docs/server/server-management/automated-mariadb-deployment-and-administration/docker-and-mariadb/mariadb-server-docker-official-image-environment-variables) не пересоздают учётные записи в заполненном томе.

1. В `compose.yaml` сверь пары `DB_NAME` и `MARIADB_DATABASE` (`testdb`), `DB_USER` и `MARIADB_USER` (`test`), `DB_PASS` и `MARIADB_PASSWORD`. Порт БД внутри сети — `3306`.
2. Выполни `docker compose exec db mariadb -u root -p`. Нужен первоначальный пароль администратора этого тома. В консоли MariaDB проверь состояние.

```sql
SHOW DATABASES;
SELECT User, Host FROM mysql.user WHERE User='test';
```

3. Если пользователя ещё нет, создай его. Если учётная запись уже есть, пропусти `CREATE USER` и проверь её через `SHOW GRANTS FOR 'test'@'%';`. Для записи с другим `Host` подставь точное значение. В примере `%` используется внутри изолированной сети Compose, порт БД наружу не опубликован.

```sql
CREATE DATABASE IF NOT EXISTS testdb;
CREATE USER 'test'@'%' IDENTIFIED BY 'P@ssw0rd';
GRANT ALL PRIVILEGES ON testdb.* TO 'test'@'%';
```

4. Если пользователь существует, но нет прав на `testdb`, выполни только нужный `GRANT`. Если подтвердилось несовпадение паролей, согласуй пароль приложения и этой записи через `ALTER USER 'test'@'%' IDENTIFIED BY 'P@ssw0rd';`. Выйди командой `exit`. Не удаляй том с данными для смены пароля.

```bash
docker compose up -d
docker compose exec db mariadb -u test -p testdb -e 'SELECT DATABASE(), CURRENT_USER()'
docker compose ps
docker compose logs --since=2m --tail=20 app
curl -sS http://127.0.0.1:8080/ | grep -F 'Все студенты'
```

Проверка из контейнера БД полезна для диагностики. Страница приложения подтверждает вход с другого контейнера. Если `testdb` создали заново, отдельно проверь ожидаемые данные. Права на новую базу не переносят таблицы из старой.

<a name="fix-db"></a>

### №7 · HQ-SRV отдаёт Connection failed или не запускает MariaDB

**HQ-SRV, системная MariaDB.** Если `curl` показал текст PHP `Connection failed: Connection refused`, веб-сервер уже обработал запрос. Проверь БД на HQ-SRV. Сообщение `curl: (7)` при соединении с портом 80 требует сначала проверить Apache и слушающий порт.

```bash
systemctl is-active httpd2 mysqld
journalctl -b -u mysqld.service -n 40 --no-pager
ls -lah /var/lib/mysql/log/
tail -n 40 /var/lib/mysql/log/*
df -h /var/lib/mysql
```

В этом образе служба называется `mysqld.service`, файлы журнала лежат внутри `/var/lib/mysql/log`. Если журнал пуст, проверь имя юнита командой `systemctl status mariadb` и путь к журналу в конфигурации. Не ориентируйся только на `Started`, процесс может сразу завершиться.

- **Служба работает.** Выполни `mariadb -u web -p webdb -e 'SELECT COUNT(*) FROM employees'`. Если есть число, проверь четыре переменные в начале [index.php](#step-7), модуль `mysqli` и журнал Apache. Если таблицы нет, проверь дамп, выбранную БД и результат импорта.
- **Служба выключена, ошибок повреждения нет.** После устранения причины выполни `systemctl enable --now mysqld` и повтори запрос. Убедись, что `systemctl is-active mysqld` по-прежнему выводит `active`.
- **В логе `ibdata1`, `Header page consists of zero bytes` или `Data structure corruption`.** Останови службу и сохрани исходное состояние до попыток ремонта. Проверь свободное место и расположение каталога данных. На этом стенде для холодной копии использовалась отдельная папка вне `/var/lib/mysql`.

```bash
systemctl stop mysqld
du -sh /var/lib/mysql
df -h /root
ls -lh /root/webdb*.sql /mnt/sr0/web/dump.sql
```

Если места достаточно и служба остановилась, сделай копию с сохранением владельцев. Не удаляй `ibdata1`, файлы журналов или файлы таблиц.

```bash
umask 077
backup_dir=$(mktemp -d /root/mysql-copy.XXXXXX) &&
    cp -a /var/lib/mysql "$backup_dir/" &&
    du -sh "$backup_dir/mysql"
```

Копия повреждённого каталога сохраняет исходные файлы. Для восстановления используй проверенный логический дамп и чистый экземпляр MariaDB. Если на стенде есть только исходный `dump.sql` с ISO, [повторная установка по №7](#step-7) вернёт исходные данные без добавленных позже строк. Если новые строки важны, сохрани оригинал и работай с отдельной копией. После восстановления проверь `SELECT COUNT(*)`, добавление записи через сайт и сохранность после штатной перезагрузки. Причина повреждения на этом стенде не установлена.

<a name="fix-proxy"></a>

### №8–10 · Как найти место сбоя от приложения до браузера

Проверяй сверху вниз и остановись на первой строке, где результат отличается. Для HQ ищи «База данных сотрудников», для BR — «Все студенты». Код 200 может прийти и со страницей ошибки.

|Где проверить|Команда|Что проверяет|
|---|---|---|
|HQ-SRV|`curl -sS http://127.0.0.1/`|Apache и PHP, порт 80|
|BR-SRV|`curl -sS http://127.0.0.1:8080/`|Docker, публикация 8080 → 8000|
|ISP|`curl -sS http://172.16.1.2:8080/`|Проброс HQ-RTR на 10.10.100.2:80|
|ISP|`curl -sS http://172.16.2.2:8080/`|Проброс BR-RTR на 10.20.20.2:8080|
|ISP|`nginx -t`|Синтаксис прокси и подключённые файлы|
|HQ-CLI|`getent hosts web.au-team.irpo` и `getent hosts docker.au-team.irpo`|В этом варианте ожидаются 172.16.1.1 и 172.16.2.1|

**Если приложение локально открывается, а с ISP нет**, проверь привязку службы через `ss -lntp`, с клиента своего офиса открой LAN-адрес сервера. На роутере сверь [внутренний и внешний порты](#step-8). SSH на адрес `.2` с портом 2026 ведёт на сервер, вход `net_admin` на порт 22 ведёт на сам роутер. Проверь `hostname -s` после входа на Linux.

**Если оба проброса работают**, на ISP исключи влияние DNS с помощью `--resolve`. После задания №10 проверь три запроса.

```bash
curl -sS -o /dev/null -w '%{http_code}\n' --resolve web.au-team.irpo:80:172.16.1.1 http://web.au-team.irpo/
curl -sS -u WEB --resolve web.au-team.irpo:80:172.16.1.1 http://web.au-team.irpo/ | grep -F 'База данных сотрудников'
curl -sS --resolve docker.au-team.irpo:80:172.16.2.1 http://docker.au-team.irpo/ | grep -F 'Все студенты'
```

|Симптом|Решение|
|---|---|
|`curl: (23)` после `head`|Если виден HTML, повтори без конвейера или используй `sed -n '1,10p'` вместо `head`. Раннее закрытие канала может прервать запись. Если ошибка осталась, проверь, куда curl пишет данные.|
|`could not build server_names_hash`|Внутри `http { }` в `/etc/nginx/nginx.conf` на стенде помогло `server_names_hash_bucket_size 64;`. Измени существующую директиву либо добавь одну. Проверь `nginx -t && systemctl reload nginx`.|
|`502 Bad Gateway`|С ISP проверь соответствующий `.2:8080` из таблицы. Сверь `proxy_pass` и активный конфиг через `nginx -T`, посмотри журнал ошибок Nginx.|
|`401` на web|До входа это ожидаемый результат. После ввода пароля сверь регистр `WEB` и `auth_basic_user_file`. Обновляй существующий файл через `htpasswd /etc/nginx/.htpasswd WEB` без `-c`.|
|`401` на docker|Проверь, что авторизация включена только в блоке `web.au-team.irpo` и не наследуется всем сервером.|
|`getent` ничего не вернул|На HQ-CLI проверь [две записи /etc/hosts](#step-9) или DNS. Команда называется `getent`. Утилита `host` опрашивает DNS и может не увидеть запись из файла.|
|Открывается страница по умолчанию|Проверь `server_name`, подключение файла из `sites-enabled.d` и адрес в браузере. Вводи полное имя с `http://` без порта 8080. После изменений проверь конфиг и перезагрузи Nginx.|

<a name="fix-browser"></a>

### №11 · Пакет установлен, но браузер не запустился

На HQ-CLI выполни `rpm -q yandex-browser-stable` и `command -v yandex-browser-stable`. Если пакет есть, открой терминал в графической сессии обычного пользователя и запусти `yandex-browser-stable` на переднем плане, чтобы увидеть ошибку. При пустом `DISPLAY` в SSH перейди в сессию рабочего стола ВМ. Проверь оба имени в приватном окне и приложи снимок к отчёту.

<a name="fix-check"></a>

### Проверка с ISP · как отделить ошибку проверки от ошибки стенда

В каталоге скрипта выполни `python3 check-isp.py --check-config`, затем `python3 check-isp.py --quick`. Если проблема только в полном прогоне, проверь SSH, `sudo` и удалённые команды. Сохрани код завершения сразу после полного запуска.

```bash
python3 check-isp.py
rc=$?
printf 'Код завершения %s\n' "$rc"
```

- **В выводе «пять pong без запросов и предупреждений».** Это старая версия. В [v1.1.2](https://github.com/xxxxcxcxcxcxcxc/gia-de-module-2/releases/tag/v1.1.2) строка называется «три Linux-узла отвечают Ansible ping». При сдаче всё равно выполни [полную проверку №5](#step-5).
- **Группа `SKIP` по серверу.** Проверь с ISP `ssh -p 2026 sshuser@172.16.1.2` либо `ssh -p 2026 sshuser@172.16.2.2`. На сервере выполни `hostname -s` и `sudo -n id`. Если нужна авторизация sudo, сверь права `sshuser` с модулем 1.
- **`SKIP` только по клиенту.** При `"jump": true` скрипт проходит через сервер офиса. Проверь на нём SSH к своему клиенту, адрес из `stand.json`, разрешение переадресации и учётную запись `user`. Прямой режим нужен только при доступности клиента с ISP.
- **`FAIL` по HTTP с кодом 200.** Сверь текст ответа с `hq_marker` или `br_marker`. Если в теле ошибка базы, сначала восстанови приложение.
- **`MANUAL` по EcoRouter.** Проверь время из консоли каждого маршрутизатора. В конце скрипт повторяет `FAIL` и `SKIP`. Остальные ручные пункты собраны в [листе проверки](CHECKLIST.md).

[Вернуться к заданиям](#step-1) · [Найти другую ошибку](#step-13)
