# Assignment 7 — выполнение требований

| Требование | Реализация |
|---|---|
| User model, уникальные email/username | `database/models.py`, таблица `users`, unique-индексы в PostgreSQL |
| Хешированные пароли, не plaintext | `security/passwords.py` — Argon2id, `password_hash` в БД |
| Alembic | `migrations/versions/0002_users_and_scenario_ownership.py` |
| POST /auth/register + Pydantic | `routers/auth.py`, `schemas/auth.py`, `services/auth_service.py` |
| Защита от повторной регистрации | 409 до записи + уникальные индексы в БД |
| POST /auth/login | OAuth2 password form; проверка пароля, JWT access token |
| Неверные credentials | 401 + `WWW-Authenticate: Bearer` |
| JWT Bearer и get_current_user | `security/dependencies.py`; проверка подписи и времени JWT |
| Protected endpoints | GET/POST/PATCH/DELETE roads/scenarios/demands/intersections; analysis и traffic/live |
| Authorization | Роли `user/admin`; запрет записи дорог и чужих сценариев 403 |
| Тестирование | `tests/test_auth.py` + старые тесты, `pytest -q` |
| Shared Git repository | Нужно создать или обновить самостоятельно и отправить ссылку преподавателю |

## Что демонстрировать в первую очередь

Регистрация (201), ошибочный повтор (409), вход (JWT), `/auth/me`, GET без токена (401), запись обычным пользователем (403), редактирование администратором (200), создание собственного сценария и отказ другому пользователю (403), показ таблицы `users` и `scenarios.owner_id` в PostgreSQL.

**Старые сценарии V2 не удаляются:** `owner_id = NULL`, они видны только администратору.

**Чего нет в задании:** публичной регистрации администраторов, email-подтверждения, password reset, коммерческого production-ready frontend. Дополнительно перед публичным развёртыванием нужны HTTPS, rate limiting, secure token storage, audit logs. Это локальная учебная V3.
