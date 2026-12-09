#!/usr/bin/env python3
"""Generate every comparison table the report cites, for one formal tag.
Output: data/processed/compare_<tag>.md (each table applies results/CRITERIA.md).
Usage: scripts/report_tables.py <tag>
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1]
out = os.path.join(ROOT, "data", "processed", f"compare_{tag}.md")
open(out, "w").write(f"# Comparisons for {tag}\n\n")


def cmp(title, *configs):
    with open(out, "a") as f:
        f.write(f"## {title}\n\n")
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "compare.py"), "--tag", tag, "--out", out,
                    *configs], check=True, stdout=subprocess.DEVNULL)


S16 = "select/16"
cmp("Read-only, 16 clients: each layer alone vs. as shipped",
    f"O2=o2/default/{S16}/simple", f"LTO=lto/default/{S16}/simple", f"PGO=pgo-all/default/{S16}/simple",
    f"LTO+PGO=ltopgo-all/default/{S16}/simple", f"sb1g=o2/sb1g/{S16}/simple",
    f"prepared=o2/default/{S16}/prepared", f"sb1g+prepared=o2/sb1g/{S16}/prepared",
    f"all=ltopgo-all/sb1g/{S16}/prepared")
cmp("Read-only, 16 clients: compiler layer on top of the tuned application/config",
    f"O2=o2/sb1g/{S16}/prepared", f"LTO=lto/sb1g/{S16}/prepared", f"PGO=pgo-all/sb1g/{S16}/prepared",
    f"LTO+PGO=ltopgo-all/sb1g/{S16}/prepared")
cmp("Read-only, 16 clients: application/config layer on top of LTO+PGO",
    f"none=ltopgo-all/default/{S16}/simple", f"sb1g=ltopgo-all/sb1g/{S16}/simple",
    f"prepared=ltopgo-all/default/{S16}/prepared", f"both=ltopgo-all/sb1g/{S16}/prepared")
cmp("PGO vs ThinLTO+PGO directly (read-only 16 clients, as shipped)",
    f"PGO=pgo-all/default/{S16}/simple", f"LTO+PGO=ltopgo-all/default/{S16}/simple")
cmp("PGO vs ThinLTO+PGO directly (read-only 16 clients, tuned application/config)",
    f"PGO=pgo-all/sb1g/{S16}/prepared", f"LTO+PGO=ltopgo-all/sb1g/{S16}/prepared")
cmp("PGO vs ThinLTO+PGO directly (TPC-B 8 clients, as shipped)",
    "PGO=pgo-all/default/tpcb/8/simple", "LTO+PGO=ltopgo-all/default/tpcb/8/simple")
cmp("Read-only, 4 clients (fits the P-cores)",
    "O2=o2/default/select/4/simple", "LTO+PGO=ltopgo-all/default/select/4/simple",
    "sb1g+prepared=o2/sb1g/select/4/prepared", "all=ltopgo-all/sb1g/select/4/prepared")
cmp("Regression check: TPC-B-like, 8 clients",
    "O2=o2/default/tpcb/8/simple", "LTO=lto/default/tpcb/8/simple", "PGO=pgo-all/default/tpcb/8/simple",
    "LTO+PGO=ltopgo-all/default/tpcb/8/simple", "sb1g+prepared=o2/sb1g/tpcb/8/prepared",
    "all=ltopgo-all/sb1g/tpcb/8/prepared")
cmp("PGO training workload, read-only 16 clients, as shipped",
    f"O2=o2/default/{S16}/simple", f"trained-sel=pgo-sel/default/{S16}/simple",
    f"trained-tpcb=pgo-tpcb/default/{S16}/simple", f"trained-all=pgo-all/default/{S16}/simple")
cmp("PGO training workload, read-only 16 clients, tuned application/config",
    f"O2=o2/sb1g/{S16}/prepared", f"trained-sel(simple)=pgo-sel/sb1g/{S16}/prepared",
    f"trained-stack=pgo-stack/sb1g/{S16}/prepared", f"trained-all=pgo-all/sb1g/{S16}/prepared")
cmp("PGO training workload, TPC-B 8 clients",
    "O2=o2/default/tpcb/8/simple", "trained-sel=pgo-sel/default/tpcb/8/simple",
    "trained-tpcb=pgo-tpcb/default/tpcb/8/simple", "trained-all=pgo-all/default/tpcb/8/simple")
print(out)
subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "detectable.py"), "--tag", tag, "--out", out,
                "O2=o2/default/tpcb/8/simple", "LTO=lto/default/tpcb/8/simple", "PGO=pgo-all/default/tpcb/8/simple",
                "LTO+PGO=ltopgo-all/default/tpcb/8/simple", "sb1g+prepared=o2/sb1g/tpcb/8/prepared",
                "all=ltopgo-all/sb1g/tpcb/8/prepared"], check=True, stdout=subprocess.DEVNULL)
