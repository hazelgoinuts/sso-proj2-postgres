#!/usr/bin/env python3
"""Paired-by-round ratios: in each round, config / baseline measured minutes apart.
Shared slow phases (e.g. TPC-B rounds 4-5 of formal-C) cancel in the ratio.
Usage: scripts/paired.py --tag TAG BASE=spec X=spec ...   [--out FILE]
Prints median and min..max of the per-round ratio for TPS, p95 and user CPU/tx."""
import argparse, statistics
from summarize import load, METRICS
from compare import group
fn = dict(METRICS)
ap = argparse.ArgumentParser(); ap.add_argument("--tag", action="append", default=[]); ap.add_argument("--out")
ap.add_argument("configs", nargs="+"); a = ap.parse_args()
rows = load(set(a.tag)); specs = [c.split("=", 1) for c in a.configs]
base = {r["rep"]: r for r in group(rows, specs[0][1])}
lines = [f"Paired per-round ratio vs **{specs[0][0]}** (median, min..max over rounds)", "",
         "| config | rounds | tps | p95_ms | user_us/tx |", "|---|---|---|---|---|"]
for name, spec in specs[1:]:
    g = {r["rep"]: r for r in group(rows, spec)}
    reps = sorted(set(g) & set(base)); cells = [f"{name} `{spec}`", str(len(reps))]
    for m in ("tps", "p95_ms", "user_us/tx"):
        q = [fn[m](g[k]) / fn[m](base[k]) - 1 for k in reps]
        cells.append(f"{statistics.median(q):+.1%} ({min(q):+.1%}..{max(q):+.1%})")
    lines.append("| " + " | ".join(cells) + " |")
out = "\n".join(lines); print(out)
if a.out: open(a.out, "a").write(out + "\n\n")
