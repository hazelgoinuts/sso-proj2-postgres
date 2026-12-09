#!/usr/bin/env python3
"""Apply results/CRITERIA.md to pairs of configurations.

A configuration is "variant/conf/workload/clients/protocol[/taskpolicy]" (taskpolicy
defaults to none). Each pair prints, per metric, the medians, the relative change,
and whether the effect is established:
  |median difference| > half-range(X) + half-range(Y)  AND  the ranges do not overlap.

Usage: scripts/compare.py --tag TAG BASE=o2/default/select/8/simple X=pgo/default/select/8/simple ...
       (the first config is the baseline for all others)
       --out FILE writes the Markdown table as well.
"""
import argparse, statistics
from summarize import load, METRICS

KEY = ("variant", "conf", "workload", "clients", "protocol", "taskpolicy")
SHOW = ("tps", "p95_ms", "instr/tx", "user_us/tx", "cyc/tx", "sys_us/tx")


def group(rows, spec):
    parts = spec.split("/")
    parts += [""] * (len(KEY) - len(parts))
    want = dict(zip(KEY, parts))
    want["clients"] = int(want["clients"])
    return [r for r in rows if all(r[k] == v for k, v in want.items())]


def verdict(x, y):
    mx, my = statistics.median(x), statistics.median(y)
    hx, hy = (max(x) - min(x)) / 2, (max(y) - min(y)) / 2
    apart = max(x) < min(y) or max(y) < min(x)
    ok = abs(mx - my) > hx + hy and apart
    return mx, my, (mx - my) / my, ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--out")
    ap.add_argument("configs", nargs="+")
    a = ap.parse_args()
    rows = load(set(a.tag))
    fns = dict(METRICS)
    specs = [c.split("=", 1) if "=" in c else (c, c) for c in a.configs]
    base_name, base_spec = specs[0]
    base = group(rows, base_spec)
    lines = [f"Baseline **{base_name}** = `{base_spec}` (n={len(base)})", "",
             "| config | n | " + " | ".join(SHOW) + " |", "|---|---|" + "---|" * len(SHOW)]
    for name, spec in specs[1:]:
        g = group(rows, spec)
        cells = [f"{name} `{spec}`", str(len(g))]
        for m in SHOW:
            mx, my, rel, ok = verdict([fns[m](r) for r in g], [fns[m](r) for r in base])
            cells.append(f"{mx:.4g} ({rel:+.1%}) " + ("**成立**" if ok else "噪声内"))
        lines.append("| " + " | ".join(cells) + " |")
    out = "\n".join(lines)
    print(out)
    if a.out:
        with open(a.out, "a") as f:
            f.write(out + "\n\n")
