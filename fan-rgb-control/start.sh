#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Backend (FastAPI em http://127.0.0.1:8787)"
cd "$ROOT/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8787 &
BACKEND_PID=$!

echo "==> Frontend (Vite em http://127.0.0.1:5174)"
cd "$ROOT/frontend"
npm install
npm run dev &
FRONTEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo
echo "Fan RGB Control pronto."
echo "1. Instale e inicie o OpenRGB com Server habilitado."
echo "2. Abra http://127.0.0.1:5174"
echo

wait
