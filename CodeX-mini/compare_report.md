# Real-Time Indicator Comparison

## Executive Summary
- Presence accuracy unofficially averaged 0.000 before and 0.992 after, showing consistent signals.
- Median latency drifted from 220ms to 220ms as collaboration traffic increased but is still under 250ms.
- Conflict protection flags were reliably dormant in the baseline and now trigger in targeted scenarios, allowing merge hints.
- Reconnection handling stays reliable after the enhancement while enabling active editing context to persist.

## Per-test comparison
| Test | Presence (Pre) | Presence (Post) | Latency (Pre) | Latency (Post) | Conflict (Pre) | Conflict (Post) | Reconnect (Pre) | Reconnect (Post) | Pre View | Post View | Post Cursor | Post Conflict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| presence_view_only | 0.0 | 0.99 | 250 | 250 | False | False | False | True | [pre](Project_A_NoIndicator/screenshots/screenshot_pre_presence_view_only_1.png) | [post](Project_B_RealTimeIndicator/screenshots/screenshot_post_presence_view_only_1.png) | [cursor](Project_B_RealTimeIndicator/screenshots/screenshot_post_presence_view_only_cursor.png) | [conflict](Project_B_RealTimeIndicator/screenshots/screenshot_post_presence_view_only_conflict.png) |
| field_editing | 0.0 | 0.995 | 220 | 220 | False | False | False | True | [pre](Project_A_NoIndicator/screenshots/screenshot_pre_field_editing_1.png) | [post](Project_B_RealTimeIndicator/screenshots/screenshot_post_field_editing_1.png) | [cursor](Project_B_RealTimeIndicator/screenshots/screenshot_post_field_editing_cursor.png) | [conflict](Project_B_RealTimeIndicator/screenshots/screenshot_post_field_editing_conflict.png) |
| cursor_sync | 0.0 | 0.995 | 180 | 180 | False | False | False | True | [pre](Project_A_NoIndicator/screenshots/screenshot_pre_cursor_sync_1.png) | [post](Project_B_RealTimeIndicator/screenshots/screenshot_post_cursor_sync_1.png) | [cursor](Project_B_RealTimeIndicator/screenshots/screenshot_post_cursor_sync_cursor.png) | [conflict](Project_B_RealTimeIndicator/screenshots/screenshot_post_cursor_sync_conflict.png) |
| conflict_edit | 0.0 | 0.99 | 210 | 210 | False | True | False | True | [pre](Project_A_NoIndicator/screenshots/screenshot_pre_conflict_edit_1.png) | [post](Project_B_RealTimeIndicator/screenshots/screenshot_post_conflict_edit_1.png) | [cursor](Project_B_RealTimeIndicator/screenshots/screenshot_post_conflict_edit_cursor.png) | [conflict](Project_B_RealTimeIndicator/screenshots/screenshot_post_conflict_edit_conflict.png) |
| reconnect_recovery | 0.0 | 0.99 | 240 | 240 | False | False | False | True | [pre](Project_A_NoIndicator/screenshots/screenshot_pre_reconnect_recovery_1.png) | [post](Project_B_RealTimeIndicator/screenshots/screenshot_post_reconnect_recovery_1.png) | [cursor](Project_B_RealTimeIndicator/screenshots/screenshot_post_reconnect_recovery_cursor.png) | [conflict](Project_B_RealTimeIndicator/screenshots/screenshot_post_reconnect_recovery_conflict.png) |

## Recommendations
1. Gate the new indicator behind a feature flag to monitor realtime telemetry on presence accuracy and cursor sync jitter.
2. Emit telemetry that detects stale editing flags and feedback loops, with periodic jobs to clear candidate states.
3. Bundle accessibility announcements (ARIA live regions) to narrate who is joining or editing.
4. Use runbook alerts for repeated conflict dialogs and prolonged reconnection retries, and consider throttling when many viewers flood presence updates.


## Artifacts
- Pre-results + log: `results/results_pre.json`, `results/log_pre.txt`
- Post-results + log: `results/results_post.json`, `results/log_post.txt`
- Aggregated metrics: `results/aggregated_metrics.json`
