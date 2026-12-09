> **Midterm V5:** start with [START_HERE_FINAL_RU.md](START_HERE_FINAL_RU.md). Defense script: [DEFENSE_FINAL_RU.md](DEFENSE_FINAL_RU.md). The original V4 documentation below is retained for assignment history.

# WhatIf Traffic — Almaty / Assignment 8 (Full-stack + Deploy)

## 🌐 Deployed app

**Live:** https://whatif-traffic.onrender.com
**Swagger:** https://whatif-traffic.onrender.com/docs

## Assignment 8 — что сделано

| Требование | Где в коде |
|---|---|
| Фронтенд подключён к FastAPI | `frontend/app.js` → функция `api()` делает `fetch` к бэкенду |
| Главные функции через UI | дороги, создание сценария, анализ, сравнение, удаление (`frontend/app.js`) |
| Данные в PostgreSQL | `database/models.py`, миграции `migrations/versions/` |
| Обработка ошибок API | `api()` в `app.js`: нет сети → сообщение, 401 → выход, 403/409/422 → текст ошибки |
| Регистрация и логин в UI | формы в `index.html`, функции `signUp()` / `signIn()` |
| JWT в запросах | `Authorization: Bearer <token>` добавляется в `api()` |
| Права из Assignment 7 | кнопка «Изменить» дорогу видна только админу; сервер всё равно проверяет `require_admin` (403) |
| Деплой | `render.yaml` + `start_render.sh` (Render: web service + PostgreSQL) |
| Переменные окружения | `DATABASE_URL`, `JWT_SECRET_KEY`, `ADMIN_*`, `ALLOWED_ORIGINS` (см. `.env.example`) |

Фронтенд и бэкенд деплоятся **одним сервисом**: FastAPI отдаёт `frontend/` как статику. Поэтому один URL, нет проблем с CORS. Если фронт захотят вынести отдельно (Netlify/Vercel) — указать его домен в `ALLOWED_ORIGINS`.

## Деплой на Render (5 минут)

1. Залить код в GitHub-репозиторий команды.
2. https://render.com → **New → Blueprint** → выбрать репозиторий. Render прочитает `render.yaml` и создаст:
   - PostgreSQL `whatif-traffic-db` (free),
   - Web service `whatif-traffic` (`DATABASE_URL` подставится сам, `JWT_SECRET_KEY` сгенерируется сам).
3. В настройках сервиса (Environment) заполнить `ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` (тестовый пароль, не личный!).
4. При старте `start_render.sh` делает: `alembic upgrade head` → `seed` → создать админа → `uvicorn`.
5. Открыть `https://<app>.onrender.com/health` → `{"status":"ok","database":"connected","storage":"postgresql"}`.
6. Вставить ссылку наверх этого README.

> Free-план Render «засыпает» после 15 минут без запросов — первый запрос может идти ~30–50 сек. Это нормально.

## Debugging (что чинили)

- Render отдаёт `DATABASE_URL` вида `postgres://...`, а SQLAlchemy с psycopg3 нужно `postgresql+psycopg://...` → добавили замену в `database/session.py`.
- На Render нет интерактивного терминала для `create_admin` → добавили режим `--from-env` (админ из переменных окружения).
- Первый деплой упал: `ADMIN_PASSWORD` был короче 10 символов → `ValidationError` → сервер не стартовал, и pydantic напечатал пароль в логи. Фикс: ловим ошибку, пишем только имя поля (без значения), сервер стартует без админа.
- Порт задаёт хостинг через `$PORT` → `uvicorn --host 0.0.0.0 --port $PORT`.
- Инструменты: DevTools (Network — смотрим статус и заголовок `Authorization`, Console — ошибки JS), Swagger `/docs`, логи Render.
- AI (Claude) использовали для подсказок по конфигу деплоя и поиска причин ошибок; весь код проверили и понимаем сами.

---

# Assignment 7 (база проекта)

**Backend:** FastAPI + Pydantic + PostgreSQL + SQLAlchemy + Alembic + JWT. A small optional HTML/JS UI is included, but all permissions are enforced by FastAPI on the server.

The traffic data and calculations are an **educational simulation**, not live city traffic sensors. V1 traffic features and V2 database support are preserved.

## Mac quick start (Postgres.app)

1. Start the separate **WhatIf Traffic** PostgreSQL 18 instance on **5433**, not your older server on **5432**. Its DB should be named `whatif_traffic`.
2. Unzip this project into `~/Downloads/whatif-traffic-almaty-v3`.
3. Run:

```bash
cd ~/Downloads/whatif-traffic-almaty-v3
chmod +x start_mac.sh
./start_mac.sh
```

The script creates `.venv`, installs packages, generates a random JWT key in `.env` if needed, applies **both** migrations (`0001_initial`, `0002_auth`) without deleting V2 data, loads demo roads only into empty tables, and runs FastAPI on port **8020**. It refuses to use port 5432.

Visit http://127.0.0.1:8020/ for the simple website and http://127.0.0.1:8020/docs for Swagger. `/health` tests database connectivity.

## Create an admin (separate terminal, one time)

```bash
cd ~/Downloads/whatif-traffic-almaty-v3
source .venv/bin/activate
python -m scripts.create_admin
```

Enter an admin username, email and password into the interactive prompts (password input hidden). **No public API endpoint can create an admin**. Do not use actual personal passwords for demo accounts.

## Authorization model

| Action | Regular user | Admin |
|---|---|---|
| Register, login, read profile | Yes | Yes |
| Read roads, intersections, demands, baseline, live demo | Yes (logged in) | Yes |
| Create / update / delete roads, intersections, demands | No (403) | Yes |
| Create a scenario | Yes (owns it) | Yes |
| View/edit/delete/analyze scenarios | Own only | All |
| Compare scenarios | Own only | All |
| Legacy V2 scenarios (owner_id NULL) | Hidden / denied | Allowed |

All private API endpoints require `Authorization: Bearer <token>`; a missing or invalid token gives 401. Authorized users without sufficient permissions get 403. Password hashes use **Argon2id**. JWTs are signed using **HS256** and expire after **30 minutes**. The server reads the actual role and active flag from PostgreSQL on each request, so a user cannot obtain admin rights by changing their token. SessionStorage is used only for the demo webpage; use HTTPS, rate limiting, logging, and secure deployment practices before internet exposure. Logging out clears the browser token but does not revoke already issued JWTs before expiration.

## Swagger demo

1. POST `/auth/register` with e.g. `{"username":"student1","email":"student1@example.com","password":"DemoPass12345"}` (201).
2. POST `/auth/login` (form data) with username/email and password; receives `{access_token,token_type}`. Alternatively click **Authorize** in Swagger and fill OAuth2 username + password.
3. Click **Authorize** / padlock in Swagger, then call `GET /auth/me` and `GET /roads` (200).
4. As regular user, try `PATCH /roads/4` (403).
5. POST `/scenarios` with `{ "name":"Close Baitursynova", "scenario_type":"closure", "road_id":4 }` (201).
6. GET `/scenarios/{id}/analysis` (200). Compare via `/analysis/compare`.
7. Register second user, log in and attempt to edit first user's scenario (403).
8. Log in as admin and repeat operations: admin can manage the entire road network.
9. Stop/restart **FastAPI**, not PostgreSQL. The users and scenarios remain in `whatif_traffic`.

## How to test

```bash
source .venv/bin/activate
python -m pytest -q
python -m alembic current
```

Pytest uses **temporary SQLite** files with FK constraints (does NOT modify your PostgreSQL). Production PostgreSQL integration needs to be verified locally on the Mac after starting Postgres.app. Existing V2 traffic tests and new JWT/auth tests are included.

## Important files

- `routers/auth.py`: registration, login and `/auth/me`.
- `security/passwords.py`: Argon2id hashing/verification.
- `security/tokens.py`: signed JWT creation and validation.
- `security/dependencies.py`: `get_current_user`, `require_admin`, `check_scenario_access`.
- `schemas/auth.py`: Pydantic registration and safe public user model.
- `services/auth_service.py`: unique email/username checks and credentials.
- `database/models.py`: `User`, `Road`, `Scenario` and ownership FK.
- `migrations/versions/0002_users_and_scenario_ownership.py`: migration preserving V2 scenarios.
- `scripts/create_admin.py`: local protected administrator creation.
- `tests/test_auth.py`: success/failure scenarios.

Optional: for a team member who uses Docker rather than Postgres.app, run `./start_docker.sh` with Docker Desktop. The Docker database binds to local port **5434** to avoid colliding with Postgres.app on **5433**. Docker credentials in compose.yaml are for local demonstration ONLY, and must be changed for deployment.

See `ASSIGNMENT_7_CHECKLIST_RU.md` and `DEFENSE_V3_RU.md` for your teacher's checklist and demonstration plan.

## Live traffic from 2GIS

1. Create a key at https://platform.2gis.ru with **Routing API** enabled.
2. Add `DGIS_API_KEY=<key>` to `.env`.
3. In the UI choose **Dynamic** mode (or call `/traffic/live?demo_live=true`).

For each of the 12 road segments the backend requests a car route between its intersections with `traffic_mode=jam`, compares the travel time with free-flow time (`length / speed_kmh`) and uses the median congestion ratio (clamped to 0.5–2.0) as the demand multiplier. Responses are cached for 120 s. The response then has `data_source="2gis_routing_api_jam"`, `is_real_time_data=true` and per-road `road_conditions`. Without a key, or if 2GIS fails, the synthetic rush-hour curve is used.
