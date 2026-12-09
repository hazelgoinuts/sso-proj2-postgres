#!/usr/bin/env python3
"""Figures for the report from data/raw/results.jsonl.
Usage: scripts/plot.py <formal-tag> [--sweep-tag m2-probe]
Writes report/fig_*.png. Bars are medians; whiskers span min..max of the 5 runs.
"""
import argparse, os, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from summarize import load, METRICS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FN = dict(METRICS)
COMP = [("o2", "O2"), ("lto", "ThinLTO"), ("pgo-all", "PGO"), ("ltopgo-all", "ThinLTO+PGO")]
APP = [(("default", "simple"), "as shipped"), (("sb1g", "simple"), "shared_buffers=1GB"),
       (("default", "prepared"), "prepared stmts"), (("sb1g", "prepared"), "both")]


def stats(rows, metric):
    xs = [FN[metric](r) for r in rows]
    m = statistics.median(xs)
    return m, m - min(xs), max(xs) - m


def ablation(rows, workload, clients, metric, ylabel, fname):
    fig, ax = plt.subplots(figsize=(8, 4))
    w = 0.2
    for i, (v, vname) in enumerate(COMP):
        meds, lo, hi = [], [], []
        for (conf, proto), _ in APP:
            g = [r for r in rows if r["variant"] == v and r["conf"] == conf and r["protocol"] == proto
                 and r["workload"] == workload and r["clients"] == clients]
            m, l, h = stats(g, metric) if g else (0, 0, 0)
            meds.append(m); lo.append(l); hi.append(h)
        xs = [j + (i - 1.5) * w for j in range(len(APP))]
        ax.bar(xs, meds, w, yerr=[lo, hi], capsize=2, label=vname)
    ax.set_xticks(range(len(APP)), [a for _, a in APP])
    ax.set_ylabel(ylabel)
    ax.set_title(f"{workload}, {clients} clients")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "report", fname), dpi=150)


def sweep(rows, fname):
    g = sorted([r for r in rows if r["workload"] == "select" and r["variant"] == "o2"
                and r["conf"] == "default" and r["protocol"] == "simple"], key=lambda r: r["clients"])
    if not g:
        return
    c = [r["clients"] for r in g]
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    ax[0].plot(c, [r["tps"] / 1000 for r in g], "o-")
    ax[0].set_xlabel("clients"); ax[0].set_ylabel("TPS (thousands)")
    ax[1].plot(c, [r["derived"]["ipc_p"] for r in g], "o-", label="P-core IPC")
    ax[1].plot(c, [r["derived"]["ipc_e"] for r in g], "s-", label="E-core IPC")
    ax[1].plot(c, [r["derived"]["p_instr_share"] for r in g], "^--", label="P-core instr. share")
    ax[1].set_xlabel("clients"); ax[1].legend(fontsize=8)
    for a in ax:
        a.axvline(5, color="gray", lw=0.5)
    fig.suptitle("read-only, O2 build, as shipped (one run per point)")
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "report", fname), dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--sweep-tag", default="m2-probe")
    a = ap.parse_args()
    rows = load({a.tag})
    ablation(rows, "select", 16, "tps", "TPS", f"fig_ablation_tps_{a.tag}.png")
    ablation(rows, "select", 16, "user_us/tx", "server user CPU µs / tx", f"fig_ablation_user_{a.tag}.png")
    ablation(rows, "select", 16, "instr/tx", "server instructions / tx", f"fig_ablation_instr_{a.tag}.png")
    sweep(load({a.sweep_tag}), "fig_sweep.png")
