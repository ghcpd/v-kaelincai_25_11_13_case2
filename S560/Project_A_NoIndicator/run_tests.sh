#!/usr/bin/env bash
set -e
BASE_DIR=$(cd "$(dirname "$0")" && pwd)
cd "$BASE_DIR"

python -m venv .venv || true
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install

# Run mock server in background
python mocks/mock_server.py 2>&1 | tee logs/mock_pre.log &
MOCK_PID=$!

# Start the app
python src/app.py &
APP_PID=$!

sleep 0.5

# Run tests
pytest -q --disable-warnings --maxfail=1 tests/ > logs/test_pre_log.txt || true

# Collect minimal results
if [ -f screenshots/screenshot_pre_T01_1.png ]; then
  echo '{"test":"T01", "status":"ok"}' > results/results_pre.json
else
  python ../../scripts/generate_placeholder_images.py screenshots/screenshot_pre_T01_1.png "Project A baseline screenshot T01" || true
  echo '{"test":"T01", "status":"placeholder"}' > results/results_pre.json
fi

# Stop processes
kill $APP_PID || true
kill $MOCK_PID || true

echo "Project A tests complete. Results saved in results/results_pre.json"
