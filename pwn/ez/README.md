# ez | Easy | pwn

## Информация

> can u escape this strange *call jail by yourself?
> nc IP 6700

## Деплой

Команда для запуска на сервере:

\`\`\`sh
cd deploy
docker-compose up --build -d
# (if add nsjail, then task will be unsolvable)
\`\`\`

\`\`\`sh
cd solve
./ex.py IP=1.2.3.4 PORT=6700 DEBUG
# checks if task is alive
\`\`\`

## Per-instance deploy

Нет

## Выдать участникам

Архив из директории [public/](public/) и IP:PORT сервера

## Описание

simple heap menu, but with ability to do:
self execve
arbitrary call with random arguments
arbitrary syscall with almost random arguments

## Решение

[sploit](solve/ex.py)

## Флаг

`goctf{l3g4cy_sysc4lls_4r3_c00l_ff61fe64432ce9395f2}`
