# Backup Ritual | Easy | example

## Информация

> После учений по отключению стойки на внутреннем сервере перестал запускаться небольшой сервис учёта. Админ, который отвечал за восстановление, оставил после себя только короткую записку в которой уверял, что резервные копии точно есть.

> Проблема в том, что сервер пережил несколько миграций, старые инструкции уже не совсем совпадают с реальностью, а прямого доступа к секретам восстановления у обычного пользователя быть не должно.

> Вам выдан доступ к машине. Разберитесь, что сломано, восстановите рабочее состояние сервиса и пройдите локальную проверку.

> ssh user@<host> -p 2222
> Пароль: user

## Деплой

```sh
cd deploy
docker-compose up --build -d
```

## Per-instance deploy

Да

## Описание

Необходимо запустить сервис, который после отключения не стартует

## Решение

Изучим, что нам можно делать через `sudo`:
```sh
sudo -l
```

Получаем вывод:
```
/usr/local/sbin/backupctl inspect
/usr/local/sbin/backupctl restore
/usr/local/sbin/servicectl ledgerd start
/usr/local/sbin/servicectl ledgerd stop
/usr/local/sbin/servicectl ledgerd restart
/usr/local/sbin/servicectl ledgerd status
/usr/local/sbin/check
```

Проверяем состояние сервиса:
```sh 
sudo /usr/local/sbin/servicectl ledgerd status
```

Сервис не работает. В логе видно, что ему не хватает конфига. Изучим механизм восстановления:
```sh
sudo /usr/local/sbin/backupctl inspect
```

Команда показывает содержимое последнего снапшота. Среди путей есть нужный продовый конфиг `/etc/ledgerd/config.toml`, Также встречается старый конфиг `/opt/legacy-ledgerd/config.yaml`. Он выглядит похожим, но сервис ждёт именно TOML-конфиг в `/etc/ledgerd/config.toml`. Проверяем конфиг самого механизма восстановления. В нём указано:
```
RESTIC_REPOSITORY=/srv/backups/ledgerd
RESTIC_PASSWORD_FILE=/run/credentials/backup-restore.service/restic-pass
RESTORE_INCLUDE=/etc/ledgerd/config.yaml
RESTORE_TARGET=/var/tmp/restore
```

Пробуем запустить восстановление как есть:
```sh
sudo /usr/local/sbin/backupctl restore
```

`backupctl` отказывается работать с текущими настройками. Он сообщает, что путь к `credential` не существует, а в конфиге восстановления есть устаревшие значения. Смотрим документацию, которая есть на машине в файле `cat /usr/share/doc/backup-restore/RUNBOOK.txt`. В ней сказано, что ledgerd ждёт конфиг по пути `/etc/ledgerd/config.toml`, и что восстановление в `/var/tmp/restore` используется только для dry-run. Также есть старый unit-файл от VM-версии `/etc/systemd/system/backup-restore.service.disabled`. В нём есть строка:
```
LoadCredential=restic.pass:/run/ctf-credentials/restic.pass
```

Значит, актуальный runtime credential лежит в `/run/ctf-credentials/restic.pass`. Файл напрямую прочитать нельзя, но это и не требуется. `backupctl` запускается через `sudo` и сам использует `credential` при восстановлении. Исправим `/etc/backupctl/restore.conf`:
```
RESTIC_REPOSITORY=/srv/backups/ledgerd
RESTIC_PASSWORD_FILE=/run/ctf-credentials/restic.pass
RESTORE_INCLUDE=/etc/ledgerd/config.toml
RESTORE_TARGET=/
```

После этого запускаем восстановление:
```sh
sudo /usr/local/sbin/backupctl restore
```

Проверяем, что конфиг появился и перезапускаем сервис:
```sh
ls -l /etc/ledgerd/config.toml
sudo /usr/local/sbin/servicectl ledgerd restart
sudo /usr/local/sbin/servicectl ledgerd status
```

Запускаем финальную проверку:
```sh
sudo /usr/local/sbin/check
```

## Флаг

`goctf{7h1NK_4b0u7_y0uR_b4CKUp_s3rV1c35}`
