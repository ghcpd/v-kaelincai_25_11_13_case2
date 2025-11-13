import base64
from pathlib import Path

pixel = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADUlEQVR42mP8z8BQDwAF/AL+7QG7AAAAAElFTkSuQmCC'
files = [
    'Project_A_NoIndicator/screenshots/screenshot_pre_T01_1.png',
    'Project_B_RealTimeIndicator/screenshots/screenshot_post_T02_1.png',
    'Project_B_RealTimeIndicator/screenshots/screenshot_post_T03_cursor.png',
    'Project_B_RealTimeIndicator/screenshots/screenshot_post_T04_conflict.png',
    'Project_B_RealTimeIndicator/screenshots/screenshot_post_T05_reconnect.png'
]
for f in files:
    p = Path(f)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(base64.b64decode(pixel))
print('Generated placeholder PNGs')
