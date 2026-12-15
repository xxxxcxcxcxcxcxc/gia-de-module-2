[К методичке](README.md)

# Модуль 1. Адресация и связь между офисами

Разбор объединяет схему и команды из «Настройки IP-адресов ДЭ», первый модуль методички 2027 года и требования образца ГИА ДЭ ПУ. Примеры рассчитаны на Альт, EcoRouter и вариант с BR-FW. На уже настроенной машине начни с проверок своего раздела.

[Адреса](#map) · [ISP](#isp) · [EcoRouter](#routers) · [VLAN](#vlan) · [BR-FW](#fw) · [Серверы](#srv) · [SSH](#ssh) · [GRE и OSPF](#gre) · [NAT](#nat) · [DHCP и клиенты](#clients) · [DNS](#dns) · [Итог](#check)

<a id="map"></a>

## Что подставлять в команды

| Участок | Шлюз или первый конец | Второй конец |
|---|---|---|
| Провайдер → ISP | Выдаёт DHCP | ISP получает IPv4, маршрут и часто DNS |
| ISP → HQ-RTR | 172.16.1.1/28 | 172.16.1.2/28 |
| ISP → BR-RTR | 172.16.2.1/28 | 172.16.2.2/28 |
| VLAN 100 | HQ-RTR 10.10.100.1/27 | HQ-SRV 10.10.100.2/27 |
| VLAN 200 | HQ-RTR 10.10.200.1/28 | HQ-CLI по DHCP, в примере 10.10.200.2/28 |
| VLAN 999 | HQ-RTR 10.10.30.1/29 | Управление |
| Транзит BR | BR-RTR 10.20.10.1/30 | BR-FW 10.20.10.2/30 |
| Сеть сервера BR | BR-FW 10.20.20.1/28 | BR-SRV 10.20.20.2/28 |
| Сеть клиента BR по образцу | BR-FW 10.20.30.1/29 | BR-CLI 10.20.30.2/29 |
| GRE | HQ-RTR 10.10.10.1/30 | BR-RTR 10.10.10.2/30 |

Префикс задаёт размер сети. У /27 всего 32 адреса, у /28 — 16, у /29 — 8, у /30 — 4. Например, для 10.20.30.0/29 адрес сети заканчивается на .0, устройства используют .1–.6, широковещательный адрес заканчивается на .7.

**Различия между материалами и стендом**

- Для нового BR-CLI по образцу подходит /29. На рабочем снимке интерфейс получил /28 с широковещательным адресом .15. При смене префикса согласуй его на шлюзе, клиенте, в маршрутизации, NAT и экспорте NFS. На работающем стенде сначала проверь обе стороны.
- В краткой инструкции у ISP порты `ens3/ens4/ens5`, в методичке — `ens19/ens20/ens21` в том же порядке. У серверов соответственно `ens3` либо `ens19`. Служебная сеть 169.254.x.x не подходит для офисных адресов.
- На EcoRouter в разных вариантах внешний интерфейс называется `isp`, `ISP` или `int0`. Для сети BR встречаются `br` и `int1`. Дальше используются `int0`, `int1`, `vl100`, `vl200`, `vl999`. Если уже есть `HQ-SRV`, `HQ-CLI` и `HQ-MGMT`, подставь их имена в соответствующие команды. В кратком описании есть опечатка `vl99`. Тег управления в схеме и образце равен **999**.
- В примере 2027 года за BR-FW показан сервер. Схема адресации и образец добавляют отдельный сегмент BR-CLI. Примеры для этой сети ниже дополняют методичку.

Сначала запиши исходные данные Linux. Изменения сети выполняй из консоли ВМ от root, поскольку при перезапуске соединения SSH может оборваться.

```bash
hostname -f
ip -c -br -4 address
ip route
cat /etc/resolv.conf
systemctl is-active network NetworkManager
```

`-f` показывает полное имя, `-c` включает цвет, `-br` сокращает вывод, `-4` выбирает IPv4. Сокращения `ip a` и `ip r` из исходных команд означают `ip address` и `ip route`. Запись `default via` указывает шлюз по умолчанию. Если работают обе сетевые службы, проверь владельца конкретного интерфейса через `nmcli device status` и его файл `options`. Один интерфейс настраивай одним способом.

<a id="isp"></a>

## ISP · задания 1, 2 и 11

### Имя и три интерфейса через etcnet

```bash
hostnamectl set-hostname isp.au-team.irpo
hostname
ip -br link
ls /etc/net/ifaces
```

В методичке указано короткое `isp`. Здесь применено полное имя по образцу. `exec bash` заменяет текущую оболочку и обновляет приглашение, для сохранения имени достаточно `hostnamectl`.

Подставь имена интерфейсов по их фактическому подключению. Дальше используется первая схема. Все три переменные действуют в текущем сеансе Bash.

```bash
wan=ens3
hq=ens4
br=ens5
cd /etc/net/ifaces
cp -a /etc/net/ifaces "/root/ifaces-before-$(date +%s)"
mkdir -p "$wan" "$hq" "$br"
vim "$wan/options"
```

`cp -a` сохраняет копию вместе с атрибутами. `mkdir -p` создаёт только недостающие каталоги. В исходнике `cp -r ens3 ens4` копирует весь профиль, в том числе старые маршруты и DNS. Для новой настройки удобнее отдельные каталоги. В Vim нажми `i`, внеси правки, затем Esc, `:wq` и Enter. Выход без сохранения — Esc, `:q!`, Enter.

В каждом файле `options` замени существующие значения или добавь недостающие. Для внешнего порта используй следующий набор.

```ini
TYPE=eth
CONFIG_IPV4=yes
BOOTPROTO=dhcp
DISABLED=no
NM_CONTROLLED=no
SYSTEMD_CONTROLLED=no
```

`TYPE` задаёт Ethernet, `CONFIG_IPV4` включает IPv4, `BOOTPROTO` определяет источник адреса. Последние три параметра оставляют интерфейс включённым под управлением etcnet. В профилях `ens4/options` и `ens5/options` укажи те же параметры с **BOOTPROTO=static**. Внешнему DHCP-профилю не нужен старый статический адрес.

Для чистых статических профилей запиши по одному адресу.

```bash
printf '%s\n' '172.16.1.1/28' > "$hq/ipv4address"
printf '%s\n' '172.16.2.1/28' > "$br/ipv4address"
vim /etc/net/sysctl.conf
```

`printf` выводит строку с переводом строки. Как и в командах с `echo`, знак `>` заменяет содержимое, `>>` дописывает. Перед заменой проверь, нет ли дополнительных нужных адресов. У внутренних интерфейсов ISP свой маршрут по умолчанию не требуется.

В файле оставь одну активную строку `net.ipv4.ip_forward = 1`. Она разрешает передачу пакетов между интерфейсами. Исходная замена через `sed -i` срабатывает только при совпадении текста, поэтому обязательно проверь действующее значение.

```bash
systemctl restart network
sysctl -w net.ipv4.ip_forward=1
sysctl net.ipv4.ip_forward
ip -br -4 address
ip route
ip route get 77.88.8.8
ping -c 3 77.88.8.8
getent hosts ya.ru
```

`sysctl -w` применяет настройку сразу. После перезагрузки проверь её повторно. `ip route get` показывает выбранные маршрут, порт и исходный IP. Интернет должен идти через DHCP-порт. Если IP доступен, а имя не определяется, начни с DNS. Отсутствие ответов ICMP само по себе не доказывает отсутствие Интернета.

### Выход офисов через nftables

```bash
nft list ruleset
systemctl cat nftables
```

Проверь, какой файл загружает служба и есть ли уже цепочка NAT. В примере она расположена в таблице `ip nat`. Если такая цепочка существует, добавляй только отсутствующие правила. Команды для пустой конфигурации приведены ниже. Замени `ens3` на внешний порт ISP.

```bash
nft add table ip nat
nft 'add chain ip nat postrouting { type nat hook postrouting priority srcnat; }'
nft 'add rule ip nat postrouting ip saddr 172.16.1.0/28 oifname "ens3" counter masquerade'
nft 'add rule ip nat postrouting ip saddr 172.16.2.0/28 oifname "ens3" counter masquerade'
nft list chain ip nat postrouting
```

`ip` ограничивает таблицу IPv4. `postrouting` обрабатывает исходящие пакеты после выбора маршрута. В методичке стоит числовой приоритет 0, здесь применён стандартный приоритет трансляции источника `srcnat`. `ip saddr` отбирает исходную сеть, `oifname` — внешний порт, `counter` помогает увидеть попадания по новым соединениям. `masquerade` подставляет текущий адрес порта с DHCP. Если цепочка пересылки фильтрует трафик, проверь разрешения для этих сетей и обратных ответов.

Сохрани таблицу сначала во временный файл для просмотра.

```bash
nft list table ip nat > /root/isp-nat.nft
cat /root/isp-nat.nft
```

В конфигурации загрузки, на этом образе `/etc/nftables/nftables.nft`, добавь таблицу один раз либо объедини правила с имеющейся таблицей. Сохрани копию исходного файла перед правками. `tee -a` из методички выводит текст и дописывает его при каждом запуске. Повторный запуск продублирует правила. `nft flush ruleset` очищает все таблицы и для этой проверки не нужен.

```bash
nft -c -f /etc/nftables/nftables.nft
systemctl enable nftables
```

`-c` проверяет файл без применения. Правила уже работают после `nft add`, а `enable` включает загрузку при старте. После штатной перезагрузки проверь `nft list ruleset` и выход с обоих роутеров.

<a id="routers"></a>

## HQ-RTR и BR-RTR · внешние адреса и пользователи

В EcoRouter `enable` переводит из приглашения `>` в `#`, `configure terminal` открывает настройки, `exit` поднимает на один уровень, `end` возвращает к `#`. `write memory` сохраняет изменения для следующей загрузки. Если приглашение уже заканчивается на `#`, начинай с просмотра портов.

**HQ-RTR**

```text
enable
show port brief
show ip interface brief
configure terminal
hostname hq-rtr
ip domain-name au-team.irpo
interface int0
description "Connect-to-ISP"
ip address 172.16.1.2/28
exit
ip route 0.0.0.0/0 172.16.1.1
port ge0
service-instance ge0/int0
encapsulation untagged
connect ip interface int0
end
write memory
ping 172.16.1.1
```

**BR-RTR**

```text
enable
show port brief
show ip interface brief
configure terminal
hostname br-rtr
ip domain-name au-team.irpo
interface int0
description "Connect-to-ISP"
ip address 172.16.2.2/28
exit
ip route 0.0.0.0/0 172.16.2.1
port ge0
service-instance ge0/int0
encapsulation untagged
connect ip interface int0
exit
exit
interface int1
description "Connect-to-BR-FW"
ip address 10.20.10.1/30
exit
port ge1
service-instance ge1/int1
encapsulation untagged
connect ip interface int1
end
write memory
ping 172.16.2.1
```

`interface` создаёт логический интерфейс с IP, `port` выбирает физический порт. `service-instance` связывает обработку кадров порта с логическим интерфейсом через `connect ip interface`. Вариант записи `isp/ge0` в другом документе — имя этой связи. `untagged` принимает кадры без тега VLAN. Маршрут `0.0.0.0/0` направляет неизвестные сети на соседний адрес ISP.

**На каждом роутере** при создании учётной записи подставь пароль варианта вместо `ПАРОЛЬ_ИЗ_ЗАДАНИЯ`. Если пользователь уже работает, пропусти команды от `username` до следующего `exit`.

```text
configure terminal
username net_admin
password ПАРОЛЬ_ИЗ_ЗАДАНИЯ
role admin
exit
ntp timezone utc+3
end
write memory
show users localdb
show hostname
show running-config | include ip domain-name
show ip route static
show ntp timezone
```

`role admin` задаёт административную роль. `include` фильтрует вывод по тексту. Московский часовой пояс влияет на отображение времени. Источник синхронизации задаётся отдельно в [модуле 2](README.md#step-4).

<a id="vlan"></a>

## HQ-RTR и HQ-SW · три VLAN на одном кабеле

На HQ-RTR из режима `#` настрой три шлюза и три привязки на ge1.

```text
configure terminal
interface vl100
description "VLAN 100"
ip address 10.10.100.1/27
exit
interface vl200
description "VLAN 200"
ip address 10.10.200.1/28
exit
interface vl999
description "VLAN 999"
ip address 10.10.30.1/29
exit
port ge1
service-instance ge1/vl100
encapsulation dot1q 100 exact
rewrite pop 1
connect ip interface vl100
exit
service-instance ge1/vl200
encapsulation dot1q 200 exact
rewrite pop 1
connect ip interface vl200
exit
service-instance ge1/vl999
encapsulation dot1q 999 exact
rewrite pop 1
connect ip interface vl999
end
write memory
show interface description
show service-instance brief
show ip interface brief
```

`dot1q` выбирает номер VLAN, `exact` задаёт точное совпадение тегов, `rewrite pop 1` снимает один внешний тег при приёме. На HQ-SW в схеме порт к ge1 несёт теги 100, 200 и 999. Порту HQ-SRV назначь VLAN 100 без тега, порту HQ-CLI — VLAN 200 без тега. Проверь PVID каждого клиентского порта. На рисунке HQ-SW это соответственно ens3, ens4 и ens5. Команды для отдельной ВМ приведены в [варианте Open vSwitch из PDF](#pdf-net).

Если роутер видит порт в состоянии `up`, а сервер не достигает 10.10.100.1, сверь соответствие виртуальных кабелей, тегов и привязок. В отчёт сохрани таблицу портов и VLAN.

<a id="fw"></a>

## BR-FW · шлюзы филиала

В консоли Ideco открой управление интерфейсами Data Plane → создать интерфейс → Ethernet. Выбери физический порт по соединению ВМ, роль LAN, системный контекст и ручную адресацию. Добавь отдельную запись для каждого реально подключённого сегмента.

| Назначение | Адрес BR-FW | Узел за портом |
|---|---|---|
| LAN1, транзит | 10.20.10.2/30 | BR-RTR 10.20.10.1 |
| LAN2, сервер | 10.20.20.1/28 | BR-SRV 10.20.20.2 |
| Дополнительный LAN по схеме IP | 10.20.30.1/29 | BR-CLI 10.20.30.2 |

Добавь маршрут `0.0.0.0/0` через `10.20.10.1` по LAN1. В консоли из примера пункт 5 предварительно отключает все статические маршруты. На настроенном устройстве редактируй нужную запись отдельно. Через доступный административный интерфейс, в методичке `https://10.20.10.2:8443`, задай имя `br-fw.au-team.irpo`. Если управление недоступно из HQ, используй подключённую к разрешённой сети консоль администратора.

При `Packet filtered` сопоставь адрес отправителя сообщения, правила и журнал BR-FW. Разрешай нужный трафик между учебными сегментами и выход в Интернет по заданию. Пункт 9 «Разрешить Интернет всем» в исходной демонстрации действует сразу на все локальные сети. Проверка одного пинга такого изменения не требует.

<a id="srv"></a>

## HQ-SRV и BR-SRV · статические адреса и часовой пояс

На каждой машине выбери только свой блок. В примерах сетевой профиль чистый, интерфейс `ens3`. Для уже настроенного профиля сверь файлы и измени только нужные строки. Перед заменой сделай копию каталога, как на ISP.

**HQ-SRV**

```bash
hostnamectl set-hostname hq-srv.au-team.irpo
nic=ens3
address=10.10.100.2/27
gateway=10.10.100.1
dns=77.88.8.8
```

**BR-SRV**

```bash
hostnamectl set-hostname br-srv.au-team.irpo
nic=ens3
address=10.20.20.2/28
gateway=10.20.20.1
dns=10.10.100.2
```

**Продолжение для обоих серверов** в той же оболочке. До запуска DNS на HQ-SRV и появления маршрута между офисами для установки пакетов на BR-SRV используй доступный резолвер своего стенда. Уже работающему Samba DC оставь его доменный DNS.

```bash
profile="/etc/net/ifaces/$nic"
mkdir -p "$profile"
vim "$profile/options"
```

В `options` укажи статический профиль etcnet из [раздела ISP](#isp) с `BOOTPROTO=static`. После проверки переменных запиши параметры.

```bash
printf '%s\n' "$address" > "$profile/ipv4address"
printf 'default via %s\n' "$gateway" > "$profile/ipv4route"
printf 'search au-team.irpo\nnameserver %s\n' "$dns" > "$profile/resolv.conf"
systemctl restart network
hostname -f
ip -br -4 address
ip route
cat /etc/resolv.conf
ping -c 3 "$gateway"
```

`ipv4address` хранит IP с префиксом, `ipv4route` задаёт маршрут, `search` дополняет короткие имена, `nameserver` задаёт адрес DNS. Файл `/etc/resolv.conf` может генерироваться заново. В краткой памятке у HQ-SRV указан `127.0.0.1`. Переключайся на него после успешного запроса к локальному dnsmasq.

На всех Linux-машинах выполни настройку московского часового пояса.

```bash
timedatectl set-timezone Europe/Moscow
timedatectl
```

<a id="ssh"></a>

## HQ-SRV и BR-SRV · sshuser, sudo и SSH

Проверь, свободен ли UID и есть ли уже учётная запись.

```bash
getent passwd 2026
id sshuser
```

Если пользователь отсутствует и UID свободен, создай его. Если UID занят другой записью, сначала выясни причину. Для существующего пользователя проверь результат `id`, не меняй пароль без необходимости.

```bash
useradd -u 2026 sshuser
passwd sshuser
usermod -aG wheel sshuser
visudo -f /etc/sudoers.d/sshuser
```

`-u` задаёт UID, `passwd` вводит пароль интерактивно. `-aG` добавляет пользователя в дополнительную группу с сохранением прежних. Новый состав групп действует после нового входа. Для учебного sshuser в открывшемся редакторе укажи правило из задания.

```text
sshuser ALL=(ALL:ALL) NOPASSWD: ALL
```

Правило даёт sshuser возможность выполнять любые команды через sudo без ввода пароля. Оно относится к локальному sshuser на серверах. Для группы hq на клиенте действуют [отдельные ограничения](README.md#step-1).

```bash
chmod 0440 /etc/sudoers.d/sshuser
visudo -c
cp -a /etc/openssh/sshd_config "/root/sshd-before-$(date +%s)"
vim /etc/openssh/sshd_config
```

В глобальной части до первого `Match` сверь параметры, убери конфликтующие дубли. Блок рассчитан на серверы учебного стенда с доступом только через sshuser. Проверь, что эта учётная запись работает, и оставь консоль ВМ открытой до проверки входа.

```text
Port 2026
AllowUsers sshuser
MaxAuthTries 2
Banner /etc/openssh/banner
```

`Port` задаёт TCP-порт SSH. Совпадение с числовым UID случайно. `AllowUsers` ограничивает имена пользователей, `MaxAuthTries` ограничивает число попыток в одном соединении, `Banner` указывает файл приветствия. В методичке `cat <<EOF >> файл` дописывает весь текст до отдельной строки `EOF`, поэтому повторный запуск может создать дубли.

```bash
printf '%s\n' 'Authorized access only' > /etc/openssh/banner
sshd -t && systemctl restart sshd
sshd -T | grep -E '^(port|allowusers|maxauthtries|banner) '
ss -ltnp | grep sshd
ssh -p 2026 sshuser@localhost
```

`-t` проверяет синтаксис до перезапуска, `-T` выводит итоговые параметры. `ss -ltnp` показывает слушающие TCP-сокеты, числовые порты и процессы. В новом сеансе выполни `sudo -n id` и проверь `uid=0`, затем `exit`. Для внешней проверки с соседней машины подставь адрес сервера вместо localhost. При `Connection refused` проверь слушающий порт и службу. При `Permission denied` проверь логин, правило доступа и журнал `journalctl -u sshd -n 30 --no-pager`.

<a id="gre"></a>

## HQ-RTR, BR-RTR и BR-FW · GRE и OSPF

Прежде чем поднимать GRE, с HQ-RTR проверь `ping 172.16.2.2`, с BR-RTR — `ping 172.16.1.2`. Это проверка внешних адресов через ISP. В обоих следующих блоках подставь один и тот же учебный ключ вместо `КЛЮЧ_ИЗ_ЗАДАНИЯ`.

**HQ-RTR**

```text
configure terminal
interface tunnel.0
ip address 10.10.10.1/30
ip mtu 1476
ip tunnel 172.16.1.2 172.16.2.2 mode gre
ip ospf authentication message-digest
ip ospf message-digest-key 1 md5 КЛЮЧ_ИЗ_ЗАДАНИЯ
exit
router ospf 1
passive-interface default
no passive-interface tunnel.0
network 10.10.10.0/30 area 0
network 10.10.100.0/27 area 0
network 10.10.200.0/28 area 0
network 10.10.30.0/29 area 0
end
write memory
```

**BR-RTR** в варианте 2027 с отдельным OSPF-соседом BR-FW.

```text
configure terminal
interface tunnel.0
ip address 10.10.10.2/30
ip mtu 1476
ip tunnel 172.16.2.2 172.16.1.2 mode gre
ip ospf authentication message-digest
ip ospf message-digest-key 1 md5 КЛЮЧ_ИЗ_ЗАДАНИЯ
exit
router ospf 1
passive-interface default
no passive-interface tunnel.0
no passive-interface int1
network 10.10.10.0/30 area 0
network 10.20.10.0/30 area 0
end
write memory
```

- В `ip tunnel` сначала идёт свой внешний IP, затем внешний IP второго конца. Внутренние 10.10.10.1 и .2 используются уже внутри GRE. При внешнем MTU 1500 и обычном GRE поверх IPv4 остаётся 1476 байт.
- `router ospf 1` выбирает локальный процесс. `network … area 0` включает подходящие интерфейсы в общую область. `passive-interface default` оставляет анонс сетей, но исключает установление соседства на интерфейсах до явного разрешения.
- `message-digest` включает аутентификацию OSPF. На концах GRE должны совпасть номер ключа, алгоритм и значение. Не публикуй вывод конфигурации с ключом в отчёте.

**Отличие вариантов.** В образце одновременно упомянуты участие BR-FW и ограничение соседства интерфейсами туннеля. Методичка 2027 разрешает дополнительное соседство на транзите `int1`. Если в выданной схеме допускается только соседство по GRE, пропусти `no passive-interface int1`. В этом случае отдельно проверь, каким способом сети за BR-FW попадают на BR-RTR и объявляются в HQ. Простая команда `network` для подсети за другим маршрутизатором не создаёт маршрут к ней.

**BR-FW в варианте с соседством.** В разделе «Маршрутизация → OSPF» создай область 0, добавь LAN1 с типом broadcast, стоимостью 50, интервалами Hello 10 и Dead 40 секунд, включи соседство и сам OSPF. Согласуй таймеры и аутентификацию с int1. Сети сервера и клиента объяви в область 0 через соответствующие пассивные LAN-интерфейсы. Проверь на BR-RTR появление маршрутов к обеим подсетям через 10.20.10.2.

**Проверка с обоих роутеров**

```text
show ip interface brief
show interface tunnel.0
show running-config ospf
show ip ospf neighbor
show ip route ospf
```

С HQ-RTR проверь `ping 10.10.10.2`, с BR-RTR — `ping 10.10.10.1`. Ожидается соседство `Full` и маршруты к удалённым LAN. При отсутствии соседа сверь внешний маршрут, GRE, размер MTU, область, ключ и пассивный режим. Если сосед есть, но сети нет, проверь её объявление на владельце интерфейса. На HQ-SRV команда `tracepath -n 10.20.20.2` покажет путь без DNS-запросов. Ответ `!H` указывает на недоступность узла. Проверь прямой и обратный маршруты, затем журнал BR-FW.

<a id="nat"></a>

## Динамический NAT на маршрутизаторах

Цель — выпускать трафик локальных устройств в Интернет через внешний IP офиса. Проверяй трафик с сервера или клиента, поскольку пинг с самого маршрутизатора не проходит путь из LAN. Правила публикации портов из [задания 8 модуля 2](README.md#step-8) решают другую задачу.

**HQ-RTR**

```text
configure terminal
interface int0
ip nat outside
exit
interface vl100
ip nat inside
exit
interface vl200
ip nat inside
exit
interface vl999
ip nat inside
exit
ip nat pool vlan100 10.10.100.1-10.10.100.30
ip nat pool vlan200 10.10.200.1-10.10.200.14
ip nat pool vlan999 10.10.30.1-10.10.30.6
ip nat source dynamic inside-to-outside pool vlan100 overload interface int0
ip nat source dynamic inside-to-outside pool vlan200 overload interface int0
ip nat source dynamic inside-to-outside pool vlan999 overload interface int0
end
write memory
show running-config | include nat
```

**BR-RTR** с дополнительной сетью BR-CLI /29. Если BR-FW уже переводит адреса в 10.20.10.2, на int1 будет виден именно этот источник. Для сети клиента /28 последним адресом пула станет .14.

```text
configure terminal
interface int0
ip nat outside
exit
interface int1
ip nat inside
exit
ip nat pool br-fw 10.20.10.2
ip nat pool br-net 10.20.20.1-10.20.20.14
ip nat pool br-cli 10.20.30.1-10.20.30.6
ip nat source dynamic inside-to-outside pool br-fw overload interface int0
ip nat source dynamic inside-to-outside pool br-net overload interface int0
ip nat source dynamic inside-to-outside pool br-cli overload interface int0
end
write memory
show running-config | include nat
```

`inside` и `outside` задают стороны трансляции. Пул перечисляет адреса источников, `overload interface int0` позволяет нескольким узлам выходить через один внешний адрес. Туннель в список внешних интерфейсов не включён. Проверь `ping -c 3 77.88.8.8` с каждого офиса и обмен между серверами.

<a id="clients"></a>

## DHCP на HQ-RTR и настройка рабочих станций

**HQ-RTR** выдаёт адреса .2–.14. Шлюз .1 исключён из диапазона, .0 и .15 зарезервированы сетью /28.

```text
configure terminal
ip pool dhcp-vlan200
range 10.10.200.2-10.10.200.14
activate
exit
exit
dhcp-server 1
pool dhcp-vlan200 1
mask 28
exit
gateway 10.10.200.1
dns 10.10.100.2
domain-name au-team.irpo
exit
interface vl200
dhcp-server 1
end
write memory
show dhcp-server 1
show dhcp-server 1 detailed
```

`ip pool` создаёт набор адресов, `range` определяет границы, `activate` включает диапазон. В режиме DHCP задаются маска, шлюз, DNS HQ-SRV и поисковый домен. Последняя команда `dhcp-server 1` привязывает сервер к VLAN 200. Для отчёта запиши фактически выданный IP и срок аренды.

**HQ-CLI.** В ЦУС (`acc`) открой «Сеть → Ethernet-интерфейсы» и выбери DHCP для офисного интерфейса. Если им управляет NetworkManager, открой активное подключение в параметрах сети → IPv4 → «Автоматически (DHCP)». Если адрес уже получен, сразу переходи к проверке.

**BR-CLI.** В том же окне выбери «Вручную», адрес `10.20.30.2`, префикс `29` по схеме, шлюз `10.20.30.1`, DNS модуля 1 `10.10.100.2`. Применить настройки можно и из терминала. Для этого сначала определи точное имя профиля.

```bash
nmcli connection show --active
nmcli device status
```

Пример для нового BR-CLI. Название профиля берётся из колонки NAME. Если рабочая сеть уже настроена, не меняй её ради одного DNS.

```bash
profile='Проводное подключение 1'
nmcli connection modify "$profile" ipv4.method manual ipv4.addresses 10.20.30.2/29 ipv4.gateway 10.20.30.1 ipv4.dns 10.10.100.2 ipv4.dns-search au-team.irpo
nmcli connection up "$profile"
```

На обеих станциях выставь своё полное имя через `hostnamectl set-hostname hq-cli.au-team.irpo` или `hostnamectl set-hostname br-cli.au-team.irpo`. Затем проверь сеть.

```bash
ip -br -4 address
ip route
ip route get 10.10.100.2
cat /etc/resolv.conf
ping -c 3 10.10.100.2
```

Если HQ-CLI не получает аренду, проверь режим IPv4, PVID порта, VLAN 200 на линии до HQ-RTR, привязку DHCP к vl200 и активный диапазон. После изменения аренды сверь DNS и адрес в inventory Ansible.

<a id="dns"></a>

## HQ-SRV · прямые и обратные записи DNS

Проверь, свободен ли порт 53 и какие настройки уже есть. Сохрани текущий конфиг, если он существует.

```bash
apt-get update && apt-get install -y dnsmasq
ss -lntup | grep ':53 '
cp -a /etc/dnsmasq.conf "/root/dnsmasq-before-$(date +%s)"
vim /etc/dnsmasq.conf
```

Вариант для сети из таблицы 3 образца. Подставь действующее имя интерфейса и реальную аренду HQ-CLI. В одной из строк методички для управления указан 192.168.30.1. Здесь используется 10.10.30.1, совпадающий с настройкой vl999.

```ini
no-hosts
no-resolv
server=77.88.8.8
cache-size=1000
interface=ens3
host-record=hq-rtr.au-team.irpo,10.10.100.1
host-record=hq-rtr.au-team.irpo,10.10.200.1
host-record=hq-rtr.au-team.irpo,10.10.30.1
host-record=hq-srv.au-team.irpo,10.10.100.2
host-record=hq-cli.au-team.irpo,10.10.200.2
address=/br-rtr.au-team.irpo/10.20.10.1
address=/br-fw.au-team.irpo/10.20.10.2
address=/br-fw.au-team.irpo/10.20.20.1
address=/br-fw.au-team.irpo/10.20.30.1
address=/br-srv.au-team.irpo/10.20.20.2
address=/br-cli.au-team.irpo/10.20.30.2
address=/docker.au-team.irpo/172.16.1.1
address=/web.au-team.irpo/172.16.2.1
```

- `host-record` задаёт соответствие имени и адреса с обратной записью PTR. Для нескольких адресов проверь каждый обратный запрос отдельно. `address` возвращает указанный адрес для домена и его поддоменов.
- `no-hosts` отключает чтение /etc/hosts самим dnsmasq. `no-resolv` использует явно заданный вышестоящий сервер вместо серверов из /etc/resolv.conf. Это помогает избежать пересылки запросов на себя. `cache-size` задаёт размер кэша.
- В методичке также встречаются `all-servers` для одновременного опроса доступных пересыльщиков и `no-negcache` для отключения кэширования отрицательных ответов. В показанном варианте задан один пересыльщик.

```bash
dnsmasq --test && systemctl enable --now dnsmasq
dnsmasq --test && systemctl restart dnsmasq
host hq-srv.au-team.irpo 127.0.0.1
host 10.10.100.2 127.0.0.1
```

При первом запуске достаточно первой команды, после изменения работающей службы — второй. На HQ-CLI проверь ответы явно через HQ-SRV.

```bash
host hq-rtr.au-team.irpo 10.10.100.2
host 10.10.100.1 10.10.100.2
host 10.10.200.1 10.10.100.2
host 10.10.30.1 10.10.100.2
host 10.10.200.2 10.10.100.2
host br-srv.au-team.irpo 10.10.100.2
host br-cli.au-team.irpo 10.10.100.2
host docker.au-team.irpo 10.10.100.2
host web.au-team.irpo 10.10.100.2
host ya.ru 10.10.100.2
```

**Переход к модулю 2.** Таблица 3 и методичка первого модуля указывают docker → 172.16.1.1 и web → 172.16.2.1. В рабочем примере второго модуля в этом репозитории эти адреса назначены наоборот. Сверь обязательные записи своего варианта с адресами прослушивания Nginx и параметрами проверки. Адрес, на который приходит клиент, и адрес сайта за прокси могут принадлежать разным офисам.

Для входа в AD клиенту также нужны служебные записи. Сравни `host -t SRV _ldap._tcp.au-team.irpo` с `host -t SRV _ldap._tcp.au-team.irpo 10.20.20.2`. Если отвечает только контроллер, проверь [настройку доменного DNS](README.md#step-1). Команда `host` опрашивает DNS, а `getent hosts` показывает результат системного разрешения с учётом /etc/hosts.

<a id="check"></a>

## Что проверить перед сдачей

| Наблюдение | С чего начать | Признак исправления |
|---|---|---|
| После перезапуска исчез IP | Сопоставь имя интерфейса, профиль и владельца сети | В `ip -br -4 address` нужный адрес и префикс |
| Роутер достигает ISP, компьютер не выходит в Интернет | Шлюз клиента, NAT офиса, трансляция на ISP, журнал BR-FW | Работает запрос с самого клиента |
| GRE поднят, удалённая LAN недоступна | Соседи OSPF, маршруты в обе стороны, объявления LAN за BR-FW | С обоих серверов достижим соседний офис |
| Пользователь входит, sudo просит пароль | Членство после нового входа, `visudo -c`, `sudo -l` | `sudo -n id` у sshuser возвращает uid 0 |
| Имя работает только в браузере или только через host | Сравни DNS напрямую, `getent hosts` и /etc/hosts | Имя возвращает адрес нужного варианта |
| После перезагрузки пропали настройки | На EcoRouter проверь сохранение, в Linux проверь профиль и автозапуск службы | После штатной загрузки сохраняются адреса, маршруты и службы |

Для отчёта сохрани IP и шлюзы по машинам, таблицу VLAN и портов, фактическую аренду DHCP, соседей OSPF и результаты прямых и обратных запросов. Исключи из снимков пароли и ключи.

<a name="pdf-net"></a>

## Дополнительные варианты из PDF 2026 года

Применяй только подходящий для своей схемы вариант. Номера страниц указаны по счётчику PDF.

### HQ-SW как отдельная виртуальная машина · с. 45–46

Если коммутацию уже выполняет гипервизор, пропусти этот блок. На отдельной ВМ Альт сверь кабели по MAC-адресам через `ip -br link`. Оставь интерфейс управления вне моста. У портов моста в примере etcnet задан `TYPE=eth`, IP на них не назначаются. После правок профилей выполняй `systemctl restart network` из консоли ВМ.

```bash
apt-get install -y openvswitch
systemctl enable --now openvswitch
ovs-vsctl show
```

Для нового моста с указанным подключением портов выполни

```bash
ovs-vsctl --may-exist add-br SW
ovs-vsctl --may-exist add-port SW ens3 trunks=100,200,999
ovs-vsctl --may-exist add-port SW ens4 tag=100
ovs-vsctl --may-exist add-port SW ens5 tag=200
ovs-vsctl list-ports SW
ovs-vsctl show
```

`add-br` создаёт мост, `add-port` привязывает порт. `--may-exist` допускает существующий объект, но не гарантирует исправление его настроек. У `ens3` к HQ-RTR нужен список **trunks** во множественном числе. В PDF опечатка `trunk=`. Порт `ens4` относит кадры HQ-SRV без тега к VLAN 100, `ens5` относит кадры HQ-CLI к VLAN 200. VLAN 999 проходит по транку. Проверь шлюзы `10.10.100.1` и `10.10.200.1` с соответствующих машин. [VLAN в Open vSwitch](https://docs.openvswitch.org/en/latest/faq/vlan/).

### ISP · iptables, с. 35–37

Этот способ используется вместо настройки NAT через nftables. Проверь `ip route show default`, `sysctl net.ipv4.ip_forward` и `iptables -t nat -L -n -v`. Нужен внешний порт провайдера, пересылка со значением 1 и отсутствие повторяющихся правил. Для примера с внешним `ens19` и двумя сетями маршрутизаторов

```bash
wan=ens19
for net in 172.16.1.0/28 172.16.2.0/28; do
    iptables -t nat -C POSTROUTING -s "$net" -o "$wan" -j MASQUERADE ||
        iptables -t nat -A POSTROUTING -s "$net" -o "$wan" -j MASQUERADE
done
iptables -t nat -L POSTROUTING -n -v
```

`-C` проверяет правило, `-A` добавляет, `-s` ограничивает сеть источника, `-o` выбирает выход. `MASQUERADE` подставляет внешний адрес. `-n` оставляет числовые адреса, `-v` показывает счётчики. После проверки из обоих офисов сохрани правила. На Альт с файлом `/etc/sysconfig/iptables` сначала сохрани копию существующего файла. `iptables-save > /etc/sysconfig/iptables` записывает весь текущий набор правил, а `>>` из PDF при повторе допишет второй набор. `systemctl enable --now iptables` включает службу и её автозапуск.

### HQ-RTR и BR-RTR · IP-in-IP, с. 52–62

На рабочем GRE оставь [текущую настройку](#gre). Если вариант требует IP-in-IP, на обеих сторонах в режиме `interface tunnel.0` задай `ip mtu 1400` и нужную пару адресов.

|Узел|Внутренний адрес|Внешние концы туннеля|
|---|---|---|
|HQ-RTR|`ip address 10.10.10.1/30`|`ip tunnel 172.16.1.2 172.16.2.2 mode ipip`|
|BR-RTR|`ip address 10.10.10.2/30`|`ip tunnel 172.16.2.2 172.16.1.2 mode ipip`|

Первым идёт свой внешний IP, вторым адрес соседа. MTU ограничивает размер пакета до инкапсуляции. После `end` и `write memory` проверь `show interface tunnel.0`, связь с противоположным концом и затем `show ip ospf interface tunnel.0`, `show ip ospf neighbor` и `show ip route ospf`. Последние две команды показывают состояние соседства и полученные маршруты.

### HQ-SRV · BIND, с. 71–74

В этом варианте модуля 1 служба BIND обслуживает DNS вместо dnsmasq. Сверь занятый порт 53 через `ss -lntup`. В модуле 2 доменную зону обслуживает Samba на BR-SRV.

1. `apt-get update && apt-get install -y bind bind-utils` устанавливает сервер и утилиты. В `/var/lib/bind/etc/options.conf` параметр `listen-on` задаёт адреса прослушивания, `allow-query` разрешённые сети, `forwarders` вышестоящие DNS.
2. В `/var/lib/bind/etc/rfc1912.conf` добавь объявления зон, сохранив существующие. В каталоге `/var/lib/bind/etc/zone` команда `cp -i empty au-team.irpo` создаёт файл из шаблона и спрашивает перед заменой. В прямой зоне укажи A-записи. В обратных зонах `100.10.10.in-addr.arpa` и `200.10.10.in-addr.arpa` для этого примера запись `2 IN PTR hq-srv.au-team.irpo.` и аналогичная для `hq-cli` задают соответствия адресов именам. Увеличивай serial в SOA при каждой правке.
3. `chown root:named` применяй к созданным файлам зон. `rndc-confgen` создаёт параметры управления сервером. В PDF `sed -i '6,$d'` удаляет всё с шестой строки прямо в файле. Для новой установки проверь путь ключа и режим `rndc-confgen -a`. Существующий ключ сохрани. [Справочник BIND](https://bind9.readthedocs.io/en/latest/manpages.html).
4. Проверь настройки и зоны перед запуском. Если проверка сообщает ошибку, исправь указанную строку. После успешной проверки на новом сервере используй `systemctl enable --now bind`, на работающем с настроенным ключом — `rndc reload`.

```bash
named-checkconf -z
named-checkzone au-team.irpo /var/lib/bind/etc/zone/au-team.irpo
```

С клиента после запуска сравни прямой и обратный ответы. Оба запроса адресованы именно HQ-SRV.

```bash
host -t A hq-srv.au-team.irpo 10.10.100.2
host 10.10.100.2 10.10.100.2
```
