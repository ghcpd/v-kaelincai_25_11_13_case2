import json
from pathlib import Path
def eval_results(pre, post):
    # Basic evaluation - compute presence_accuracy placeholder
    pre = json.loads(Path(pre).read_text()) if Path(pre).exists() else {}
    post = json.loads(Path(post).read_text()) if Path(post).exists() else {}
    metrics = {}
    metrics['presence_accuracy_pre'] = pre.get('presence_accuracy') if isinstance(pre.get('presence_accuracy'), (int,float)) else 0.0
    metrics['presence_accuracy_post'] = post.get('presence_accuracy') if isinstance(post.get('presence_accuracy'), (int,float)) else 0.0
    metrics['median_latency_pre'] = pre.get('median_latency_ms',0)
    metrics['median_latency_post'] = post.get('median_latency_ms',0)
    Path('shared_artifacts/metrics.json').write_text(json.dumps(metrics, indent=2))
    print('Saved metrics to shared_artifacts/metrics.json')

if __name__ == '__main__':
    import sys
    pre = sys.argv[1] if len(sys.argv)>1 else 'Project_A_NoIndicator/results/results_pre.json'
    post = sys.argv[2] if len(sys.argv)>2 else 'Project_B_RealTimeIndicator/results/results_post.json'
    eval_results(pre, post)
