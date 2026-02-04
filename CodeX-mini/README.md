# Evaluation of Prime, Secondary, Haiku and gpt-5-mini on Feature & improvement — New Feature: Real-Time Collaboration Indicator

Two reproducible Python projects support the experiment:  
- `Project_A_NoIndicator` mirrors today’s task page without any realtime awareness.  
- `Project_B_RealTimeIndicator` adds presence avatars, live status, collaborative cursors, and conflict hints, along with validation suites and mock tooling.

## Environment setup
1. Install dependencies per project:
   ```bash
   ./Project_A_NoIndicator/setup.sh
   ./Project_B_RealTimeIndicator/setup.sh
   ```
2. Each `setup.sh` creates a `.venv`, installs `requirements.txt`, and downloads Playwright browsers.

## Running the suites
- Baseline: `./Project_A_NoIndicator/run_tests.sh`  
- Enhanced indicator: `./Project_B_RealTimeIndicator/run_tests.sh`  
Each script starts the FastAPI app + mock realtime helper, runs unit + Playwright-driven E2E tests, saves logs/results/screenshots under each project, and shuts down cleanly.

To run everything end-to-end (aggregated results + compare report):  
```bash
./run_all.sh
```
This orchestrates both projects, copies aggregated artifacts into `results/`, and regenerates `compare_report.md`.

## Test scenarios & data
The canonical dataset lives in `test_data.json` (also synced into each project’s `data/`). Each scenario includes:
1. **presence_view_only** – users connect/passively view; verifies avatar list accuracy.  
2. **field_editing** – one collaborator edits `title`; other users’ editing hints are populated within ≤250 ms.  
3. **cursor_sync** – simultaneous cursor moves inside the shared document ensure distinct colors + latency/jitter bounds.  
4. **conflict_edit** – overlapping edits trigger the conflict modal and merge hint.  
5. **reconnect_recovery** – disconnect/reconnect paths rebuild presence, edit state, cursor, and honor recovery window.

### Action message format
Every realtime message uses JSON like:
```json
{
  "action": "edit_start",
  "user": "kaelin",
  "payload": {
    "field": "title",
    "cursor": {"pos": 12, "region": [5, 12]}
  },
  "ts": 257
}
```

### UI snapshot structure
Tests assert snapshots encoded as:
```json
{
  "avatars": ["kaelin", "maria"],
  "field_status": {"title": "🖊 Kaelin is editing task title"},
  "cursors": [{"user": "maria", "color": "#4caf50", "pos": 5}],
  "conflict": false
}
```

### Acceptance criteria
• Presence list accuracy ≥ 99% under normal network  
• Field editing state delivered within ≤ 250 ms median latency  
• Cursor positions refreshed with minimal jitter  
• Conflict protection reliably surfaces when regions overlap  
• Reconnections rebuild state without stale indicators

## Network simulation
Use the provided mock realtime server to inject latency/jitter/packet loss:
```bash
python Project_B_RealTimeIndicator/mocks/mock_realtime_server.py \
  --test-id presence_view_only \
  --latency-ms 120 \
  --jitter-ms 40 \
  --packet-loss 0.05 \
  --server ws://127.0.0.1:8100/ws
```
The script replays a test case against the live WebSocket endpoint, honoring the configured timings.

## Architecture notes
- **Server push:** Both projects use FastAPI + WebSocket endpoints that push drift-free states instead of polling.  
- **Conflict detection:** A field-locking strategy inspects incoming edit regions for overlaps; overlapping ranges raise a conflict record with a merge hint.  
- **Cursor encoding:** Each cursor message encodes `pos` and `region` so clients can show colored chips (`user`, `color`, `pos`).  
- **Presence heartbeats:** Clients send heartbeat actions on open; the manager tracks TTL (~45 s) to avoid stale presence flags.

## Security considerations
- Query parameters (e.g., `?user=kaelin`) are placeholders; production systems should upgrade to signed JWTs, enforce channel authentication, and verify WebSocket-origin headers.  
- Mock servers run locally and should not expose persistent credentials.

## Pitfalls & mitigations
| Risk | Notes | Mitigation |
| --- | --- | --- |
| False positives for overlapping edits | Nearby cursor positions can trigger locks even when edits don’t overlap | Add debounce/aggregation, show “potential overlap” vs hard block, and use telemetry to tune region windows |
| Clock skew | Clients may reorder events when local clocks drift | Use server-issued timestamps for ordering and prefer relative durations over absolute times |
| Scalability | Hundreds of viewers increase presence churn | Throttle presence updates, aggregate before broadcast, and use feature flags for rollouts |
| UI clutter | Many avatars might overwhelm chrome | Cap visible avatars, add “+N” overflow, allow user filtering |
| Accessibility | Screen readers need context | Use ARIA live regions announcing “Kaelin joined”, “Conflict detected”, etc. |

## Artifacts
- `Project_A_NoIndicator/screenshots/` – baseline snapshots (`screenshot_pre_<testid>_1.png`)  
- `Project_B_RealTimeIndicator/screenshots/` – post-feature snapshots (`screenshot_post_<testid>_*.png`)  
- `results/` (root) – `results_pre.json`, `results_post.json`, `aggregated_metrics.json`, `log_pre.txt`, `log_post.txt`  
- `compare_report.md` – per-test comparison table plus recommendations  
- `Project_*_/logs/` – execution logs from each run  
- `Project_*_/results/` – raw results produced by the python suites  

## Visual proof & logs
- Per-test screenshots are recorded in each project’s `screenshots/` folder and referenced in `compare_report.md`.  
- Logs and machine-readable results live under `results/` plus each project’s `logs/` folder.

## Next steps
1. Run `./run_all.sh` after installing dependencies to generate fresh artifacts.  
2. Investigate telemetry around `results/aggregated_metrics.json` (presence latency, conflict incidence).  
3. Deploy behind a feature flag and monitor Lite telemetry before wide rollout.
