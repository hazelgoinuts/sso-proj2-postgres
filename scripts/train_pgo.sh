#!/usr/bin/env bash
# Collect a PGO profile with the instrumented build (pgogen) and merge it.
# Training mix: TPC-B-like read/write and select-only, so the profile is not
# tuned to a single workload. Output: build/profiles/pg.profdata
# Usage: scripts/train_pgo.sh [seconds_per_workload]
set -euo pipefail
export LC_ALL=C LANG=C
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SEC="${1:-30}"
P="$ROOT/build/profiles"
rm -rf "$P"; mkdir -p "$P/raw"
for wl in tpcb select; do
  python3 "$ROOT/scripts/bench.py" --variant pgogen --conf default --workload "$wl" \
    -c 8 -T "$SEC" --warmup 5 --tag pgo-training --out "$P/runs" --profile-dir "$P/raw"
done
ls "$P/raw" | wc -l | xargs echo "profraw files:"
xcrun llvm-profdata merge -o "$P/pg.profdata" "$P"/raw/*.profraw
xcrun llvm-profdata show "$P/pg.profdata" | tail -3
rm -rf "$P/raw"
