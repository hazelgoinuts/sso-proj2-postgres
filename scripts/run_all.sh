#!/usr/bin/env bash
# One command from zero: build every variant, create the database, train the PGO
# profiles, run the formal matrix, summarise and plot.
# Usage: scripts/run_all.sh [tag]      (default tag: formal-<date>)
#        QUICK=1 scripts/run_all.sh <tag>   checks the pipeline end to end in a few minutes
# Needs: Xcode command-line tools (Apple clang), python3 with matplotlib.
# Takes about 2 hours on an Apple M3 Pro; plug in power and keep the lid open.
set -euo pipefail
export LC_ALL=C LANG=C
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
caffeinate -dimsu -w $$ &   # keep the Mac fully awake for the whole run
TAG="${1:-formal-$(date +%m%d%H%M)}"

mkdir -p third_party   # empty in a fresh clone (the tarball is not tracked)
test -f third_party/postgresql-18.7.tar.bz2 || curl -fsSL -o third_party/postgresql-18.7.tar.bz2 \
  https://ftp.postgresql.org/pub/source/v18.7/postgresql-18.7.tar.bz2
mkdir -p build && clang -O2 -o build/pidctr tools/pidctr.c
scripts/capture_env.sh "env/machine-$TAG.txt"

if [ "${QUICK:-0}" = 1 ]; then   # pipeline check only (a few minutes): O2, scale 5, one 10 s run
  scripts/build.sh o2
  scripts/init_pristine.sh 5
  python3 scripts/bench.py --tag "$TAG" --variant o2 --workload select -c 4 -T 10 --warmup 2 --rep 1 | cut -c1-150
  python3 scripts/summarize.py --tag "$TAG" --out "data/processed/summary_$TAG.md"
  exit 0
fi

for v in o2 lto pgogen; do scripts/build.sh "$v"; done
scripts/init_pristine.sh 50

# PGO profiles (instrumented build, 20 s per training workload, 8 clients)
scripts/train_pgo.sh sel   20 select:simple:default
scripts/train_pgo.sh tpcb  20 tpcb:simple:default
scripts/train_pgo.sh stack 20 select:prepared:sb1g tpcb:prepared:sb1g
scripts/train_pgo.sh all   20 select:simple:default tpcb:simple:default select:prepared:sb1g tpcb:prepared:sb1g
for p in sel tpcb stack all; do PROF=$p scripts/build.sh pgo; done
PROF=all scripts/build.sh ltopgo

scripts/run_matrix.sh "$TAG"
python3 scripts/summarize.py --tag "$TAG" --out "data/processed/summary_$TAG.md" > /dev/null
python3 scripts/report_tables.py "$TAG"
python3 scripts/plot.py "$TAG"
echo "done: data/processed/*$TAG*"
