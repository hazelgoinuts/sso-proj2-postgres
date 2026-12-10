#!/usr/bin/env bash
# Quiet-machine probe after formal-C (not part of the formal matrix): baseline and the
# fully stacked configuration, interleaved 5x, tagged probe-quiet.
# Usage: scripts/quiet_probe.sh <stacked-variant>   (e.g. ltopgo-all)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/guard.sh"
V="${1:?stacked variant}"
B() { guard; python3 "$ROOT/scripts/bench.py" --tag probe-quiet --workload select -c 16 -T 15 --warmup 5 "$@" | cut -c1-160; guard; }
python3 "$ROOT/scripts/bgload.py" measure 10
for r in 1 2 3 4 5; do
  B --variant o2 --conf default -M simple --rep $r
  B --variant "$V" --conf sb1g -M prepared --rep $r
done
