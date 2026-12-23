#!/usr/bin/env bash
# Atualiza o banco e inicia o servidor. Usado pelo Render.
set -euo pipefail
cd "$(dirname "$0")/backend"
python -m alembic upgrade head
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips='*'
