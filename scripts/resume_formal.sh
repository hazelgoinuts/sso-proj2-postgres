#!/usr/bin/env bash
# Resume formal-B after the 05:38 unplug: redo block 1 round 5, then blocks 2-4, then tables and plots.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
FROM_BLOCK=1 FROM_REP=5 scripts/run_matrix.sh formal-B
python3 scripts/summarize.py --tag formal-B --out data/processed/summary_formal-B.md > /dev/null
python3 scripts/report_tables.py formal-B
python3 scripts/plot.py formal-B
