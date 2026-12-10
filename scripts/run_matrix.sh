#!/usr/bin/env bash
# Formal measurement matrix. Every block runs its configurations in interleaved
# rounds (round 1: A B C ..., round 2: A B C ...), 5 rounds each (results/CRITERIA.md).
# Aborts the whole matrix if the power state changes or the Mac sleeps (scripts/guard.sh).
#
# Usage: scripts/run_matrix.sh <tag>      e.g. formal-B (low-power off), formal-A (on)
#        REPS=5 by default. To resume after a voided round under the same power state:
#        FROM_BLOCK=<n> FROM_REP=<r> scripts/run_matrix.sh <tag>  (starts block n at round r)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/guard.sh"
TAG="${1:?tag}"; REPS="${REPS:-5}"; FROM_BLOCK="${FROM_BLOCK:-1}"; FROM_REP="${FROM_REP:-1}"; NB=0
BG_START=0.5   # cores; wait for a quiet machine before the first run (max 10 min)
BG_VOID=1.0    # cores; a round with any run above this is voided and rerun once (results/CRITERIA.md)
python3 "$ROOT/scripts/bgload.py" wait "$BG_START" 600
B() { guard; python3 "$ROOT/scripts/bench.py" --tag "$TAG" "$@" | cut -c1-150; guard; }

# spec = variant:conf:protocol
block() {  # block <workload> <clients> <seconds> <spec...>
  local wl=$1 c=$2 t=$3; shift 3
  NB=$((NB+1)); [ "$NB" -lt "$FROM_BLOCK" ] && return 0
  local r0=1; [ "$NB" -eq "$FROM_BLOCK" ] && r0=$FROM_REP
  for r in $(seq "$r0" "$REPS"); do
    for attempt in 1 2; do
      local since; since=$(date +%Y-%m-%dT%H:%M:%S)
      for spec in "$@"; do
        IFS=: read -r v conf proto <<< "$spec"
        B --variant "$v" --conf "$conf" -M "$proto" --workload "$wl" -c "$c" -T "$t" --warmup 5 --rep "$r"
      done
      # second attempt is kept even if loaded (it stays flagged by its bg_cores)
      [ "$attempt" = 2 ] && break
      python3 "$ROOT/scripts/bgload.py" void "$TAG" "$since" "$BG_VOID" && break
      echo "round $r of block $NB rerun because of background load"
    done
  done
}

APP="default:simple sb1g:simple default:prepared sb1g:prepared"
cross() { for v in "$@"; do for a in $APP; do echo "$v:$a"; done; done; }

# 1. main point: read-only, 16 clients (CPU-saturated). Full 4x4 ablation:
#    compiler {O2, ThinLTO, PGO, ThinLTO+PGO} x application/config {as shipped,
#    shared_buffers=1GB, prepared statements, both}. PGO profile "all" covers every
#    application/config combination (see scripts/train_pgo.sh).
block select 16 15 $(cross o2 lto pgo-all ltopgo-all)

# 2. second point: read-only, 4 clients (fits the 5 P-cores, not saturated)
block select 4 15 o2:default:simple ltopgo-all:default:simple o2:sb1g:prepared ltopgo-all:sb1g:prepared

# 3. regression check: TPC-B-like read/write, 8 clients, 30 s windows (several checkpoints each)
block tpcb 8 30 o2:default:simple lto:default:simple pgo-all:default:simple ltopgo-all:default:simple \
                o2:sb1g:prepared ltopgo-all:sb1g:prepared

# 4. PGO training-workload sensitivity: profiles trained on one workload only
block select 16 15 pgo-sel:default:simple pgo-tpcb:default:simple pgo-stack:sb1g:prepared pgo-sel:sb1g:prepared
block tpcb 8 30 pgo-sel:default:simple pgo-tpcb:default:simple
