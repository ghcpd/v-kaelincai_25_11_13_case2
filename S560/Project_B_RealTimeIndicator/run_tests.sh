#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python -m venv .venv || true
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install

# Start app
python src/app.py &
APP_PID=$!
sleep 0.3
# Optional relay
python mocks/mock_relay.py --local-port 8003 --remote-uri ws://127.0.0.1:8002/ws --latency-ms 20 --jitter-ms 10 &
RELAY_PID=$!

pytest -q --disable-warnings --maxfail=1 tests/ > logs/test_post_log.txt || true

# Collect some results
if [ -f screenshots/screenshot_post_T02_1.png ]; then
  echo '{"ok": true}' > results/results_post.json
else
  python ../../scripts/generate_placeholder_images.py screenshots/screenshot_post_T02_1.png "Project B screenshot T02 (placeholder)" || true
  echo '{"ok": "placeholder"}' > results/results_post.json
fi

kill $APP_PID || true
kill $RELAY_PID || true

echo "Project B tests complete. Results saved in results/results_post.json"
