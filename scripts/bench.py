#!/usr/bin/env python3
"""Run one pgbench measurement and append one JSON line of results.

Each run:
  1. clones the pristine data directory (APFS copy-on-write, near-zero disk),
  2. starts the chosen PostgreSQL build with conf/base.conf + conf/<conf>.conf,
  3. warms up, then runs the measured pgbench with a per-transaction log,
  4. samples instructions/cycles of every server process via build/pidctr
     at the start and end of the measured window,
  5. stops the server, summarises, stores a latency histogram, deletes the clone.

Example:
  scripts/bench.py --variant o2 --conf default --workload tpcb -c 8 -T 30 --tag smoke
"""
import argparse, gzip, json, os, re, shutil, statistics, subprocess, sys, tempfile, threading, time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build")
PORT = 55432
SOCK = "/tmp"
ENV = dict(os.environ, LC_ALL="C", LANG="C")
# Data directories live under a name ending in .noindex so Spotlight does not index
# the 1.4 GB clone each run creates (it did index build/pgdata: 14k entries in mdfind).
PGDATA = os.path.join(B, "pgdata.noindex")


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, env=kw.pop("env", ENV), **kw)


def bindir(variant):
    return os.path.join(B, "inst", variant, "bin")


def power_state():
    out = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout
    lpm = subprocess.run(["pmset", "-g"], capture_output=True, text=True).stdout
    adp = subprocess.run(["pmset", "-g", "adapter"], capture_output=True, text=True).stdout
    pct = re.search(r"(\d+)%", out)
    return {
        "adapter_w": next((int(l.split("=")[1].strip().rstrip("W")) for l in adp.splitlines()
                           if l.strip().startswith("Wattage")), None),
        "charge_pct": int(pct[1]) if pct else None,
        "ac": "AC Power" in out,
        "batt_line": out.strip().splitlines()[-1].strip() if out.strip() else "",
        "lowpowermode": next((l.split()[-1] for l in lpm.splitlines() if "lowpowermode" in l), "?"),
    }


def ps_times():
    """CPU seconds of every process (ps sees all users' processes without root)."""
    out = subprocess.run(["ps", "-A", "-o", "pid=,time=,comm="], capture_output=True, text=True).stdout
    res = {}
    for line in out.splitlines():
        f = line.split(None, 2)
        if len(f) < 3:
            continue
        secs = 0.0
        for part in f[1].replace("-", ":").split(":"):
            secs = secs * 60 + float(part)
        res[int(f[0])] = (secs, os.path.basename(f[2]))
    return res


def background(a, b, exclude, window):
    """CPU used during the window by processes other than the server and pgbench."""
    per = Counter()
    for pid, (t1, comm) in b.items():
        if pid in exclude:
            continue
        per[comm] += t1 - a.get(pid, (0.0, comm))[0]
    tot = sum(v for v in per.values() if v > 0)
    return dict(bg_cores=tot / window,
                bg_top=[(c, round(v / window, 3)) for c, v in per.most_common(5)])


def server_pids(datadir):
    with open(os.path.join(datadir, "postmaster.pid")) as f:
        pm = int(f.readline())
    kids = subprocess.run(["pgrep", "-P", str(pm)], capture_output=True, text=True).stdout.split()
    return [pm] + [int(k) for k in kids]


def counters(pids):
    if not pids:
        return {}
    out = subprocess.run([os.path.join(B, "pidctr")] + [str(p) for p in pids],
                         capture_output=True, text=True).stdout
    res = {}
    for line in out.splitlines():
        f = [int(x) for x in line.split()]
        res[f[0]] = dict(instr=f[1], cyc=f[2], pinstr=f[3], pcyc=f[4], user_ns=f[5], sys_ns=f[6],
                         energy_nj=f[7], runnable_ns=f[8])
    return res


def delta(a, b):
    """Sum counter deltas over processes alive at both snapshots."""
    tot = Counter()
    for pid in set(a) & set(b):
        for k in a[pid]:
            tot[k] += b[pid][k] - a[pid][k]
    return dict(tot)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)
    ap.add_argument("--conf", default="default")
    ap.add_argument("--workload", choices=["tpcb", "select"], default="tpcb")
    ap.add_argument("--pristine", default=os.path.join(PGDATA, "pristine"))
    ap.add_argument("-c", "--clients", type=int, default=8)
    ap.add_argument("-j", "--threads", type=int, default=0, help="pgbench threads (default: clients, max 4)")
    ap.add_argument("-T", "--seconds", type=int, default=30)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("-M", "--protocol", default="simple", choices=["simple", "extended", "prepared"])
    ap.add_argument("--taskpolicy", default="", help="extra taskpolicy args for server and client, e.g. '-c utility'")
    ap.add_argument("--client-taskpolicy", default="",
                    help="taskpolicy args for pgbench only, e.g. '-c utility' (no root needed to demote)")
    ap.add_argument("--waits", action="store_true", help="sample pg_stat_activity wait events")
    ap.add_argument("--sample-backend", type=float, default=0,
                    help="run macOS `sample` on one client backend for this many seconds")
    ap.add_argument("--tag", default="adhoc")
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--profile-dir", default="", help="LLVM_PROFILE_FILE dir for pgogen builds")
    a = ap.parse_args()
    threads = a.threads or min(a.clients, 4)

    run_id = f"{a.tag}_{a.variant}_{a.conf}_{a.workload}_c{a.clients}_M{a.protocol}_r{a.rep}_{time.strftime('%Y%m%dT%H%M%S')}"
    outdir = os.path.join(a.out, a.tag)
    os.makedirs(outdir, exist_ok=True)

    work = tempfile.mkdtemp(prefix="pgrun_", dir=PGDATA)
    data = os.path.join(work, "data")
    sh(["cp", "-c", "-R", a.pristine, data])  # APFS clone
    with open(os.path.join(data, "postgresql.conf"), "a") as f:
        f.write(f"\ninclude '{ROOT}/conf/base.conf'\ninclude '{ROOT}/conf/{a.conf}.conf'\n")

    if a.variant == "pgogen":
        # instrumented client tools would otherwise drop default.profraw in the cwd
        ENV["LLVM_PROFILE_FILE"] = os.path.join(work, "client-%m.profraw")
    env = dict(ENV)
    if a.profile_dir:
        os.makedirs(a.profile_dir, exist_ok=True)
        # %4m: pool of 4 files merged in place under a file lock. On macOS %p is
        # expanded once in the postmaster, so forked backends would all overwrite
        # the postmaster's file; merge-pool mode is safe for many writers.
        env["LLVM_PROFILE_FILE"] = os.path.join(a.profile_dir, "pg-%4m.profraw")
    tp = a.taskpolicy.split()
    pre = (["taskpolicy"] + tp) if tp else []
    ctp = (a.client_taskpolicy or a.taskpolicy).split()
    cpre = (["taskpolicy"] + ctp) if ctp else []

    bd = bindir(a.variant)
    srvlog = os.path.join(work, "server.log")
    sh(pre + [os.path.join(bd, "pg_ctl"), "-D", data, "-l", srvlog, "-w", "-t", "120", "start"],
       env=env, stdout=subprocess.DEVNULL)
    pstate_before = power_state()
    pgb = [os.path.join(bd, "pgbench"), "-h", SOCK, "-p", str(PORT), "-n", "-M", a.protocol,
           "-c", str(a.clients), "-j", str(threads)]
    if a.workload == "select":
        pgb.append("-S")
    try:
        # warm-up (not measured)
        if a.warmup:
            sh(cpre + pgb + ["-T", str(a.warmup), "postgres"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        logprefix = os.path.join(work, "txlog")
        snaps = {}

        def sampler():
            time.sleep(1.0)  # let pgbench connect; backends then live the whole run
            pids = server_pids(data)
            snaps["t0"] = time.time()
            snaps["a"] = counters(pids)
            snaps["ca"] = counters([snaps["client_pid"]])  # pgbench itself, same window
            snaps["psa"] = ps_times()
            snaps["pids"] = pids
            if a.sample_backend:
                # pick one pgbench backend (not the wait-event poller's session)
                kids = subprocess.run(
                    [os.path.join(bd, "psql"), "-h", SOCK, "-p", str(PORT), "-At", "-X", "-c",
                     "select pid from pg_stat_activity where application_name='pgbench' limit 1", "postgres"],
                    capture_output=True, text=True, env=ENV).stdout.split()
                if kids:
                    subprocess.Popen(["sample", kids[0], str(a.sample_backend), "-file",
                                      os.path.join(outdir, run_id + ".sample.txt")],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(a.seconds - 2.0)
            snaps["t1"] = time.time()
            snaps["b"] = counters(pids)
            snaps["cb"] = counters([snaps["client_pid"]])
            snaps["psb"] = ps_times()

        th = threading.Thread(target=sampler)
        waits = None
        if a.waits:
            # one psql session polls pg_stat_activity every 100 ms during the run
            n_polls = int((a.seconds - 2) / 0.1)
            q = ("select coalesce(wait_event_type,'CPU')||':'||coalesce(wait_event,'running') "
                 "from pg_stat_activity where backend_type='client backend' and pid<>pg_backend_pid() "
                 "and state<>'idle'")
            script = (q + ";\nselect pg_sleep(0.1);\n") * n_polls
            waits = subprocess.Popen(
                [os.path.join(bd, "psql"), "-h", SOCK, "-p", str(PORT), "-At", "-X", "-q", "postgres"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=ENV)
            threading.Thread(target=lambda: (waits.stdin.write(script), waits.stdin.close()),
                             daemon=True).start()
        t_start = time.time()
        # taskpolicy execs its argument, so the Popen pid is pgbench's pid
        p = subprocess.Popen(cpre + pgb + ["-T", str(a.seconds), "-l", "--log-prefix", logprefix, "postgres"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=ENV)
        snaps["client_pid"] = p.pid
        th.start()
        pg_out, pg_err = p.communicate()
        th.join()
        wait_counts = None
        if waits:
            wout = waits.stdout.read()
            waits.wait(timeout=30)
            wait_counts = dict(Counter(l for l in wout.splitlines() if ":" in l).most_common())
        pgbench_out = pg_out + pg_err
        if p.returncode != 0:
            raise RuntimeError("pgbench failed:\n" + pgbench_out)
    finally:
        subprocess.run([os.path.join(bd, "pg_ctl"), "-D", data, "-m", "fast", "-w", "stop"],
                       env=env, stdout=subprocess.DEVNULL)
    pstate_after = power_state()

    # latency from the per-transaction log: column 3 is latency in microseconds,
    # columns 5,6 are the completion time (epoch seconds, microseconds).
    lat, ends = [], []
    for fn in os.listdir(work):
        if fn.startswith("txlog"):
            with open(os.path.join(work, fn)) as f:
                for line in f:
                    x = line.split()
                    lat.append(int(x[2]))
                    ends.append(int(x[4]) + int(x[5]) / 1e6)
    lat.sort()
    n = len(lat)
    pct = lambda q: lat[min(n - 1, int(q * n))]
    # counters window: transactions completed inside [t0, t1]
    w0, w1 = snaps["t0"], snaps["t1"]
    tx_in_window = sum(1 for e in ends if w0 <= e <= w1)
    d = delta(snaps["a"], snaps["b"])
    cd = delta(snaps["ca"], snaps["cb"])
    win = w1 - w0

    def core_split(x):
        """P-core and E-core IPC separately; runnable time includes on-core time,
        so run-queue wait = runnable - cpu (verified with 22 spinners on 11 cores)."""
        if not x.get("cyc"):
            return {}
        ecyc, einstr = x["cyc"] - x["pcyc"], x["instr"] - x["pinstr"]
        cpu = x["user_ns"] + x["sys_ns"]
        return dict(ipc_p=x["pinstr"] / x["pcyc"] if x["pcyc"] else None,
                    ipc_e=einstr / ecyc if ecyc > 0 else None,
                    p_cyc_share=x["pcyc"] / x["cyc"],
                    cpu_cores=cpu / 1e9 / win,  # average cores busy during the window
                    runq_wait_s=(x["runnable_ns"] - cpu) / 1e9)

    # checkpoints that started inside the measured window (server log, local time)
    ckpt = 0
    with open(srvlog) as f:
        for line in f:
            if "checkpoint starting:" in line and "shutdown" not in line:
                ts = time.mktime(time.strptime(line[:19], "%Y-%m-%d %H:%M:%S"))
                ckpt += w0 - 1 <= ts <= w1
    tps_line = [l for l in pgbench_out.splitlines() if l.startswith("tps =")]
    res = dict(
        run_id=run_id, tag=a.tag, variant=a.variant, conf=a.conf, workload=a.workload,
        clients=a.clients, threads=threads, protocol=a.protocol, seconds=a.seconds, rep=a.rep,
        taskpolicy=a.taskpolicy + (f" client:{a.client_taskpolicy}" if a.client_taskpolicy else ""),
        tps=n / a.seconds,
        tps_pgbench=float(tps_line[0].split()[2]) if tps_line else None,
        lat_ms=dict(mean=statistics.fmean(lat) / 1000, p50=pct(.50) / 1000, p95=pct(.95) / 1000,
                    p99=pct(.99) / 1000, max=lat[-1] / 1000),
        n_tx=n,
        window_s=w1 - w0, tx_in_window=tx_in_window,
        server=dict(nproc=len(snaps["pids"]), **d),
        derived=dict(
            ipc=d["instr"] / d["cyc"] if d.get("cyc") else None,
            instr_per_tx=d["instr"] / tx_in_window if tx_in_window else None,
            cyc_per_tx=d["cyc"] / tx_in_window if tx_in_window else None,
            p_instr_share=d["pinstr"] / d["instr"] if d.get("instr") else None,
            ghz=d["cyc"] / (d["user_ns"] + d["sys_ns"]) if d.get("user_ns") else None,
            cpu_s_per_tx=(d["user_ns"] + d["sys_ns"]) / 1e9 / tx_in_window if tx_in_window else None,
            sys_share=d["sys_ns"] / (d["user_ns"] + d["sys_ns"]) if d.get("user_ns") else None,
            user_us_per_tx=d["user_ns"] / 1e3 / tx_in_window if tx_in_window else None,
            **core_split(d),
        ),
        client=dict(cd, **core_split(cd), threads=threads),
        checkpoints_in_window=ckpt,
        **background(snaps["psa"], snaps["psb"],
                     set(snaps["pids"]) | {snaps["client_pid"], os.getpid()}, win),
        waits=wait_counts,
        power_before=pstate_before, power_after=pstate_after,
        started=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t_start)),
    )
    # raw outputs kept in the repo: pgbench stdout, server log, latency histogram (10 us buckets)
    with open(os.path.join(outdir, run_id + ".pgbench.txt"), "w") as f:
        f.write(" ".join(pgb) + "\n" + pgbench_out)
    shutil.copy(srvlog, os.path.join(outdir, run_id + ".server.log"))
    hist = Counter(v // 10 * 10 for v in lat)
    with gzip.open(os.path.join(outdir, run_id + ".lathist.csv.gz"), "wt") as f:
        f.write("latency_us_bucket,count\n")
        for k in sorted(hist):
            f.write(f"{k},{hist[k]}\n")
    with open(os.path.join(outdir, run_id + ".counters.json"), "w") as f:
        json.dump(dict(a=snaps["a"], b=snaps["b"], t0=w0, t1=w1), f)
    with open(os.path.join(a.out, "results.jsonl"), "a") as f:
        f.write(json.dumps(res) + "\n")
    shutil.rmtree(work)
    print(json.dumps(dict(run=run_id, tps=round(res["tps"], 1), p95_ms=res["lat_ms"]["p95"],
                          ipc=res["derived"]["ipc"], instr_per_tx=res["derived"]["instr_per_tx"],
                          ac=pstate_before["ac"], bg_cores=round(res["bg_cores"], 3))))


if __name__ == "__main__":
    import atexit, glob
    old = os.path.join(B, "pgdata")
    if os.path.isdir(old) and not os.path.exists(PGDATA):
        os.rename(old, PGDATA)  # one-time move; only one bench.py runs at a time
    # remove clones left behind by a failed run (successful runs delete their own)
    atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True)
                             for d in glob.glob(os.path.join(PGDATA, "pgrun_*"))])
    main()
