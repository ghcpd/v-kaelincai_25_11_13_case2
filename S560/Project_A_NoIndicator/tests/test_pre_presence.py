import os
import time
import json
import subprocess
import pytest
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_PORT = 8001

@pytest.fixture(scope='session', autouse=True)
def start_servers(tmp_path_factory):
    # Start the simple FastAPI dev server
    venv_python = 'python'
    p = subprocess.Popen([venv_python, 'src/app.py'], cwd=ROOT)
    time.sleep(0.5)
    yield
    p.terminate()
    p.wait()


def test_baseline_page_has_no_indicator(start_servers):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        page.goto(f'http://127.0.0.1:{APP_PORT}/')
        # Check that avatars and status area displays the baseline "no indicator"
        text = page.text_content('#avatars')
        assert text and 'no indicator' in text.lower()
        # Take screenshot for baseline
        Path(ROOT / 'screenshots').mkdir(exist_ok=True)
        page.screenshot(path=ROOT / 'screenshots' / 'screenshot_pre_T01_1.png')
        # Write a small result
        from datetime import datetime
        res = {"id":"T01", "avatars_text": text, "timestamp": datetime.utcnow().isoformat()}
        (ROOT / 'results' / 'results_pre.json').write_text(__import__('json').dumps(res))
        browser.close()

if __name__ == '__main__':
    pytest.main([__file__])
