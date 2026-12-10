#!/usr/bin/env python3
"""Background CPU load: cores used by all processes over a short interval.

  scripts/bgload.py measure [seconds]          print "<cores> <top processes>"
  scripts/bgload.py wait <threshold> <max_s>   wait until a 10 s sample is <= threshold
                                               cores (gives up after max_s; exit 0 either way)
  scripts/bgload.py void <tag> <since> <threshold>
      if any run of <tag> started at or after <since> (YYYY-mm-ddTHH:MM:SS) has
      bg_cores > max(threshold, quietest run of <tag> so far + 1.0): move those runs to data/raw/<tag>/void-bgload/ and exit 3.
"""
import json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench import ps_times, background, ROOT


def measure(sec):
    a = ps_times(); time.sleep(sec); b = ps_times()
    return background(a, b, {os.getpid()}, sec)


cmd = sys.argv[1]
if cmd == "measure":
    r = measure(float(sys.argv[2]) if len(sys.argv) > 2 else 10)
    print(f"{r['bg_cores']:.2f}", r["bg_top"])
elif cmd == "wait":
    thr, limit = float(sys.argv[2]), float(sys.argv[3])
    t0 = time.time()
    while True:
        r = measure(10)
        print(time.strftime("%H:%M:%S"), f"background {r['bg_cores']:.2f} cores", r["bg_top"], flush=True)
        if r["bg_cores"] <= thr or time.time() - t0 >= limit:
            break
elif cmd == "void":
    tag, since, thr = sys.argv[2], sys.argv[3], float(sys.argv[4])
    path = os.path.join(ROOT, "data", "raw", "results.jsonl")
    rows = [(json.loads(l), l) for l in open(path)]
    hit = [r for r, _ in rows if r["tag"] == tag and r["started"] >= since]
    # threshold relative to the steady background: the quietest run of this tag so far + 1 core
    # (never below the fixed threshold given on the command line)
    quiet = min((r["bg_cores"] for r, _ in rows if r["tag"] == tag and "bg_cores" in r), default=0.0)
    thr = max(thr, quiet + 1.0)
    if not any(r.get("bg_cores", 0) > thr for r in hit):
        sys.exit(0)
    d = os.path.join(ROOT, "data", "raw", tag, "void-bgload"); os.makedirs(d, exist_ok=True)
    ids = {r["run_id"] for r in hit}
    src = os.path.join(ROOT, "data", "raw", tag)
    for f in os.listdir(src):
        if any(f.startswith(i) for i in ids):
            shutil.move(os.path.join(src, f), os.path.join(d, f))
    with open(os.path.join(d, "results.void.jsonl"), "a") as f:
        f.writelines(l for r, l in rows if r["run_id"] in ids)
    with open(path, "w") as f:
        f.writelines(l for r, l in rows if r["run_id"] not in ids)
    print(f"voided round since {since} (threshold {thr:.2f}): max bg_cores {max(r.get('bg_cores', 0) for r in hit):.2f}")
    sys.exit(3)
