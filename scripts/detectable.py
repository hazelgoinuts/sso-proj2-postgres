#!/usr/bin/env python3
"""How large a regression can the regression check detect?

Under results/CRITERIA.md an effect is established only if the median difference
exceeds half-range(X) + half-range(base) and the ranges do not overlap. Assuming a
regressed configuration has the same spread as the configuration it is compared with,
the smallest detectable change is about
    (half-range(X) + half-range(base)) / median(base)
and, for non-overlap, at least (max(base) - min(base)) / median(base) in the bad direction
when X has zero spread. We report the larger of the two per metric.
Usage: scripts/detectable.py --tag TAG BASE=spec X=spec ...   (first is the baseline)
"""
import argparse, statistics
from summarize import load, METRICS
from compare import group

SHOW = ("tps", "p95_ms", "instr/tx", "user_us/tx")
ap = argparse.ArgumentParser()
ap.add_argument("--tag", action="append", default=[])
ap.add_argument("--out")
ap.add_argument("configs", nargs="+")
a = ap.parse_args()
rows = load(set(a.tag))
fn = dict(METRICS)
specs = [c.split("=", 1) for c in a.configs]
base = group(rows, specs[0][1])
lines = [f"Smallest change detectable vs **{specs[0][0]}** `{specs[0][1]}` (n={len(base)})", "",
         "| config | n | " + " | ".join(SHOW) + " |", "|---|---|" + "---|" * len(SHOW)]
for name, spec in specs[1:]:
    g = group(rows, spec)
    cells = [f"{name} `{spec}`", str(len(g))]
    for m in SHOW:
        b = [fn[m](r) for r in base]; x = [fn[m](r) for r in g]
        mb = statistics.median(b)
        hb, hx = (max(b) - min(b)) / 2, (max(x) - min(x)) / 2
        need = max(hb + hx, 2 * hb) / mb
        cells.append(f"±{need:.1%}")
    lines.append("| " + " | ".join(cells) + " |")
out = "\n".join(lines)
print(out)
if a.out:
    open(a.out, "a").write(out + "\n\n")
