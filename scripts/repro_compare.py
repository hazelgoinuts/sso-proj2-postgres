#!/usr/bin/env python3
"""Reproducibility: compare two independent runs of the matrix (different tags),
configuration by configuration, on business metrics and per-transaction counters.
Usage: scripts/repro_compare.py <tag-A> <tag-B> [--out FILE]
For each configuration present in both: medians, relative difference B vs A, and
whether the two sets of runs overlap.
"""
import argparse, statistics
from collections import defaultdict
from summarize import load, METRICS

KEY = ("variant", "conf", "workload", "clients", "protocol", "taskpolicy")
SHOW = ("tps", "p95_ms", "instr/tx", "cyc/tx", "user_us/tx", "srv_cores", "P_share")
fn = dict(METRICS)

ap = argparse.ArgumentParser()
ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--out")
args = ap.parse_args()
groups = {t: defaultdict(list) for t in (args.a, args.b)}
for t in groups:
    for r in load({t}):
        groups[t][tuple(r[k] for k in KEY)].append(r)
common = sorted(set(groups[args.a]) & set(groups[args.b]), key=lambda k: tuple(map(str, k)))
lines = [f"Reproducibility: **{args.b}** vs **{args.a}** (median; relative difference; "
         "`≈` = the two sets of runs overlap)", "",
         "| config | n A/B | " + " | ".join(SHOW) + " |", "|---|---|" + "---|" * len(SHOW)]
for k in common:
    A, Bv = groups[args.a][k], groups[args.b][k]
    cells = ["/".join(map(str, k[:5])), f"{len(A)}/{len(Bv)}"]
    for m in SHOW:
        x, y = [fn[m](r) for r in A], [fn[m](r) for r in Bv]
        mx, my = statistics.median(x), statistics.median(y)
        overlap = not (max(x) < min(y) or max(y) < min(x))
        cells.append(f"{my:.4g} ({(my - mx) / mx:+.1%}){' ≈' if overlap else ''}")
    lines.append("| " + " | ".join(cells) + " |")
out = "\n".join(lines)
print(out)
if args.out:
    open(args.out, "w").write(out + "\n")
