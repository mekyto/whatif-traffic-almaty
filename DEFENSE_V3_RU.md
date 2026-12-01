# WhatIf Traffic V3 — что говорить и показывать втроём (список, не речь)

## Студент 1: User management / Registration

- Открывает `database/models.py` и показывает новую таблицу `users` (`id`, `username`, `email`, `password_hash`, `role`, `is_active`).
- Показывает миграцию `0002_auth` в папке `migrations/versions`, объясняет сохранение данных V2.
- Открывает `schemas/auth.py` и `security/passwords.py` — Pydantic, Argon2id.
- Демонстрирует `POST /auth/register` (201) и повтор того же email (409).
- В `psql` показывает `SELECT id, username, email, role, left(password_hash, 9) AS hash_prefix FROM users;` — **не показывает пароли или полные хеши**.

## Студент 2: Authentication / JWT

- Открывает `routers/auth.py`: `POST /auth/login` (форма), `GET /auth/me`.
- Показывает `security/tokens.py`: JWT `sub`, `exp`, `iss`, подпись HS256, TTL 30 мин.
- Показывает `security/dependencies.py`: `get_current_user`.
- В Swagger: GET `/roads` без токена → 401; **Authorize** → логин/пароль → GET `/auth/me` 200; ошибочный пароль → 401.
- Объясняет разницу authentication = кто ты, authorization = что тебе разрешено.

## Студент 3: Authorization / Legacy

- Показывает `require_admin` и `check_scenario_access` из `security/dependencies.py`.
- Обычный пользователь: PATCH `/roads/4` → 403, POST `/scenarios` → 201.
- Второй пользователь: DELETE чужого сценария → 403.
- Администратор: PATCH `/roads/4` → 200, может управлять системными данными.
- Проверяет старые три сценария и `GET /analysis/compare`.
- В `psql`: `SELECT id, name, road_id, owner_id FROM scenarios;` и `SELECT version_num FROM alembic_version;`.

## Ответы на главные вопросы

- **Почему JWT?** Подписанный токен позволяет серверу подтвердить личность без повторной передачи пароля.
- **Где пароль?** В PostgreSQL только Argon2id-хеш; исходный пароль не сохраняется.
- **Почему не у всех админ?** Регистрация всегда создаёт `user`; отдельный доверенный CLI создаёт `admin`.
- **Что 401/403?** 401 = не прошёл вход/токен недействителен, 403 = личность известна, но права недостаточны.
- **Что сделали в БД?** Добавили таблицу users, внешний ключ scenarios.owner_id, новую миграцию Alembic.
- **Как не потеряли V2?** Новая миграция добавляет поля без удаления старых таблиц; `owner_id` у старых сценариев NULL, управляет ими только администратор.
