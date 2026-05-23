# spectral_archive | Medium | web

## Информация

> После Пепельного Шторма от северного крыла Mirrorhouse остались только осколки, каталоги и плохо читаемые подписи на стекле. Реестр снова открыт: операторы заносят находки, а keeper вручную собирает панели для спорных фрагментов перед отправкой в закрытое хранилище.

## Деплой

```sh
cd deploy
docker compose up --build -d
```

## Per-instance deploy

Да

## Выдать участникам

`IP:PORT`

## Описание

`upload polyglot -> keeper bot -> authenticated shell injection -> TOCTOU/LPE`.

## Решение

[Эксплойт](solve/solve.py)

## Флаг

`goctf{.{32}}`
