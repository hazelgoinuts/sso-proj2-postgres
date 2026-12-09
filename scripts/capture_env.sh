#!/usr/bin/env bash
# Record the machine, OS, toolchain and power state into env/machine.txt.
set -uo pipefail
export LC_ALL=C LANG=C
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/env/machine.txt}"
{
  echo "# captured $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "## hardware"; sysctl -n machdep.cpu.brand_string
  sysctl hw.ncpu hw.perflevel0.physicalcpu hw.perflevel1.physicalcpu hw.memsize \
    hw.perflevel0.l2cachesize hw.perflevel1.l2cachesize hw.cachelinesize hw.pagesize
  echo "## os"; sw_vers; uname -a
  echo "## toolchain"; /usr/bin/clang --version | head -2; xcodebuild -version 2>/dev/null
  xcrun llvm-profdata --version 2>/dev/null | head -2; python3 --version; git --version
  echo "## power"; pmset -g batt; pmset -g | egrep -i 'lowpowermode|sleep'
  echo "## disk"; df -h /System/Volumes/Data | tail -1
  echo "## background PostgreSQL (user's own instance, not touched)"; pgrep -lf 'Library/PostgreSQL' | head -3
  echo "## load"; uptime
} > "$OUT" 2>&1
echo "wrote $OUT"
