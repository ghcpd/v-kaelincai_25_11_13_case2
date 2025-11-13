Test Scenarios, Expected Inputs/Outputs, and Acceptance Criteria

Scenarios (T01..T05): described in shared_artifacts/test_data.json

Event payload format (JSON):
- Connect: {"action":"connect", "user":"kaelin"}
- Edit start: {"action":"edit_start", "user":"kaelin", "field":"title", "cursor": {"pos":12}}
- Cursor move: {"action":"cursor_move", "user":"kaelin", "pos": 13}
- Edit commit: {"action":"edit_commit", "user":"kaelin", "field":"title", "new_value":"New text", "range": {"start": 0, "end": 12}}
- Disconnect: {"action":"disconnect", "user":"kaelin"}

Expected UI snapshot format (JSON):
{"avatars": ["kaelin","maria"], "field_status": {"title":"editing by kaelin"}, "cursors":[{"user":"maria","color":"#4caf50","pos":5}], "conflict": false}

Acceptance criteria:
- Presence list accuracy must be ≥99% under normal network conditions (packet_loss < 1%)
- Editing state updates must be visible on other clients within ≤250ms median delivery time under normal networking
- Cursor positions updated within acceptable jitter (median latency ≤250ms)
- Conflict protection triggers reliably when ranges overlap and offers a usable merge hint to users
- Reconnection and recovery after transient disconnects restores presence and removes stale editing flags

Test measurement and pass/fail rules:
- Tests log WebSocket events and compute latencies by matching timestamps from send/receive times (client-side). Implementation must record messages and timestamps.
- Presence accuracy is computed as (correctly detected presences)/(expected presences) for the test scenario.
- For conflict detection success, assert that the conflict modal or indicator is present when conflicting commits are received.
