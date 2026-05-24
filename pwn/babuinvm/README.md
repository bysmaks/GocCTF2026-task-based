# babuinvm | Hard | pwn

## Информация

> https://s13.gifyu.com/images/b71wM.gif
> nc IP 6702

## Деплой

Команда для запуска на сервере:

\`\`\`sh
cd deploy
docker-compose up --build -d
\`\`\`

\`\`\`sh
cd solve
./ex.py IP=1.2.3.4 PORT=6702 DEBUG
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

put leaks inside the vm and do kinda House Of Einherjar to gain note overlap

but, unlike prequel chall, this program doesnt use libio and doesnt use exit() (not \_exit()) and main() does not return, so u cant FSOP

poison tcache and arballoc into tcache\_perthread\_struct (for the sake of xor economy), build full perthread metadata control step by step

next problem is that calloc() will zero-out every leak inside libc
use so-called Merger technique, which is like near-arbitrary leak-on-alloc primitive
when arballoc, tcache copies mangled leak from libc to the heap just before calloc() zeroes-out
then u can free dummy chunk inside bytecode chunk and grab double-mangled fd
then decode stack leak and then arballoc ROP on run() retaddr

[sploit](solve/password_babuin.zip)

## Флаг

`goctf{babuinvm_38e18fe5569458b4a2655c00a1e3eeb211d08057bccb7d1b0ff42c88e79d71a3}`


