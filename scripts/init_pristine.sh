#!/usr/bin/env bash
# Create the pristine pgbench database once; every run clones it (APFS copy-on-write).
# Usage: scripts/init_pristine.sh [scale]
set -euo pipefail
export LC_ALL=C LANG=C
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCALE="${1:-50}"
BIN="$ROOT/build/inst/o2/bin"
D="$ROOT/build/pgdata.noindex/pristine"
rm -rf "$D"; mkdir -p "$ROOT/build/pgdata.noindex"
"$BIN/initdb" -D "$D" -U "$USER" --locale=C -E UTF8 > /dev/null
echo "include '$ROOT/conf/base.conf'" >> "$D/postgresql.conf"
"$BIN/pg_ctl" -D "$D" -l "$ROOT/build/pgdata.noindex/pristine-init.log" -w start > /dev/null
"$BIN/pgbench" -h /tmp -p 55432 -i -s "$SCALE" -q postgres
"$BIN/psql" -h /tmp -p 55432 -Atc "select pg_size_pretty(pg_database_size('postgres'))" postgres
"$BIN/psql" -h /tmp -p 55432 -Atc "checkpoint" postgres
"$BIN/pg_ctl" -D "$D" -m fast -w stop > /dev/null
# the include line is re-added per run by bench.py; remove it here
sed -i '' "/include '.*base.conf'/d" "$D/postgresql.conf"
du -sh "$D"
