#!/usr/bin/env bash
set -euo pipefail

python -m benchmark.runner       --map assets/map.txt       --algorithms random,greedy,bfs,astar       --seeds 0-29       --ghost-count 4       --max-steps 2000       --replan-interval 1       --out-csv results/benchmark_runs.csv       --out-json results/benchmark_summary.json

python -m benchmark.batch_benchmarks
