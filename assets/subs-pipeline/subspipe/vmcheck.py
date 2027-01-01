"""vmcheck: is the shared VM free for a heavy job (large-v3 ASR, crops, diarization)?

Prints MemAvailable, GPU (nvidia-smi if present) and heavy processes (RSS >= 1.5 GB or CPU >= 150%)
with their working dirs, so you can see e.g. Diarizer's diarization_lab runs.
Exit 0 = free; exit 1 = busy. When busy: PAUSE. Never fall back to a smaller Whisper model.
Ask the owning agent for a heads-up when it finishes and recheck on a timed wait.
"""
from __future__ import annotations
import argparse, os, shutil, subprocess

MIN_AVAIL_GB = 6.0


def meminfo():
    m = {}
    for l in open("/proc/meminfo"):
        k, v = l.split(":"); m[k] = int(v.split()[0]) / 1048576
    return m


def heavy(min_rss_gb=1.5, min_cpu=150.0):
    out = subprocess.run(["ps", "-eo", "pid,user,%cpu,rss,etime,args", "--sort=-rss"], capture_output=True, text=True).stdout
    rows = []
    for l in out.splitlines()[1:]:
        p = l.split(None, 5)
        if len(p) < 6 or int(p[0]) == os.getpid():
            continue
        rss = int(p[3]) / 1048576; cpu = float(p[2])
        if rss >= min_rss_gb or cpu >= min_cpu:
            try:
                cwd = os.readlink(f"/proc/{p[0]}/cwd")
            except OSError:
                cwd = "?"
            rows.append((p[0], cpu, rss, p[4], cwd, p[5][:120]))
    return rows


def check(verbose=True, need_gb=MIN_AVAIL_GB):
    m = meminfo(); avail = m.get("MemAvailable", 0)
    H = heavy()
    gpu = ""
    if shutil.which("nvidia-smi"):
        gpu = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader"],
                             capture_output=True, text=True).stdout.strip()
    busy = avail < need_gb or bool(H)
    if verbose:
        print(f"RAM available {avail:.1f} GB of {m.get('MemTotal', 0):.1f} GB (need >= {need_gb} GB); cpus {os.cpu_count()}")
        print(f"GPU: {gpu or 'none'}")
        for pid, cpu, rss, et, cwd, args in H:
            print(f"  HEAVY pid {pid} cpu {cpu:.0f}% rss {rss:.1f} GB up {et} cwd {cwd} :: {args}")
        print("VM BUSY - pause (do not downgrade the model), ask the owner for a heads-up, recheck on a timed wait"
              if busy else "VM free")
    return not busy


def guard(force=False):
    """Call before loading large-v3. Refuses when busy unless --force (only when you know the load is yours)."""
    if not check() and not force:
        raise SystemExit(2)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs vmcheck", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--need-gb", type=float, default=MIN_AVAIL_GB)
    a = ap.parse_args(argv)
    raise SystemExit(0 if check(need_gb=a.need_gb) else 1)
