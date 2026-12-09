# Защита WhatIf Traffic — 3 человека / 7–9 минут

Презентация на английском. Ниже пример английского выступления; распределите имена самостоятельно. Каждый должен понимать весь проект, а не только свою часть. Не утверждайте, что данные реальные или приложение уже опубликовано на Render, если не проверили это.

## Участник 1 — Product & Frontend (слайды 1–3, 2–3 минуты)
“Imagine a road is closed for construction. How can a planner estimate the consequences before changing the real network? WhatIf Traffic is an educational decision-support web application for Almaty. Our target audience is transport planning students, researchers and urban mobility analysts. We model a simplified network of nine intersections and twelve road segments. Users can explore road congestion, select a road, run three types of what-if scenarios and compare results.”

Демо: открыть dashboard, объяснить KPI, нажать дорогу №4, показать фильтр. “The map is an interactive SVG schematic, not a geographic or sensor-based map. The frontend uses vanilla HTML, CSS and JavaScript. It sends authenticated fetch requests and renders the JSON returned by FastAPI.”

## Участник 2 — Backend & Simulation (слайды 4–6, 3 минуты)
“The backend follows a layered architecture. FastAPI routers validate requests with Pydantic and call services. SQLAlchemy reads the road network and origin-destination demand from the database. The simulator models a weighted undirected graph. Intersections are vertices and roads are edges. Dijkstra finds the lowest-cost route for each batch of up to fifty vehicles. As volumes increase, travel costs increase. Closing a road removes it from the graph; a bus lane reduces car capacity, while signal timing adjusts effective capacity.”

Демо: сценарий closure на №4, показать 8.27 → 10.58 мин, карту после, график; создать bus lane и signal 80%. “We compare alternatives using the same input demand. In the fixed demo dataset the signal scenario achieves 8.13 minutes, with one congested road.”

## Участник 3 — Database, Security, Testing (слайды 7–9, 2–3 минуты)
“PostgreSQL persists users, intersections, roads, demands and scenario definitions. SQLAlchemy maps Python models to relational tables. Alembic applies schema migrations. Passwords are hashed with Argon2, and the signed JWT expires after thirty minutes. The server checks the user role and scenario ownership. Regular users cannot edit roads or access another user's scenarios. Admins can manage roads. Scenario comparison first minimizes unserved vehicles, then average travel time, then congested roads. We have a fixed mode for reproducibility and a separate SQLite local backup for demonstrations.”

Демо: сравнить сценарии, показать /docs, /health, сохранение после перезагрузки. “We ran 39 automated tests using SQLite and tested the live HTTP API. The remaining limitation is that this is an illustrative, synthetic model, not a calibrated city traffic prediction.”

## Вопросы и ответы для всех
| Вопрос | Ответ / где в коде |
|---|---|
| What is REST? | HTTP resources with GET, POST, PATCH, DELETE; `routers/`. |
| Why FastAPI? | Pydantic validation, OpenAPI docs, clear endpoints; `main.py`. |
| How does login work? | POST /auth/login checks Argon2 hash; returns signed JWT; frontend sends Bearer header. `routers/auth.py`, `security/`. |
| Authentication vs authorization? | Identify user vs check permissions. `security/dependencies.py`. |
| Why not trust frontend admin buttons? | Anyone could send requests directly; backend enforces role/ownership. |
| What are 401, 403, 404, 409, 422? | Unauthorized, forbidden, not found, conflict, validation error. |
| What is ORM? | Object-relational mapping; SQLAlchemy translates model operations into SQL. `database/models.py`. |
| What is a migration? | Versioned schema change; Alembic upgrade head. Existing data preserved by auth migration. |
| What is a foreign key? | Reference to another row; scenarios.road_id → roads.id; owner_id → users.id. |
| Why Dijkstra? | Edge costs are nonnegative; finds lowest-cost path at the current assignment state. `services/traffic_service.py`. |
| Time formula? | t = (length/speed)*60*(1+0.8*(volume/capacity)^2). Closed roads are excluded to avoid division by zero. |
| How is average travel time calculated? | Sum of road volume × final road time divided by served vehicles, weighted across the network. |
| Why batches? | Route costs update as demand is assigned; this is an approximation, not a traffic equilibrium. |
| Closure vs bus lane? | Closure: capacity 0 and edge excluded; bus lane: capacity × (lanes−1)/lanes. Signal: capacity × new green ratio / old ratio. |
| Is this live traffic? | No, time-dependent synthetic values; fixed mode uses base demands. |
| What is saved? | Scenario settings and users, roads, demand etc.; analysis is recomputed, not stored as historical snapshots. |
| Why SQLite backup? | Local demo without external DB; PostgreSQL remains main database. |
| What is the limitation? | Synthetic small undirected graph, approximate assignment, no bus passenger outcomes, no calibrated sensor data. |
| What would you improve? | Real validated traffic inputs, geographic road graph, more realistic multimodal simulation and traffic signal constraints. |
