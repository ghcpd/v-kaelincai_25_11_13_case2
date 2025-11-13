import json
from pathlib import Path
root = Path('shared_artifacts')
res_pre = Path('Project_A_NoIndicator/results/results_pre.json')
res_post = Path('Project_B_RealTimeIndicator/results/results_post.json')
summary = {'pre':{}, 'post':{}}
if res_pre.exists():
    summary['pre'] = json.loads(res_pre.read_text())
if res_post.exists():
    summary['post'] = json.loads(res_post.read_text())
root.mkdir(parents=True, exist_ok=True)
root.joinpath('aggregated_metrics.json').write_text(json.dumps(summary, indent=2))
print('aggregated_metrics.json created')
