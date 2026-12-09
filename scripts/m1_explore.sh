#!/usr/bin/env bash
# M1 exploration: where does time go in the baseline (o2 build, default config)?
# Usage: scripts/m1_explore.sh <tag>   (stops early if battery < 25% and on battery)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TAG="${1:-m1-explore}"
B="python3 $ROOT/scripts/bench.py --tag $TAG"

battery_ok() {
  local s; s=$(pmset -g batt)
  if echo "$s" | grep -q "Battery Power"; then
    local pct; pct=$(echo "$s" | grep -oE '[0-9]+%' | tr -d %)
    [ "$pct" -ge 25 ] || { echo "battery ${pct}% < 25%, stopping"; exit 3; }
  fi
}
run() { battery_ok; caffeinate -i $B "$@"; }

# 1. client-count sweep (5 P-cores + 6 E-cores; pgbench shares the machine)
for wl in tpcb select; do
  for c in 1 2 4 5 8 11 16; do run --variant o2 --workload $wl -c $c -T 12 --warmup 4; done
done
# 2. run-to-run noise of one configuration
for r in 1 2 3 4 5; do
  run --variant o2 --workload tpcb -c 8 -T 20 --warmup 5 --rep $r
  run --variant o2 --workload select -c 8 -T 20 --warmup 5 --rep $r
done
# 3. where backends wait / spend CPU
for wl in tpcb select; do
  run --variant o2 --workload $wl -c 8 -T 20 --warmup 5 --waits --sample-backend 8 --rep 100
done
# 4. one-variable probes
for wl in tpcb select; do
  run --variant o2 --conf sb1g --workload $wl -c 8 -T 20 --warmup 5 --waits
  run --variant o2 --workload $wl -c 8 -T 20 --warmup 5 -M prepared --waits
done
run --variant o2 --conf writethrough --workload tpcb -c 8 -T 20 --warmup 5 --waits
