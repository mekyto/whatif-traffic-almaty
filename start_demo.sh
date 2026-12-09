#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
source .venv/bin/activate
if ! python -c 'import fastapi, sqlalchemy, dotenv, jwt, argon2, multipart, uvicorn' >/dev/null 2>&1; then
  python -m pip install -r requirements.txt
fi
exec python -m scripts.local_demo
