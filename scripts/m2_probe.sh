#!/usr/bin/env bash
# M2 probes under formal power conditions:
#  1. read-only client sweep to pick the main concurrency points
#  2. retest of the TPC-B regressions seen in M1 (prepared, shared_buffers=1GB), 5x interleaved
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/guard.sh"
TAG="${1:-m2-probe}"
run() { guard; caffeinate -i python3 "$ROOT/scripts/bench.py" --tag "$TAG" "$@" | cut -c1-140; guard; }

for c in 1 2 4 5 6 8 11 16 24; do run --variant o2 --workload select -c $c -T 12 --warmup 4; done
for r in 1 2 3 4 5; do
  run --variant o2 --workload tpcb -c 8 -T 20 --warmup 5 --rep $r
  run --variant o2 --workload tpcb -c 8 -T 20 --warmup 5 --rep $r -M prepared
  run --variant o2 --workload tpcb -c 8 -T 20 --warmup 5 --rep $r --conf sb1g
done
