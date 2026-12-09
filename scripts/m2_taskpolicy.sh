#!/usr/bin/env bash
# Scheduling-layer probe: demote only the load generator (pgbench) so the server's
# backends get the P-cores. Without root a process can only be demoted, not promoted.
#   none            : both at default QoS
#   utility         : pgbench clamped to utility QoS (taskpolicy -c utility)
#   background      : pgbench at background policy (taskpolicy -b, E-cores, throttled)
# 3 interleaved rounds at the main point (read-only, 16 clients).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/guard.sh"
TAG="${1:-m2-taskpolicy}"
run() { guard; python3 "$ROOT/scripts/bench.py" --tag "$TAG" --variant o2 --workload select -c 16 -T 12 --warmup 4 "$@" | cut -c1-140; guard; }
for r in 1 2 3; do
  run --rep $r
  run --rep $r --client-taskpolicy "-c utility"
  run --rep $r --client-taskpolicy "-b"
done
