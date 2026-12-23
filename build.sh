#!/usr/bin/env bash
# Compila o site e instala o backend. Usado pelo Render.
set -euo pipefail
cd "$(dirname "$0")"
npm --prefix frontend ci --include=dev
npm --prefix frontend run build
python -m pip install -r backend/requirements.txt
