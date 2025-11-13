import subprocess, time, json
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_PORT = 8002

@pytest.fixture(scope='session', autouse=True)
def start_app_and_relay(tmp_path_factory):
    app_proc = subprocess.Popen(['python', 'src/app.py'], cwd=ROOT)
    time.sleep(.5)
    relay_proc = subprocess.Popen(['python', 'mocks/mock_relay.py', '--local-port', '8003', '--remote-uri', 'ws://127.0.0.1:8002/ws', '--latency-ms', '80', '--jitter-ms', '60', '--loss', '0.02'], cwd=ROOT)
    time.sleep(.5)
    yield
    app_proc.terminate(); relay_proc.terminate(); app_proc.wait(); relay_proc.wait()


def test_cursor_sync(start_app_and_relay):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx1 = browser.new_context(); page1 = ctx1.new_page(); page1.goto(f'http://127.0.0.1:{APP_PORT}/?user=kaelin')
        ctx2 = browser.new_context(); page2 = ctx2.new_page(); page2.goto(f'http://127.0.0.1:{APP_PORT}/?user=maria')
        time.sleep(0.4)
        # Move cursor in doc for kaelin
        ta = page1.locator('#editable-doc')
        ta.click(); page1.keyboard.type('Hello World'); page1.click('#title-input')
        page1.click('#editable-doc'); page1.keyboard.press('ArrowRight');
        time.sleep(0.2)
        # Check for cursor labels on page2
        found = page2.query_selector('#cursor-kaelin') is not None
        page2.screenshot(path=ROOT / 'screenshots' / 'screenshot_post_T03_cursor.png')
        assert found
        browser.close()

if __name__ == '__main__':
    pytest.main([__file__])
