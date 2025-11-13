# Project A — Baseline (No Real-Time Indicator)

This is the pre-feature baseline demonstrating no presence or real-time indicators.

Requirements: Python 3.9+, venv, Playwright

To run tests:
- `bash setup.sh` — prepare virtualenv and dependencies
- `bash run_tests.sh` — start servers, run tests, save results

Files to note:
- `src/app.py` — FastAPI server with static client
- `mocks/mock_server.py` — small mock recorder that simulates server latency and packet loss
- `tests/` — baseline unit and E2E tests
- `results/`, `logs/`, `screenshots/` — artifacts produced by tests

