# vm | Hard | pwn

## Информация

> https://s13.gifyu.com/images/b71TB.gif
> nc IP 6701

## Деплой

Команда для запуска на сервере:

\`\`\`sh
cd deploy
docker-compose up --build -d
\`\`\`

\`\`\`sh
cd solve
./ex.py IP=1.2.3.4 PORT=6701 DEBUG
# checks if task is alive
\`\`\`

## Per-instance deploy

Нет

## Выдать участникам

Архив из директории [public/](public/) и IP:PORT сервера

## Описание

simple note-taking vm

## Решение

heap off-by-one in bytecode, but all chunks are 0x100-sized, so initially u can corrupt only A|M|P bits

put leaks inside the vm and do kinda House Of Einherjar, then tcache poisoning & FSOP

[sploit](solve/password_babuin.zip)

## Флаг

`goctf{vm_e6cd6dabf337d5d3d758fcbd6779cfdfd4c873bbdc11b16dd4dc5a258666b63d}`

