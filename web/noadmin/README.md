# NoAdmin | Easy | Web

## Информация

> Какой админ? Его уже давно забрали, можешь даже не искать. 

## Деплой

```sh
cd deploy
docker-compose up --build -d
```

## Per-instance deploy

Да

## Выдать участникам

IP:PORT сервера

## Описание

CVE на gunicorn 20.04 x HAProxy, http smuggling через Sec-Websocket-Key1

## Решение

[Эксплоит](solve/solve.py)

## Флаг

`GOCTF{legacy_gunicorn_smuggling_via_websocket_compat}`
