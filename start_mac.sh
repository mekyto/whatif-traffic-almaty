#!/usr/bin/env bash
# Compatibility alias: macOS install uses Postgres.app, not Docker.
set -euo pipefail
cd "$(dirname "$0")"
exec bash ./start_postgres_app.sh
