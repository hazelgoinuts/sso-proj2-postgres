#!/usr/bin/env bash
# Collect a PGO profile with the instrumented build (pgogen) and merge it.
# Usage: scripts/train_pgo.sh <profile-name> <seconds> <spec> [<spec> ...]
#   spec = workload:protocol:conf, e.g. select:simple:default  tpcb:prepared:sb1g
# Output: build/profiles/<profile-name>.profdata
# Profiles used in this project (see scripts/run_all.sh):
#   sel    select:simple:default                      (read-only, as shipped)
#   tpcb   tpcb:simple:default                        (read/write)
#   mix    select:simple:default tpcb:simple:default
#   stack  select:prepared:sb1g tpcb:prepared:sb1g    (the tuned application/config)
set -euo pipefail
export LC_ALL=C LANG=C
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NAME="${1:?profile name}"; SEC="${2:?seconds}"; shift 2
P="$ROOT/build/profiles"
RAW="$P/raw-$NAME"
rm -rf "$RAW" "$P/$NAME.profdata"; mkdir -p "$RAW"
for spec in "$@"; do
  IFS=: read -r wl proto conf <<< "$spec"
  python3 "$ROOT/scripts/bench.py" --variant pgogen --conf "$conf" --workload "$wl" -M "$proto" \
    -c 8 -T "$SEC" --warmup 5 --tag "pgo-training-$NAME" --out "$P/runs" --profile-dir "$RAW"
done
xcrun llvm-profdata merge -o "$P/$NAME.profdata" "$RAW"/*.profraw
xcrun llvm-profdata show "$P/$NAME.profdata" | tail -3
rm -rf "$RAW"
