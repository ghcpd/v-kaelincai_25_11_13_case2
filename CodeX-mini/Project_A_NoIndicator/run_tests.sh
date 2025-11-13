#!/usr/bin/env bash
set -euo pipefail

if [ ! -d ".venv" ]; then
  ./setup.sh
fi

source .venv/bin/activate

mkdir -p logs results screenshots

SERVER_LOG="logs/server_pre.txt"
MOCK_LOG="logs/mock_pre.txt"

python -m uvicorn src.server:app --host 127.0.0.1 --port 8000 >"$SERVER_LOG" 2>&1 &
SERVER_PID=$!
python mocks/mock_realtime_server.py --port 5678 >"$MOCK_LOG" 2>&1 &
MOCK_PID=$!

trap 'kill $SERVER_PID $MOCK_PID >/dev/null 2>&1' EXIT

sleep 2

pytest tests/tests_pre > logs/pytest_pre.txt 2>&1

kill "$SERVER_PID" "$MOCK_PID" >/dev/null 2>&1 || true
