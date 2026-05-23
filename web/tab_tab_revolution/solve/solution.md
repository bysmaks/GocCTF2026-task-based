# Идея

Вызов выглядит как обычный «сайт с пользовательскими HTML-сниппетами», но пользовательский код выполняется не в origin приложения, а в изолированной песочнице:

- `/view/:id` показывает iframe
- iframe грузит `/sandbox/:id`
- у `/sandbox/:id` стоит CSP `sandbox allow-scripts allow-popups allow-popups-to-escape-sandbox`

То есть JS есть, а доступ к origin/cookies напрямую отсутствует.

## Ключевая часть

На сайте есть helper `/sync`, который используется как «доверенный popup bridge».

Логика helper такая:

1. если есть `window.opener`, helper шлет в opener сообщение `bridge-ready`;
2. затем ждет сообщение `INIT_TRUST`;
3. проверяет только то, что `event.source === window.opener`;
4. **не проверяет `event.origin`**;
5. после этого делает authenticated fetch на `/api/admin/bootstrap`;
6. берет токен и отправляет его обратно в opener через `postMessage(..., "*")`.

Админ-бот заходит на обертку нашей страницы и уже авторизован как admin. Поэтому, если наша песочница откроет `/sync`, то helper достанет **настоящий admin bootstrap token** и сам отправит его обратно в нашу страницу.

## Что нужно сделать

1. Создать пользовательскую страницу со скриптом.
2. В скрипте:
   - вызвать `window.open("/sync", ...)`;
   - дождаться `bridge-ready`;
   - отправить `INIT_TRUST`;
   - дождаться `TRUST_SYNC` и вытащить `token`;
   - отправить токен на `/collect/<page_id>?token=...` через `Image`.
3. Отправить страницу на `/api/report`.
4. После визита бота получить токен через `/api/loot/<page_id>`.
5. Открыть `/redeem?token=...` — сервер создаст постоянную admin-сессию.
6. Открыть `/admin` и забрать флаг.

Автоматизация есть в [solve.py](solve/solve.py).
