import subprocess, time, json
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_PORT = 8002

@pytest.fixture(scope='session', autouse=True)
def start_app(tmp_path_factory):
    app_proc = subprocess.Popen(['python', 'src/app.py'], cwd=ROOT)
    time.sleep(.5)
    yield
    app_proc.terminate(); app_proc.wait()


def test_conflict_dialog_appears(start_app):
    results = {'id': 'T04', 'assertions': []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx1 = browser.new_context(); page1 = ctx1.new_page(); page1.goto(f'http://127.0.0.1:{APP_PORT}/?user=kaelin')
        ctx2 = browser.new_context(); page2 = ctx2.new_page(); page2.goto(f'http://127.0.0.1:{APP_PORT}/?user=maria')
        time.sleep(0.5)
        # two users focus same field with overlapping ranges
        page1.locator('#title-input').click(); page1.locator('#title-input').fill('Hello Kaelin')
        page2.locator('#title-input').click(); page2.locator('#title-input').fill('Hello Maria')
        # Wait for commits to be broadcast
        page1.locator('#title-input').blur(); page2.locator('#title-input').blur();
        time.sleep(0.4)
        # The conflict dialog should be visible
        conflict_el = page1.query_selector('#conflict-modal')
        visible = conflict_el and (conflict_el.evaluate('e => getComputedStyle(e).display') != 'none')
        results['assertions'].append({'conflict_visible': bool(visible)})
        page1.screenshot(path=ROOT / 'screenshots' / 'screenshot_post_T04_conflict.png')
        with open(ROOT / 'results' / 'results_post_T04.json', 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2)
        browser.close()

if __name__ == '__main__':
    pytest.main([__file__])
