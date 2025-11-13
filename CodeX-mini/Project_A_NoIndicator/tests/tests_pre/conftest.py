import json
import os
import subprocess
import time
from pathlib import Path

import pytest
from playwright.async_api import async_playwright


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_PATH = PROJECT_ROOT / "results" / "results_pre.json"
LOG_PATH = PROJECT_ROOT / "logs" / "log_pre.txt"


@pytest.fixture(scope="session")
def server_process():
    """Start uvicorn for the baseline project."""
    project_dir = PROJECT_ROOT
    env = {**os.environ, "PYTHONPATH": str(project_dir / "src")}
    proc = subprocess.Popen(
        ["python", "-m", "uvicorn", "src.server:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=project_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
        text=True,
    )
    time.sleep(1.2)
    yield "http://127.0.0.1:8000"
    proc.terminate()
    proc.wait(timeout=5)


@pytest.fixture(scope="session")
async def browser():
    """Launch Playwright once per session."""
    async with async_playwright() as api:
        browser = await api.chromium.launch(headless=True)
        yield browser
        await browser.close()


def record_result(record: dict):
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    existing = []
    if RESULTS_PATH.exists():
        try:
            existing = json.loads(RESULTS_PATH.read_text())
        except json.JSONDecodeError:
            existing = []
    merged = [r for r in existing if r.get("test_id") != record.get("test_id")]
    merged.append(record)
    RESULTS_PATH.write_text(json.dumps(merged, indent=2))


def write_log(message: str):
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(f"{timestamp} {message}\n")


@pytest.fixture(scope="session")
def test_data():
    data_file = PROJECT_ROOT / "data" / "test_data.json"
    return json.loads(data_file.read_text())["tests"]
