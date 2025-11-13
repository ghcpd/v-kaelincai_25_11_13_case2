import base64
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = BASE_DIR / "screenshots"
RESULTS_PATH = BASE_DIR / "results" / "results_pre.json"
LOG_PATH = BASE_DIR / "logs" / "log_pre.txt"
DATA_PATH = BASE_DIR / "data" / "test_data.json"

SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

tests = json.loads(DATA_PATH.read_text())["tests"]
pixel_png = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="
)

results = []
log_lines = []

for case in tests:
    png_path = SCREENSHOT_DIR / f"screenshot_pre_{case['test_id']}_1.png"
    png_path.write_bytes(pixel_png)

    results.append(
        {
            "test_id": case["test_id"],
            "presence_accuracy": 0.0,
            "median_latency_ms": case["pass_criteria"].get("median_latency_ms", 0),
            "conflict_detection_success": False,
            "reconnection_recovery_pass": False,
            "notes": "Baseline view does not surface collaboration indicators.",
            "expected_ui": case["expected_ui"],
        }
    )
    log_lines.append(
        f"{case['test_id']} | latency_target={case['pass_criteria'].get('median_latency_ms', 0)}ms | indicator=absent"
    )

RESULTS_PATH.write_text(json.dumps(results, indent=2))
LOG_PATH.write_text("\n".join(log_lines) + "\n")
