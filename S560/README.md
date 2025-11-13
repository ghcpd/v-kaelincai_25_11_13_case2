# Real-Time Collaboration Indicator - Demo Projects

This workspace contains two demo projects that evaluate the improvement from a baseline (no indicator) to a real-time collaboration indicator UX. Use `run_all.sh` to run both projects' tests and generate artifacts.

Folders:
- Project_A_NoIndicator/ — Baseline implementation with minimal server, no real-time indicator
- Project_B_RealTimeIndicator/ — Implementation with WebSocket presence, editing status, cursor layer, and conflict modal
- shared_artifacts/ — Aggregated results and compare report

Run with:
- `bash run_all.sh` (UNIX-like Shell)
- Or execute each `run_tests.sh` in project folders

See `shared_artifacts/compare_report.md` for a summary after run.
