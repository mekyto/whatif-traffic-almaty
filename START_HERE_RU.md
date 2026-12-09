# Как запустить WhatIf Traffic V3 на Mac

1. Убедись, что Postgres.app запущен: **WhatIf Traffic — Running — Port 5433**. Другой сервер 5432 не трогаем.
2. Распакуй ZIP: папка должна называться `whatif-traffic-almaty-v3`.
3. Открой Terminal и **по одной команде** введи:

```bash
cd ~/Downloads/whatif-traffic-almaty-v3
chmod +x start_mac.sh
./start_mac.sh
```

Это настроит Python 3.14, библиотеки, секрет JWT, две миграции и загрузку демонстрационных дорог. Порт сайта **8020**, БД **5433**. Не закрывай терминал с работающим сервером.

Сайт: `http://127.0.0.1:8020/` (вводи вручную, без звёздочек); Swagger: `http://127.0.0.1:8020/docs`.

## Администратор

Открой **новую вкладку Terminal** (не останавливая FastAPI):

```bash
cd ~/Downloads/whatif-traffic-almaty-v3
source .venv/bin/activate
python -m scripts.create_admin
```

Введи логин латиницей, почту и пароль (от 10 символов). Этот аккаунт будет с ролью `admin`. Только он может менять дороги, перекрёстки и транспортный спрос. Обычные аккаунты создаются на сайте или через `POST /auth/register`.

## Быстрая проверка Swagger

1. `POST /auth/register` — создаём `user` (201).
2. `POST /auth/login` — вводим username/password как поля формы (200, JWT).
3. Нажимаем **Authorize** в Swagger и вводим username/password, Swagger самостоятельно получает JWT.
4. `GET /auth/me` — проверяем пользователя (200).
5. `GET /roads` — список дорог (200); без токена — 401.
6. `POST /scenarios` с `road_id:4` и `scenario_type:"closure"` — 201. Можно смотреть `/scenarios/{id}/analysis`.
7. От другого пользователя попытка удалить чужой сценарий — 403.
8. Попытка обновить дорогу обычным пользователем — 403, администратором — 200.
9. Проверяем сохранение users/scenarios после **перезапуска FastAPI**.

## Важное о миграции

`python -m alembic upgrade head` применяет `0002_auth`, добавляет таблицу `users` и `owner_id` для сценариев **без очистки существующих записей**. Старые сценарии V2 имеют `owner_id = NULL` и доступны только администратору. Не удаляй базу `whatif_traffic` и не запускай `alembic downgrade base` на реальных данных.

## Проверка тестов

В новом терминале с активированным .venv:

```bash
python -m pytest -q
```

Если на 8020 занят порт, сначала останови старый FastAPI через Ctrl+C. Скрипт рассчитан на Postgres.app и **не требует Docker**.
