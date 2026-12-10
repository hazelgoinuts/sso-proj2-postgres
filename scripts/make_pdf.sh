#!/usr/bin/env bash
# report/report.md -> report/report.pdf without LaTeX: pandoc makes one self-contained
# HTML page, headless Chrome prints it. Needs pandoc and Google Chrome.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
mkdir -p build
pandoc report/report.md -f gfm -t html5 -s --embed-resources --resource-path=report \
  --css report/report.css --metadata pagetitle="PostgreSQL 在 Apple M3 Pro 上的多层性能优化" -o build/report.html
PROFILE="$(mktemp -d)"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \
  --no-pdf-header-footer --user-data-dir="$PROFILE" --print-to-pdf=report/report.pdf \
  "file://$ROOT/build/report.html" > /dev/null 2>&1
rm -rf "$PROFILE"
ls -l report/report.pdf
