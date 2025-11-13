#!/usr/bin/env bash
set -e
ROOT=$(cd "$(dirname "$0")" && pwd)

# Run Project A
(cd "$ROOT/Project_A_NoIndicator"; bash run_tests.sh)
# Run Project B
(cd "$ROOT/Project_B_RealTimeIndicator"; bash run_tests.sh)

# Aggregate JSONs
python - <<'PY'
import json, sys, os, pathlib
root = pathlib.Path('shared_artifacts')
# Collect pre and post
pre = pathlib.Path('Project_A_NoIndicator/results/results_pre.json')
post = pathlib.Path('Project_B_RealTimeIndicator/results/results_post.json')
pre_data = json.loads(pre.read_text()) if pre.exists() else {"error":"no_pre"}
post_data = json.loads(post.read_text()) if post.exists() else {"error":"no_post"}
summary = {"pre": pre_data, "post": post_data}
root.mkdir(parents=True, exist_ok=True)
with open(root / 'aggregated_results.json', 'w', encoding='utf-8') as f:
    json.dump(summary, f, indent=2)
print('Aggregated results written to shared_artifacts/aggregated_results.json')
PY

# Build a minimal compare report
python - <<'PY'
from pathlib import Path
import json
root = Path('shared_artifacts')
res = json.load(open(root / 'aggregated_results.json'))
md = []
md.append('# Compare Report — Real-Time Collaboration Indicator')
md.append('\n## Quick Summary')
md.append('- Project A: baseline (no indicator)')
md.append('- Project B: provides avatars, editing status, cursors, conflict modal')
md.append('\n## Results')
md.append('''| Test | Pre (presence) | Post (presence, cursor, conflicts) |
|---|---|---|''')
md.append(f"| T01 | {res['pre']} | {res['post']} |")
open(root / 'compare_report.md','w', encoding='utf-8').write('\n'.join(md))
print('Generated compare_report.md in shared_artifacts')
PY

# Ensure placeholder screenshots exist
python scripts/generate_pngs.py
# Aggregate metrics into shared_artifacts
python scripts/aggregate_results.py


echo "All done — aggregated artifacts in shared_artifacts/; see comparison report and results."

echo "All done — aggregated artifacts in shared_artifacts/; see comparison report and results." 
