# Is that a meme or an ucucuga? | Easy | Forensic

## Информация

Religion is a joke.
We are all pawns, controlled by something greater: Memes.
The DNA of the soul.

## Деплой
не требуется

## Per-instance deploy

Нет

## Выдать участникам

[public/traffic.pcap](public/traffic.pcap)

## Описание

Сотрудник работал с внутренним файловым порталом `NimbusDrive`: логинился, загружал и скачивал документы, менял настройки профиля.
Трафика много, но один из `multipart/form-data` POST-запросов использован не по назначению.

## Решение

Нужно нaйти POST-запросы на `/api/support/tickets/draft`, вытащить `boundary=` из `Content-Type`, выделить куски и декодировать как `base64url`.

Пример авторского восстановления:

```bash
python3 solve/solve.py public/traffic.pcap flag.txt
```

## Флаг

`goctf{r@nd0m_m3m3_ch@113ng3_n0nc3_a4a93a10ce3}`
