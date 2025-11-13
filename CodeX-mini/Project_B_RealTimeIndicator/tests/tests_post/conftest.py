import json
import os
import subprocess
import time
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_PATH = PROJECT_ROOT / "results" / "results_post.json"
LOG_PATH = PROJECT_ROOT / "logs" / "log_post.txt"
SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
DATA_PATH = PROJECT_ROOT / "data" / "test_data.json"

SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

if not RESULTS_PATH.exists():
    RESULTS_PATH.write_text("[]")


def append_result(record):
    try:
        existing = json.loads(RESULTS_PATH.read_text())
    except json.JSONDecodeError:
        existing = []
    existing = [r for r in existing if r.get("test_id") != record.get("test_id")]
    existing.append(record)
    RESULTS_PATH.write_text(json.dumps(existing, indent=2))


def write_log(entry: str):
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(f"{timestamp} {entry}\n")


@pytest.fixture(scope="session")
def server_process():
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")}
    proc = subprocess.Popen(
        ["python", "-m", "uvicorn", "src.server:app", "--host", "127.0.0.1", "--port", "8100"],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
        text=True,
    )
    time.sleep(1.3)
    yield "http://127.0.0.1:8100"
    proc.terminate()
    proc.wait()


@pytest.fixture(scope="session")
def mock_realtime():
    proc = subprocess.Popen(
        ["python", "mocks/mock_realtime_server.py", "--latency-ms", "45", "--loss-rate", "0.02", "--port", "5679"],
        cwd=PROJECT_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    yield
    proc.terminate()
    proc.wait()


@pytest.fixture(scope="session")
async def browser():
    async with async_playwright() as api:
        browser = await api.chromium.launch(headless=True)
        yield browser
        await browser.close()


@pytest.fixture(scope="session")
def test_cases():
    content = DATA_PATH.read_text()
    return json.loads(content)["tests"]
