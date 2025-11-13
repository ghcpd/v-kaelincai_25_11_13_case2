import subprocess, time, json
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_PORT = 8002

@pytest.fixture(scope='session', autouse=True)
def start_app(tmp_path_factory):
    proc = subprocess.Popen(['python', 'src/app.py'], cwd=ROOT)
    time.sleep(.5)
    yield
    proc.terminate(); proc.wait()


def test_reconnect_restores_state(start_app):
    results = {'id':'T05', 'assertions': []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page1 = browser.new_context().new_page(); page1.goto(f'http://127.0.0.1:{APP_PORT}/?user=kaelin')
        page2 = browser.new_context().new_page(); page2.goto(f'http://127.0.0.1:{APP_PORT}/?user=maria')
        time.sleep(0.3)
        page1.click('#title-input'); page1.fill('#title-input','Reconnect Done');
        time.sleep(0.2)
        # Simulate disconnect by reloading page1
        page1.reload(); time.sleep(0.3)
        # After reload, it should rejoin and presence should still include both
        avatars = page2.text_content('#avatar-strip')
        results['assertions'].append({'after_reconnect_avatars': avatars})
        assert 'kaelin' in avatars and 'maria' in avatars
        page2.screenshot(path=ROOT / 'screenshots' / 'screenshot_post_T05_reconnect.png')
        browser.close()
        with open(ROOT / 'results' / 'results_post_T05.json', 'w') as f:
            json.dump(results, f, indent=2)

if __name__ == '__main__':
    pytest.main([__file__])
