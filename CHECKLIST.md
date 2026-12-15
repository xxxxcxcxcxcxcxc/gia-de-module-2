# Модуль 2. Проверка перед сдачей по машинам

[Методичка](README.md) · [Найти ошибку](README.md#step-13) · [Команды 1–5](COMMANDS.md) · [Команды 6–11](SERVICES.md)

Проверяй уже настроенный стенд после штатной загрузки. До проверки `findmnt` не монтируй папки вручную — иначе трудно понять, сработал ли `fstab`. На Linux начни с `hostname -s`. Адреса ниже относятся к стенду из [таблицы](README.md#map) модуля 2.

## HQ-SRV · 10.10.100.2

```bash
lsblk -f /dev/md0
mdadm --detail /dev/md0
findmnt --fstab --evaluate -M /raid
findmnt -M /raid
exportfs -v
chronyc -n sources
systemctl is-active httpd2 mysqld
mariadb -u web -p webdb -e 'SELECT COUNT(*) FROM employees'
curl -sS http://127.0.0.1/ | grep -F 'База данных сотрудников'
```

- [ ] №2. RAID 0 из двух дисков, `/dev/md0p1` с ext4 подключён в `/raid`. Источник в `fstab` и фактический источник совпадают. [Подставить UUID](README.md#uuid).
- [ ] №3. Экспорт `/raid/nfs` доступен на запись только сетям двух клиентов. Сверены адреса и маски на своих ВМ.
- [ ] №4 и №7. Выбран ISP, обе службы активны, таблица читается, страница содержит нужный заголовок.

## BR-SRV · 10.20.20.2

```bash
samba-tool domain info 127.0.0.1
samba-tool group listmembers hq
samba-tool group listmembers br
chronyc -n sources
cd /etc/ansible
ansible all --list-hosts
ansible all -m ping
ansible routers -m ios_command -a "commands='show version'" -k
cd /home/de
docker compose config -q
docker compose ps
docker compose port app 8000
curl -sS http://127.0.0.1:8080/ | grep -F 'Все студенты'
```

- [ ] №1 и №4. Домен `au-team.irpo`, по пять участников в `hq` и `br`. Источник с меткой `^*` принадлежит ISP.
- [ ] №5. **Пять разных узлов вернули pong без предупреждений.** Отдельно получена версия EcoRouterOS с обоих маршрутизаторов. Если у них разные пароли, запускай `ios_command` по одному имени.
- [ ] №6. Работают контейнеры `db` и `tespapp`, адрес приложения снаружи использует 8080, внутри 8000. При перезапусках [проверь журнал](README.md#fix-docker-db).

## HQ-CLI · 10.10.200.2 и BR-CLI · 10.20.30.2

Войди через рабочий стол на каждой станции под доменным пользователем. На HQ это `hquser1`, на BR — `bruser1`. Затем открой терминал в этой сессии.

```bash
id
host -t SRV _ldap._tcp.au-team.irpo
chronyc -n sources
findmnt --fstab -M /mnt/nfs
findmnt -M /mnt/nfs
```

- [ ] №1. Видны правильные имя и группа. Если вход не прошёл, [проверь графический ЦУС](README.md#gui-ad).
- [ ] №3. Обе станции автоматически подключили `10.10.100.2:/raid/nfs` с `rw`. [Проверена запись](README.md#fix-nfs) и видимость файла с другой станции. [Добавить строку автоматически](README.md#auto-nfs).
- [ ] №4. На каждой машине выбран ISP. На BR-CLI также открой `http://10.20.20.2:8080/`.

**Только на HQ-CLI** под `hquser1` проверь права, разрешение имён и браузер.

```bash
sudo -l
sudo id
sudo cat /etc/hostname
sudo grep root /etc/passwd
sudo ls /root
getent hosts web.au-team.irpo
getent hosts docker.au-team.irpo
rpm -q yandex-browser-stable
```

- [ ] №1. Три разрешённые команды работают, `sudo ls /root` получает отказ.
- [ ] №7 и №9–11. Открой в Яндекс Браузере `http://web.au-team.irpo/`, войди под `WEB`. Добавь и удали только свою тестовую запись. В приватном окне `http://docker.au-team.irpo/` показывает студентов без запроса пароля.

## HQ-RTR · 172.16.1.2 и BR-RTR · 172.16.2.2

На каждом EcoRouter из привилегированного режима выполни

```text
show ip interface brief
show ntp status
show running-config
```

- [ ] №4. Источник времени выбран и синхронизирован с ISP. Приветствия после подключения по SSH для этой проверки недостаточно.
- [ ] №8. На HQ правило ведёт с TCP 8080 на `10.10.100.2:80`, на BR — с 8080 на `10.20.20.2:8080`. Порт 2026 на каждом ведёт на порт 2026 соответствующего сервера.

## ISP · 172.16.1.1 и 172.16.2.1

Выполни от root в каталоге со скриптом, `stand.json` и локальным `passwords.json`.

```bash
chronyc tracking
nginx -t
python3 check-isp.py --check-config
python3 check-isp.py
```

- [ ] №4. У ISP `Stratum 5`. Внешний источник выбирает участник.
- [ ] №8–10. Проверены оба проброса HTTP и SSH. До авторизации сайт сотрудников отвечает 401, после логина WEB — 200. Сайт студентов отвечает 200 без авторизации. [Проверить вручную](README.md#fix-proxy).
- [ ] Разобраны все `FAIL`, `SKIP` и `MANUAL`. Скрипт v1.1.2 проверяет Ansible ping только на трёх Linux-машинах.
- [ ] В отчёт внесены настройки NFS, Apache и MariaDB, установка и запуск Яндекс Браузера. Паролей на снимках нет.
