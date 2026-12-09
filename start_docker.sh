#!/usr/bin/env bash
# Optional Docker mode: binds localhost:5434, never the user's Postgres.app 5433/5432.
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
  echo 'Docker Desktop is missing or stopped. Use start_mac.sh for Postgres.app.' >&2
  exit 1
fi
if [[ ! -d .venv ]]; then python3.14 -m venv .venv; fi
source .venv/bin/activate
python -m pip install -r requirements.txt
python - <<'PYIN'
from pathlib import Path
from urllib.parse import urlsplit
from dotenv import dotenv_values
from secrets import token_urlsafe
file = Path('.env')
if not file.exists():
    file.write_text(
        'DATABASE_URL=postgresql+psycopg://traffic_user:traffic_dev_password@127.0.0.1:5434/whatif_traffic\n'
        f'JWT_SECRET_KEY={token_urlsafe(48)}\n'
    )
    file.chmod(0o600)
else:
    params = dotenv_values(file)
    url = urlsplit(params.get('DATABASE_URL', ''))
    if url.port != 5434 or url.path != '/whatif_traffic':
        raise SystemExit('STOP: existing .env targets another database. Do not overwrite it. Use start_mac.sh for Postgres.app.')
    if not params.get('JWT_SECRET_KEY') or len(params['JWT_SECRET_KEY']) < 32:
        raise SystemExit('Set JWT_SECRET_KEY in .env to a random 32+ character value.')
PYIN
unset DATABASE_URL JWT_SECRET_KEY
docker compose up -d --wait
python -m alembic upgrade head
python -m scripts.seed
exec python -m uvicorn main:app --reload --port 8020
