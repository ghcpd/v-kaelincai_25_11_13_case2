import subprocess, time, json
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_PORT = 8002

@pytest.fixture(scope='session', autouse=True)
def start_app_and_relay(tmp_path_factory):
    # Start app
    app_proc = subprocess.Popen(['python', 'src/app.py'], cwd=ROOT)
    time.sleep(.5)
    # Start relay with some latency to simulate network
    relay_proc = subprocess.Popen(['python', 'mocks/mock_relay.py', '--local-port', '8003', '--remote-uri', 'ws://127.0.0.1:8002/ws', '--latency-ms', '20', '--jitter-ms', '10'], cwd=ROOT)
    time.sleep(.5)
    yield
    app_proc.terminate(); relay_proc.terminate(); app_proc.wait(); relay_proc.wait()


def test_presence_and_status(start_app_and_relay):
    results = {'id': 'T02', 'assertions': []}
    with sync_playwright() as p:
        bros = p.chromium.launch(headless=True)
        # user kaelin
        ctx1 = bros.new_context()
        page1 = ctx1.new_page()
        page1.goto(f'http://127.0.0.1:{APP_PORT}/?user=kaelin')
        # user maria
        ctx2 = bros.new_context()
        page2 = ctx2.new_page()
        page2.goto(f'http://127.0.0.1:{APP_PORT}/?user=maria')
        time.sleep(.4)
        # The server is expected to broadcast presence; we check avatar render
        avatars = page1.text_content('#avatar-strip')
        assert avatars and 'kaelin' in avatars and 'maria' in avatars
        results['assertions'].append({'avatars_present': True})
        # kaelin starts editing title-> check status text on maria's page
        page1.click('#title-input')
        page1.type('#title-input', 'X')
        time.sleep(0.25)
        status_text = page2.text_content('#status')
        results['assertions'].append({'status_text': status_text})
        page2.screenshot(path=ROOT / 'screenshots' / 'screenshot_post_T02_1.png')
        # Save logs
        with open(ROOT / 'results' / 'results_post.json', 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2)
        bros.close()

if __name__ == '__main__':
    pytest.main([__file__])
