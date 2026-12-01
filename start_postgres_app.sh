#!/usr/bin/env bash
# Run WhatIf Traffic V3 on macOS with the existing separate Postgres.app instance.
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v python3.14 >/dev/null 2>&1; then
  echo 'Python 3.14 is required. Check: python3.14 --version' >&2
  exit 1
fi
if [[ ! -d .venv ]]; then
  python3.14 -m venv .venv
fi
source .venv/bin/activate
python -m pip install -r requirements.txt

# Preserve existing .env. If absent, use the already-created dedicated database
# on port 5433, NEVER the separate client's server on port 5432.
python - <<'PYIN'
from pathlib import Path
from getpass import getuser
from secrets import token_urlsafe
from urllib.parse import quote, urlsplit
from dotenv import dotenv_values

file = Path('.env')
if not file.exists():
    user = quote(getuser(), safe='')
    file.write_text(
        f'DATABASE_URL=postgresql+psycopg://{user}@127.0.0.1:5433/whatif_traffic\n'
        f'JWT_SECRET_KEY={token_urlsafe(48)}\n'
    )
    file.chmod(0o600)
    print('Created local .env for dedicated WhatIf Traffic PostgreSQL (5433).')
else:
    config = dotenv_values(file)
    url = config.get('DATABASE_URL', '')
    parsed = urlsplit(url)
    if parsed.port != 5433 or parsed.path != '/whatif_traffic':
        raise SystemExit(
            'STOP: DATABASE_URL in .env must point to port 5433 and database whatif_traffic. '
            'This safety check prevents accidentally changing another project on 5432.'
        )
    secret = config.get('JWT_SECRET_KEY')
    if not secret:
        with file.open('a') as f:
            f.write(f'\nJWT_SECRET_KEY={token_urlsafe(48)}\n')
        file.chmod(0o600)
        print('Added a locally generated random JWT secret to .env.')
    elif len(secret) < 32:
        raise SystemExit('JWT_SECRET_KEY in .env is too short; replace with a random 32+ character secret.')
PYIN

# Read credentials from the checked .env, not from unrelated shell exports.
unset DATABASE_URL JWT_SECRET_KEY
python -m alembic upgrade head
python -m scripts.seed
printf '\nSite: http://127.0.0.1:8020/\nSwagger: http://127.0.0.1:8020/docs\n'
printf 'Create an admin in another terminal: source .venv/bin/activate && python -m scripts.create_admin\n\n'
exec python -m uvicorn main:app --reload --port 8020
