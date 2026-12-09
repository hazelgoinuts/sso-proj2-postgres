#!/usr/bin/env bash
# Retest of the M1 TPC-B "regressions" (prepared protocol, shared_buffers=1GB) under
# formal conditions: 5 interleaved rounds, 30 s windows, one caffeinate for the whole run.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/guard.sh"
TAG="${1:-m2-retest}"
run() { guard; python3 "$ROOT/scripts/bench.py" --tag "$TAG" --workload tpcb -c 8 -T 30 --warmup 5 "$@" | cut -c1-140; guard; }
for r in 1 2 3 4 5; do
  run --variant o2 --rep $r
  run --variant o2 --rep $r -M prepared
  run --variant o2 --rep $r --conf sb1g
done
