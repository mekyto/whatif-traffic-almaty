# Что добавлено в WhatIf Traffic V3 (сравнение с V2)

**Наша основная задача в Assignment 7** — добавить пользователей, регистрацию, вход по паролю, JWT Bearer и разграничение прав, не ломая PostgreSQL и симуляцию из предыдущих заданий.

## Новые файлы

- `schemas/auth.py`: Pydantic-проверки логина, email и пароля; безопасный формат ответа `UserPublic`, в котором нет пароля и хеша.
- `routers/auth.py`: `POST /auth/register` (201), `POST /auth/login` (200, выдаёт JWT), `GET /auth/me` (200).
- `services/auth_service.py`: проверка уникальности username/email, регистрация и поиск пользователя при логине.
- `security/passwords.py`: `hash_password()` и `verify_password()` через Argon2id. Пароль не хранится открытым текстом.
- `security/tokens.py`: выдача и проверка подписанного JWT с `sub`, `iat`, `exp`, `iss` (30 минут).
- `security/dependencies.py`: `get_current_user` (авторизация по токену), `require_admin` (роль), `check_scenario_access` (проверка владельца).
- `migrations/versions/0002_users_and_scenario_ownership.py`: миграция, добавляющая таблицу `users` и поле `scenarios.owner_id`, сохраняя V2-данные.
- `scripts/create_admin.py`: доверенное создание администратора через терминал (не через открытую регистрацию).
- `tests/test_auth.py`: тесты валидных/невалидных паролей, токенов, прав и миграций.
- `start_postgres_app.sh`: удобный запуск для Mac c Postgres.app (порт БД 5433 и порт API 8020).

## Изменённые файлы

- `database/models.py`: пятая таблица `users` с `id`, `username`, `email`, `password_hash`, `role`, `is_active`. У `Scenario` появилось поле `owner_id` (FK на users.id).
- `schemas/scenario.py`: у выходной модели сценария теперь есть `owner_id`.
- `services/scenario_service.py`: при создании записывается владелец; обычный пользователь в списке видит только свои сценарии.
- `routers/{roads,demands,intersections,scenarios,analysis,live}.py`: добавлены зависимости проверки JWT и разрешений.
- `main.py`: подключён auth-роутер, версия API 3.0.0.
- `frontend/index.html`, `frontend/app.js`, `frontend/style.css`: простая форма входа/регистрации и передача токена с запросами, без сложного дизайна.
- `requirements.txt`: PyJWT, argon2-cffi, python-multipart.
- `start_mac.sh`: теперь запускает **Postgres.app**, не требует Docker.

## Какие действия разрешены

- Без токена приватные GET/POST/PATCH/DELETE возвращают **401**.
- С токеном обычный пользователь может читать дороги и создавать/менять **только свои** сценарии. Запись дорог/спроса/перекрёстков запрещена (**403**).
- Администратор может управлять дорогами и любыми сценариями. Admin создаётся только доверенным CLI.
- Сценарии, созданные до V3, не удаляются: они имеют `owner_id = NULL` и видны **только администратору**.
- Неправильный пароль — **401**, повторный email/username — **409**, невалидные данные регистрации — **422**.

## Что осталось от старых версий

- Работающие `GET /roads`, `POST /scenarios`, `GET /analysis/baseline`, `GET /analysis/compare`, `/traffic/live`.
- Три сценария перекрытия, автобусной полосы и изменения зелёного сигнала.
- 12 учебных участков улиц Алматы, PostgreSQL, SQLAlchemy, Alembic.
- Изменения дорожной сети и сценарии продолжают храниться в PostgreSQL.

## Как доказать на защите

1. POST /auth/register → 201; попытка зарегистрировать такой же email → 409.
2. POST /auth/login → JWT. GET /auth/me с токеном → 200; без → 401.
3. Пользователь пытается PATCH /roads/4 → 403; администратор → 200.
4. Пользователь А создал сценарий; пользователь Б пытается его удалить → 403.
5. В PostgreSQL показать `users` и `scenarios.owner_id`, в Alembic показать текущую миграцию `0002_auth`.
6. Перезапустить FastAPI и убедиться, что пользователь/сценарий остались.

**Проверка:** автоматические тесты выполнялись в изолированной тестовой SQLite, поэтому перед защитой отдельно запусти PostgreSQL на Mac и проверь JWT, миграцию и сохранение через Swagger.
