#!/usr/bin/env bash
# report/report.md -> report/report.pdf without LaTeX: pandoc makes one self-contained
# HTML page, headless Chrome prints it. Needs pandoc, Google Chrome and python3 with pypdf.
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
# keep only the title in the PDF metadata (the browser writes its user-agent as Creator)
python3 -c 'import pypdf,sys; r=pypdf.PdfReader(sys.argv[1]); w=pypdf.PdfWriter(clone_from=r); w.metadata=None; w.add_metadata({"/Title": r.metadata.get("/Title", "")}); w.write(sys.argv[1])' report/report.pdf
ls -l report/report.pdf
