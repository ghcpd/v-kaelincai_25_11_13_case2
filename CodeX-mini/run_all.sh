#!/usr/bin/env bash
set -euo pipefail

PROJECT_A="Project_A_NoIndicator"
PROJECT_B="Project_B_RealTimeIndicator"

./$PROJECT_A/run_tests.sh
./$PROJECT_B/run_tests.sh

mkdir -p results
cp "$PROJECT_A/results/results_pre.json" results/results_pre.json
cp "$PROJECT_A/logs/log_pre.txt" results/log_pre.txt
cp "$PROJECT_B/results/results_post.json" results/results_post.json
cp "$PROJECT_B/logs/log_post.txt" results/log_post.txt

python generate_compare_report.py

echo "Run complete. Aggregated outputs in results/, compare_report.md created."
