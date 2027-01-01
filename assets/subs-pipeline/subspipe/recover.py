"""recover: checkpointed Pass D recovery in one process, sharing one large-v3 model.

  subs recover --workdir DIR [--ver v01_raw] [--cues FILE] [--plan-only]

Runs endscan screening, dual-temperature dropout crops, grouped rescan (including 3-8 s gaps),
endscan investigation and the report-only thank-you audit. Rerun the same command after an
interruption: completed stages and completed crops are reused.
Nothing is inserted into cues. Review logs/recover_<ver>_candidates.tsv and the audit/endscan reports.
"""
from __future__ import annotations
import argparse, contextlib, csv, fcntl, hashlib, json, math, traceback
from pathlib import Path
from .common import Show, MODEL, fmt, ja_chars
from .checkpoint import atomic_json
from . import viewdata as V


def collect_cues(sh, ver, cues=None):
    if cues:
        return V.load(V.resolve(sh, cues))
    p = sh.ver_in(ver, "_cues.json")
    if p.exists():
        return V.load(p)
    from .jacues import load_edits, load_inserts_tsv, seg_at
    edits = load_edits(sh.w)
    out = []
    found = False
    for n, off, _ in sh.segments:
        p = sh.w / "segments" / n / "cues_ja.json"
        if not p.exists():
            continue
        found = True
        for i, c in enumerate(json.loads(p.read_text(encoding="utf-8"))["cues"]):
            e = edits.get(f"{n}:{i}", {})
            if e.get("drop"):
                continue
            out.append(dict(c, start=round(float(e.get("start", c["start"] + off)), 3),
                            end=round(float(e.get("end", c["end"] + off)), 3),
                            text_ja=e.get("ja", c.get("text_ja") or ""), seg=n))
    if not found:
        raise SystemExit("recover: no cues found; run subs post-asr first or pass --cues")
    for x in list(edits.get("_insert") or []) + load_inserts_tsv(sh.w):
        rec = dict(x, start=float(x["start"]), end=float(x["end"]),
                   text_ja=x.get("text_ja") or x.get("ja") or "")
        rec.setdefault("seg", seg_at(sh.segments, rec["start"]))
        if not any(c["start"] == rec["start"] and c["end"] == rec["end"] and c.get("text_ja") == rec["text_ja"]
                   for c in out):
            out.append(rec)
    return sorted(out, key=lambda c: (c["start"], c["end"]))


def dropout_plan(sh, cues):
    """Original non-silent ASR dropouts plus current >=8 s holes, including talk-segment edges."""
    intervals = []
    for n, off, end in sh.segments:
        p = sh.w / "segments" / n / "gaps.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            for g in d.get("dropouts_found", []):
                a, b = max(off, off + float(g["start"])), min(end, off + float(g["end"]))
                if b > a:
                    intervals.append((a, b))
        cs = sorted([c for c in cues if c["end"] > off and c["start"] < end], key=lambda c: c["start"])
        cursor = off
        for c in cs:
            a = min(end, max(off, float(c["start"])))
            if a - cursor >= 8.0:
                intervals.append((cursor, a))
            cursor = max(cursor, min(end, float(c["end"])))
        if end - cursor >= 8.0:
            intervals.append((cursor, end))

    # Merge overlapping intervals only within the same talk segment.
    merged = []
    for n, s, e in sh.segments:
        local = sorted((max(a, s), min(b, e)) for a, b in intervals if a < e and b > s)
        cur = []
        for a, b in local:
            if cur and a <= cur[-1][1] + 0.001:
                cur[-1][1] = max(cur[-1][1], b)
            else:
                cur.append([a, b])
        merged.extend(cur)

    windows = []
    for a, b in sorted(merged):
        count = max(1, math.ceil((b - a) / 30.0))
        for i in range(count):
            x = round(a + (b - a) * i / count, 2)
            y = round(a + (b - a) * (i + 1) / count, 2)
            if y > x:
                windows.append((x, y))
    return sorted(set(windows))


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def file_digest(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def write_tsv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE)
        w.writerow(["source", "start", "end", "T0.0", "T0.4_confirm", "coverage_by_existing", "flag", "window_why"])
        for r in rows:
            w.writerow([str(x).replace("\t", " ").replace("\n", " ") for x in r])
    tmp.replace(path)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs recover", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--out", help="write recovery outputs here instead of the workdir")
    ap.add_argument("--ver", default="v01_raw", help="cue version, or a label when stitching post-asr cues")
    ap.add_argument("--cues", help="explicit absolute-time cue JSON")
    ap.add_argument("--plan-only", action="store_true", help="write and summarize the plan without loading a model")
    ap.add_argument("--no-group", action="store_true", help="rescan each window separately")
    ap.add_argument("--no-filter", "--raw", dest="no_filter", action="store_true")
    ap.add_argument("--force", action="store_true", help="skip VM-busy refusal only if the load is your own")
    ap.add_argument("--from", dest="frm", help="endscan start HH:MM:SS")
    ap.add_argument("--to", help="endscan end HH:MM:SS")
    ap.add_argument("--limit", type=int, default=20, help="maximum candidate rows printed at the end; 0 = all")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out)
    L, C = sh.out / "logs", sh.out / "crops"
    C.mkdir(parents=True, exist_ok=True)
    with open(L / f"recover_{a.ver}.lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"recover: another recovery is running for {a.ver} in {sh.out}")
        try:
            _run(sh, a)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def _run(sh, a):
    from . import rescan, crops, endscan, thankyou_audit, allow_gaps
    L, C = sh.out / "logs", sh.out / "crops"
    v = a.ver
    cues = collect_cues(sh, v, a.cues)
    drops = dropout_plan(sh, cues)
    P = rescan.plan(sh, cues, max_gap=8.0)
    groups = crops.group_windows([(s, e) for s, e, _ in P], sh.segments)
    print(f"recover plan: {len(cues)} cues; {len(drops)} dropout crops; "
          f"{len(P)} rescan windows -> {len(P) if a.no_group else len(groups)} groups", flush=True)
    if a.plan_only:
        p = L / f"recover_{v}_plan.tsv"
        with open(p, "w", encoding="utf-8") as f:
            f.write("kind\tstart\tend\twhy\n")
            for s, e in drops:
                f.write(f"dropout\t{s:.2f}\t{e:.2f}\tdropout\n")
            for s, e, why in P:
                f.write(f"rescan\t{s:.2f}\t{e:.2f}\t{why}\n")
        print(f"recover plan -> {p} (no ASR)")
        return

    inputs = [sh.w / "segments" / n / fn for n, _, _ in sh.segments for fn in ("asr.json", "gaps.json")]
    inputs += sorted((sh.w / "segment_finder").glob("candidates*.json"))
    stretched_log = sh.w / "logs" / "stretched_gaps.tsv"
    if stretched_log.exists():
        inputs.append(stretched_log)
    audio = sh.audio.stat() if sh.audio.exists() else None
    fp = digest({
        "model": MODEL, "cues": cues, "segments": sh.segments, "dur": sh.dur,
        "files": {str(p): file_digest(p) for p in inputs},
        "audio": [str(sh.audio), audio.st_size, audio.st_mtime_ns] if audio else None,
        "options": {"no_group": a.no_group, "no_filter": a.no_filter, "from": a.frm, "to": a.to},
    })
    manifest_path = L / f"recover_{v}.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    if manifest.get("fingerprint") != fp:
        manifest = {"fingerprint": fp, "model": MODEL, "steps": {}}
    snapshot = L / f"recover_{v}_cues.json"
    atomic_json(snapshot, {"offset_sec": 0, "dur": sh.dur, "cues": cues})
    log = L / f"recover_{v}.log"

    def save():
        atomic_json(manifest_path, manifest, indent=1)

    def stage(name, outputs, fn):
        outputs = [Path(p) for p in outputs]
        prev = manifest["steps"].get(name, {})
        if prev.get("status") == "done" and all(p.exists() for p in outputs):
            print(f"recover: {name} already done", flush=True)
            return
        manifest["steps"][name] = {"status": "running", "outputs": [str(p) for p in outputs]}
        save()
        print(f"recover: {name} ...", flush=True)
        try:
            with open(log, "a", encoding="utf-8") as f:
                f.write(f"\n=== {name} ===\n")
                with contextlib.redirect_stdout(f):
                    fn()
        except BaseException as ex:
            manifest["steps"][name]["status"] = "interrupted"
            manifest["steps"][name]["error"] = f"{type(ex).__name__}: {ex}"
            save()
            with open(log, "a", encoding="utf-8") as f:
                f.write(traceback.format_exc())
            print(f"recover: {name} interrupted; rerun the same command to resume. Log: {log}", flush=True)
            raise
        manifest["steps"][name]["status"] = "done"
        save()
        print(f"recover: {name} done", flush=True)

    def init_gaps():
        dest = allow_gaps.default_path(sh, v)
        if sh.out != sh.w:
            dest = sh.out / dest.name
        allow_gaps.initialize(sh, dest, v)

    end_args = ["--workdir", str(sh.w), "--out", str(sh.out), "--cues", str(snapshot), "--reuse-screen"]
    if a.frm:
        end_args += ["--from", a.frm]
    if a.to:
        end_args += ["--to", a.to]

    drop_cache = C / f"recover_{v}_dropouts.json"
    retry_cache = C / f"recover_{v}_dropouts_vad.json"

    def run_drops():
        if not drops:
            if not drop_cache.exists():
                atomic_json(drop_cache, {})
            if not retry_cache.exists():
                atomic_json(retry_cache, {})
            return
        result = crops.run_crops(sh, drops, drop_cache, a.force, temps=(0.0, 0.4), quiet=True)
        empty = [(s, e) for s, e in drops
                 if not any(result.get(crops.key(s, e), {}).get(t) for t in ("T0.0", "T0.4"))]
        if empty:
            print(f"recover: {len(empty)} empty dropout crops; retry once with VAD on")
            crops.run_crops(sh, empty, retry_cache, a.force, temps=(0.0, 0.4), quiet=True, vad=True)
        elif not retry_cache.exists():
            atomic_json(retry_cache, {})

    def run_rescan():
        args = ["--workdir", str(sh.w), "--out", str(sh.out), "--ver", v,
                "--cues", str(snapshot), "--max-gap", "8", "--quiet"]
        if a.force:
            args.append("--force")
        if a.no_group:
            args.append("--no-group")
        if a.no_filter:
            args.append("--no-filter")
        rescan.main(args)

    def investigate():
        # The shared model may already be resident; endscan's VM check excludes this process.
        endscan.main(end_args + ["--investigate"] + (["--force"] if a.force else []))

    ty = L / f"recover_{v}_thankyou_audit.txt"

    def audit():
        import io
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                thankyou_audit.main(["--workdir", str(sh.w), "--cues", str(snapshot)])
        except SystemExit as ex:
            if str(ex) == "no intro cues found; use --ver or --cues":
                buf.write("thankyou-audit: no intro cues found\n")
            else:
                raise
        ty.write_text(buf.getvalue(), encoding="utf-8")
        print(buf.getvalue(), end="")

    save()
    stage("allow_gaps", [sh.out / allow_gaps.default_path(sh, v).name], init_gaps)
    # Run the small end-greeting filter before loading large-v3.
    stage("endscan_screen", [L / "endscan_hits.tsv", L / "endscan_segments.tsv"], lambda: endscan.main(end_args))
    stage("dropouts", [drop_cache, retry_cache], run_drops)
    stage("rescan", [L / f"rescan_{v}_candidates.tsv", L / f"rescan_{v}_plan.tsv"], run_rescan)
    stage("endscan_investigate", [L / "endscan_candidates.json"], investigate)
    stage("thankyou_audit", [ty], audit)

    rows = []
    seen = set()

    def add(row):
        k = tuple(str(x) for x in row[1:5])
        if k not in seen:
            seen.add(k)
            rows.append(row)

    for source, path in (("dropout", drop_cache), ("dropout_vad", retry_cache)):
        data = crops.load_cache(path)
        for s, e in drops:
            r = data.get(crops.key(s, e), {})
            for T in ("T0.0", "T0.4"):
                for seg in r.get(T, []):
                    t = seg["t"]
                    if ja_chars(t) < 2 and not any(ch.isascii() and ch.isalpha() for ch in t):
                        continue
                    cov = rescan.covered(t, cues, seg["s"], seg["e"])
                    if cov >= 0.5:
                        continue
                    other = "T0.4" if T == "T0.0" else "T0.0"
                    ov = " / ".join(x["t"] for x in r.get(other, [])
                                    if x["e"] > seg["s"] - 0.3 and x["s"] < seg["e"] + 0.3)
                    add([source, fmt(seg["s"]), fmt(seg["e"]),
                         t if T == "T0.0" else ov, t if T == "T0.4" else ov,
                         round(cov, 2), "CHECK-VOICING" if rescan.HALLU.search(t) else "",
                         f"{s:.2f}-{e:.2f}"])
    with open(L / f"rescan_{v}_candidates.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            add(["rescan", r["start"], r["end"], r["T0.0"], r["T0.4_confirm"],
                 r["coverage_by_existing"], r["flag"], r["window_why"]])
    for r in json.loads((L / "endscan_candidates.json").read_text(encoding="utf-8")):
        add(["endscan", r["start"], r["end"], r["T0.0"], r["T0.4_confirm"],
             r["coverage_by_existing"], r["flag"], r["window_why"]])
    rows.sort(key=lambda r: V.seconds(r[1]))
    combined = L / f"recover_{v}_candidates.tsv"
    write_tsv(combined, rows)
    manifest["status"] = "done"
    manifest["candidates"] = str(combined)
    save()
    print(f"DONE RECOVER: {len(rows)} candidates -> {combined} (verify each; nothing inserted)")
    shown = rows if a.limit == 0 else rows[:a.limit]
    for r in shown:
        print("\t".join(str(x) for x in (r[0], r[1], r[2], str(r[3])[:100], str(r[4])[:100])))
    if len(shown) < len(rows):
        print(f"... {len(rows)-len(shown)} more in {combined}")
    print(ty.read_text(encoding="utf-8"), end="")
    print(f"endscan: {L / 'endscan_hits.tsv'} ; checkpoint: {manifest_path}")
