import json
from pathlib import Path

tests = [
    {
        "test_id": "presence_view_only",
        "description": "Multiple collaborators join and only view the page, which should show avatars and accurate online count even without live indicators.",
        "initial_state": {"project": "Project X", "users": ["kaelin", "maria", "zuri"]},
        "events": [
            {"timestamp_ms": 0, "action": "connect", "user": "kaelin"},
            {"timestamp_ms": 60, "action": "connect", "user": "maria"},
            {"timestamp_ms": 120, "action": "connect", "user": "zuri"}
        ],
        "mock_server": {"latency_ms": 50, "jitter_ms": 8, "packet_loss": 0.0},
        "expected_ui": {
            "avatars": ["kaelin", "maria", "zuri"],
            "field_status": {},
            "cursors": [],
            "conflict": False,
            "presence_count": 3
        },
        "pass_criteria": {"presence_accuracy": 0.99, "median_latency_ms": 250, "conflict_detection": False, "reconnection": True}
    },
    {
        "test_id": "field_editing",
        "description": "Kaelin opens the task title field and begins editing while others watch the live editing indicator and field highlight.",
        "initial_state": {"task": "Update project scope", "field": "title"},
        "events": [
            {"timestamp_ms": 0, "action": "connect", "user": "kaelin"},
            {"timestamp_ms": 30, "action": "connect", "user": "maria"},
            {"timestamp_ms": 120, "action": "edit_start", "user": "kaelin", "field": "title", "cursor": {"pos": 5, "region": [5, 12]}},
            {"timestamp_ms": 230, "action": "cursor_move", "user": "kaelin", "cursor": {"pos": 14, "region": [14, 14]}},
            {"timestamp_ms": 430, "action": "edit_commit", "user": "kaelin", "field": "title", "text": "Refine scope"}
        ],
        "mock_server": {"latency_ms": 90, "jitter_ms": 15, "packet_loss": 0.0},
        "expected_ui": {
            "avatars": ["kaelin", "maria"],
            "field_status": {"title": "🖊 Kaelin is editing task title"},
            "cursors": [{"user": "kaelin", "color": "#f44336", "pos": 14}],
            "conflict": False
        },
        "pass_criteria": {"presence_accuracy": 0.995, "median_latency_ms": 220, "cursor_jitter_ms": 35, "conflict_detection": False, "reconnection": True}
    },
    {
        "test_id": "cursor_sync",
        "description": "Two collaborators move cursors inside the shared document; colors and labels track positions.",
        "initial_state": {"document": "Planning Notes"},
        "events": [
            {"timestamp_ms": 0, "action": "connect", "user": "maria"},
            {"timestamp_ms": 10, "action": "connect", "user": "kaelin"},
            {"timestamp_ms": 80, "action": "cursor_move", "user": "maria", "cursor": {"pos": 5}},
            {"timestamp_ms": 120, "action": "cursor_move", "user": "kaelin", "cursor": {"pos": 13}},
            {"timestamp_ms": 220, "action": "cursor_move", "user": "maria", "cursor": {"pos": 18}},
            {"timestamp_ms": 320, "action": "cursor_move", "user": "kaelin", "cursor": {"pos": 24}}
        ],
        "mock_server": {"latency_ms": 60, "jitter_ms": 20, "packet_loss": 0.01},
        "expected_ui": {
            "avatars": ["kaelin", "maria"],
            "field_status": {},
            "cursors": [
                {"user": "maria", "color": "#4caf50", "pos": 18},
                {"user": "kaelin", "color": "#2196f3", "pos": 24}
            ],
            "conflict": False
        },
        "pass_criteria": {"presence_accuracy": 0.995, "median_latency_ms": 180, "cursor_jitter_ms": 40, "conflict_detection": False, "reconnection": True}
    },
    {
        "test_id": "conflict_edit",
        "description": "Kaelin and Zuri both edit the description field at overlapping regions, triggering conflict protection and merge hints.",
        "initial_state": {"field": "description"},
        "events": [
            {"timestamp_ms": 0, "action": "connect", "user": "kaelin"},
            {"timestamp_ms": 20, "action": "connect", "user": "zuri"},
            {"timestamp_ms": 100, "action": "edit_start", "user": "kaelin", "field": "description", "cursor": {"pos": 9, "region": [9, 20]}},
            {"timestamp_ms": 130, "action": "edit_start", "user": "zuri", "field": "description", "cursor": {"pos": 15, "region": [15, 28]}},
            {"timestamp_ms": 400, "action": "edit_commit", "user": "kaelin", "field": "description", "text": "Add launch checklist"},
            {"timestamp_ms": 450, "action": "edit_commit", "user": "zuri", "field": "description", "text": "Add rollout notes"}
        ],
        "mock_server": {"latency_ms": 70, "jitter_ms": 12, "packet_loss": 0.0},
        "expected_ui": {
            "avatars": ["kaelin", "zuri"],
            "field_status": {"description": "⚠️ Conflict detected between Kaelin and Zuri"},
            "cursors": [
                {"user": "kaelin", "color": "#f44336", "pos": 20},
                {"user": "zuri", "color": "#4caf50", "pos": 28}
            ],
            "conflict": True,
            "conflict_hint": "Merge Kaelin's additions with Zuri's rollout notes"
        },
        "pass_criteria": {"presence_accuracy": 0.99, "median_latency_ms": 210, "cursor_jitter_ms": 45, "conflict_detection": True, "reconnection": True}
    },
    {
        "test_id": "reconnect_recovery",
        "description": "Kaelin disconnects, then reconnects; presence, editing intent, and cursor positions must recover without stale states.",
        "initial_state": {"task": "Client onboarding"},
        "events": [
            {"timestamp_ms": 0, "action": "connect", "user": "kaelin"},
            {"timestamp_ms": 150, "action": "edit_start", "user": "kaelin", "field": "title", "cursor": {"pos": 4}},
            {"timestamp_ms": 280, "action": "disconnect", "user": "kaelin"},
            {"timestamp_ms": 620, "action": "reconnect", "user": "kaelin"},
            {"timestamp_ms": 630, "action": "cursor_move", "user": "kaelin", "cursor": {"pos": 7}},
            {"timestamp_ms": 750, "action": "edit_commit", "user": "kaelin", "field": "title", "text": "Client kickoff"}
        ],
        "mock_server": {"latency_ms": 120, "jitter_ms": 30, "packet_loss": 0.02, "recovery_window_ms": 500},
        "expected_ui": {
            "avatars": ["kaelin"],
            "field_status": {"title": "🖊 Kaelin is editing task title"},
            "cursors": [{"user": "kaelin", "color": "#f44336", "pos": 7}],
            "conflict": False
        },
        "pass_criteria": {"presence_accuracy": 0.99, "median_latency_ms": 240, "cursor_jitter_ms": 50, "conflict_detection": False, "reconnection": True}
    }
]

payload = {"tests": tests}
root_path = Path("C:/c/chatWorkspace/test_data.json")
root_path.write_text(json.dumps(payload, indent=2))
for project in ["Project_A_NoIndicator", "Project_B_RealTimeIndicator"]:
    Path(f"C:/c/chatWorkspace/{project}/data").mkdir(parents=True, exist_ok=True)
    project_path = Path(f"C:/c/chatWorkspace/{project}/data/test_data.json")
    project_path.write_text(json.dumps(payload, indent=2))
