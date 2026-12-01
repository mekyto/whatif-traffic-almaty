#!/usr/bin/env bash
# Start command on Render: migrations -> demo data -> admin -> server.
set -e
python -m alembic upgrade head
python -m scripts.seed
python -m scripts.create_admin --from-env
exec python -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
