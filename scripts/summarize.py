#!/usr/bin/env python3
"""Summarise data/raw/results.jsonl: one row per configuration with the median and
spread of business metrics (TPS, p95) and server-side counters.

Usage: scripts/summarize.py [--tag TAG ...] [--out data/processed/summary_<tag>.md]
"""
import argparse, json, os, statistics
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = ("variant", "conf", "workload", "clients", "protocol", "taskpolicy")
METRICS = [
    ("tps", lambda r: r["tps"]),
    ("p95_ms", lambda r: r["lat_ms"]["p95"]),
    ("instr/tx", lambda r: r["derived"]["instr_per_tx"]),
    ("cyc/tx", lambda r: r["derived"]["cyc_per_tx"]),
    ("user_us/tx", lambda r: r["server"]["user_ns"] / 1e3 / r["tx_in_window"]),
    ("sys_us/tx", lambda r: r["server"]["sys_ns"] / 1e3 / r["tx_in_window"]),
    ("ipc_P", lambda r: r["derived"].get("ipc_p")),
    ("ipc_E", lambda r: r["derived"].get("ipc_e")),
    ("P_share", lambda r: r["derived"]["p_instr_share"]),
    ("ghz", lambda r: r["derived"]["ghz"]),
    ("srv_cores", lambda r: r["derived"].get("cpu_cores")),
    ("srv_runq_s", lambda r: r["derived"].get("runq_wait_s")),
    ("cli_cores", lambda r: r.get("client", {}).get("cpu_cores")),
    ("ckpt", lambda r: r.get("checkpoints_in_window")),
]


def load(tags):
    rows = []
    with open(os.path.join(ROOT, "data", "raw", "results.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            if not tags or r["tag"] in tags:
                rows.append(r)
    return rows


def spread(xs):
    """median, relative half-range ((max-min)/2/median), coefficient of variation"""
    m = statistics.median(xs)
    if len(xs) < 2 or m == 0:
        return m, None, None
    return m, (max(xs) - min(xs)) / 2 / m, statistics.stdev(xs) / statistics.fmean(xs)


def table(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in KEY)].append(r)
    out = ["| " + " | ".join(KEY + ("n",) + tuple(m for m, _ in METRICS)) + " |",
           "|" + "---|" * (len(KEY) + 1 + len(METRICS))]
    for k in sorted(groups, key=lambda k: tuple(str(x) for x in k)):
        g = groups[k]
        cells = list(map(str, k)) + [str(len(g))]
        for name, fn in METRICS:
            xs = [v for v in (fn(r) for r in g) if v is not None]
            if not xs:
                cells.append("–")
                continue
            m, half, cv = spread(xs)
            fmt = f"{m:.0f}" if m > 100 else f"{m:.3g}"
            cells.append(fmt + (f" ±{half:.1%}" if half is not None and name in ("tps", "p95_ms", "instr/tx", "user_us/tx") else ""))
        power = {(r["power_before"]["ac"], r["power_before"]["lowpowermode"]) for r in g}
        cells[0] += "" if power == {(True, "0")} else " *"
        out.append("| " + " | ".join(cells) + " |")
    out.append("")
    out.append("± is half the min–max range relative to the median. "
               "`*` marks groups not measured on AC power with low-power mode off.")
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--out")
    a = ap.parse_args()
    t = table(load(set(a.tag)))
    if a.out:
        with open(a.out, "w") as f:
            f.write(t + "\n")
    print(t)
