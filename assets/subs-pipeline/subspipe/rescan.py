"""rescan (TRIAL, approved 2026-12-07): show-wide missed-line rescan.

Why: on 250320 most user-inserted lines were short replies/calls in gaps < 3 s (the classic gap re-ASR
only opens gaps >= 3 s) or sat inside a 'ballooned' cue (Whisper pinned one early word and stretched the
segment over a burst, leaving a multi-second hole in the word list). Tight VAD-off crops recovered 9 of 11.
Plan (no model):
  A. inter-cue gaps 0.35-3.0 s inside talk segments
  B. word holes >= 0.7 s inside a cue or an ASR segment (ballooned), and sparse cues (>= 3 s, < 2 JA chars/s)
  windows padded 0.3 s, merged up to 6 s, clipped to talk segments.
  250320 v03: 450 windows / 16.8 min of audio; the windows cover 19 of the 25 user-inserted speech lines
  (the 6 outside were mostly recuts/splits of words already in a cue). Recovery rate itself is untested.
Run: large-v3 VAD-off T0.0 screen of every window; crop text not already covered by the overlapping
cues' JA becomes a candidate and gets a T0.4 confirm crop. Output (review-only, nothing is inserted):
  logs/rescan_<ver>_plan.tsv, crops/rescan_<ver>.json, logs/rescan_<ver>_candidates.tsv
Candidates are pre-filtered by default (silence, adjacent duplicates, pure crowd noise) before the
T0.4 confirm crops; --no-filter / --raw emits the unfiltered list.
Then: verify each candidate (both temps / voicing.py / ear), add real lines as inserts, keep short
fast-turn fragments (do not drop them as noise), stack overlaps, and hand new JA lines to Diarizer.
Long job (~2-4 s CPU per window): run as a background helper; vmcheck runs first.
"""
from __future__ import annotations
import argparse, difflib, json, re
from pathlib import Path
from .common import Show, fmt, ja_chars
from .crops import run_crops, load_cache, group_windows

HALLU = re.compile(r"ご視聴|ありがとうございました$|チャンネル登録|字幕")


def plan(sh, cues, min_gap=0.35, max_gap=3.0, hole=0.7, pad=0.3, merge_to=6.0):
    words = sh.words(); W = []
    segs = sh.segments
    inseg = lambda t: next(((n, a, b) for n, a, b in segs if a <= t < b), None)
    cs = sorted([c for c in cues if c.get("seg") != "encore_movie_caption"], key=lambda c: c["start"])
    for p, q in zip(cs, cs[1:]):
        g = q["start"] - p["end"]
        if min_gap <= g < max_gap and inseg(p["end"]) and inseg(p["end"]) == inseg(q["start"]):
            W.append((p["end"] - pad, q["start"] + pad, f"gap{g:.1f}"))
    for c in cs:
        ww = sorted([w for w in words if w["e"] > c["start"] - 0.08 and w["s"] < c["end"] + 0.08], key=lambda w: w["s"])
        for x, y in zip(ww, ww[1:]):
            if y["s"] - x["e"] >= hole:
                W.append((x["e"] - pad, y["s"] + pad, f"cuehole{y['s'] - x['e']:.1f}"))
        d = c["end"] - c["start"]
        if d >= 3 and ja_chars(c.get("text_ja")) / d < 2:
            W.append((c["start"], c["end"], "sparse"))
    by = {}
    for w in words: by.setdefault((w["seg"], w["sid"]), []).append(w)
    for ww in by.values():
        for x, y in zip(ww, ww[1:]):
            if y["s"] - x["e"] >= hole:
                W.append((x["e"] - pad, y["s"] + pad, f"asrhole{y['s'] - x['e']:.1f}"))
    from .stretched import recovery_windows
    for a, b in recovery_windows(sh):
        W.append((a - pad, b + pad, "stretched"))
    W = [(max(a, s), min(b, e), why) for a, b, why in W for n, s, e in segs if a < e and b > s]
    W.sort(); M = []
    for a, b, why in W:
        if M and a <= M[-1][1] and max(b, M[-1][1]) - M[-1][0] <= merge_to:
            M[-1] = (M[-1][0], max(b, M[-1][1]), M[-1][2] + "+" + why)
        else:
            M.append((a, b, why))
    out = []
    for a, b, why in M:  # split anything still longer than merge_to
        while b - a > merge_to + 1e-6:
            out.append((a, a + merge_to, why)); a += merge_to - 0.5
        out.append((a, b, why))
    return [(round(a, 2), round(b, 2), w) for a, b, w in out if b - a >= 0.4]


def covered(text, cues, s, e):
    near = "".join(c.get("text_ja", "") for c in cues if c["end"] > s - 0.5 and c["start"] < e + 0.5)
    t = re.sub(r"[\s、。!?！？…ー〜]", "", text)
    if not t: return 1.0
    m = difflib.SequenceMatcher(None, t, near).get_matching_blocks()
    return sum(x.size for x in m) / len(t)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs rescan", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default="."); ap.add_argument("--out")
    ap.add_argument("--ver", required=True, help="version whose versions/<ver>_cues.json is the current cue list")
    ap.add_argument("--cues", help="explicit cue JSON instead (e.g. stitched cues before the first ASS)")
    ap.add_argument("--from-ja", action="store_true",
                    help="no ASS yet: stitch segments/<seg>/cues_ja.json (post-asr output) into the cue list; --ver is just a label (e.g. ja0)")
    ap.add_argument("--plan-only", action="store_true"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--max-gap", type=float, default=3.0); ap.add_argument("--hole", type=float, default=0.7)
    ap.add_argument("--no-filter", "--raw", dest="no_filter", action="store_true",
                    help="disable the default candidate pre-filter and emit every candidate")
    ap.add_argument("--silence-db", type=float, default=-50.0,
                    help="drop candidates whose every 100 ms audio frame is below this RMS dBFS (default -50)")
    ap.add_argument("--no-group", action="store_true",
                    help="transcribe each window separately instead of grouping nearby windows within a talk segment")
    ap.add_argument("--quiet", action="store_true", help="print periodic progress instead of every crop")
    ap.add_argument("--include-long-gaps", action="store_true",
                    help="also rescan inter-cue gaps of 3 s or more inside talk segments")
    ap.add_argument("--cached-only", action="store_true",
                    help="reuse existing rescan crops only; fail instead of running ASR for missing crops")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out)
    if a.from_ja:
        cues = []
        for n, off, _ in sh.segments:
            p = sh.w / "segments" / n / "cues_ja.json"
            if p.exists():
                cues += [dict(c, start=c["start"] + off, end=c["end"] + off, seg=n) for c in json.loads(p.read_text())["cues"]]
        cues.sort(key=lambda c: (c["start"], c["end"]))
    else:
        cues = json.loads((Path(a.cues) if a.cues else sh.ver_in(a.ver, "_cues.json")).read_text())["cues"]
    P = plan(sh, cues, max_gap=float("inf") if a.include_long_gaps else a.max_gap, hole=a.hole)
    pf = sh.out / "logs" / f"rescan_{a.ver}_plan.tsv"
    with open(pf, "w") as f:
        f.write("start\tend\tlen\twhy\n")
        for s, e, w in P: f.write(f"{fmt(s)}\t{fmt(e)}\t{e - s:.2f}\t{w}\n")
    if not a.no_group:
        print(f"rescan grouping: {len(P)} windows -> {len(group_windows([(s, e) for s, e, _ in P], sh.segments))} contiguous groups")
    tot = sum(e - s for s, e, _ in P)
    print(f"rescan plan: {len(P)} windows, {tot / 60:.1f} min of audio -> {pf}")
    if a.plan_only: return
    cp = sh.out / "crops" / f"rescan_{a.ver}.json"; cp.parent.mkdir(exist_ok=True)

    def crops(windows, dest, **kw):
        if not a.cached_only:
            return run_crops(sh, windows, dest, a.force, grouped=not a.no_group, quiet=a.quiet, **kw)
        # Read-only cache lookup: output dir first, then the show's own cache.
        cache = {}
        for src in (sh.w / "crops" / dest.name, dest):
            if src.exists() or src.with_suffix(".jsonl").exists():
                cache.update(load_cache(src))
        missing = [f"{x:.2f}-{y:.2f}" for x, y in windows if f"{x:.2f}-{y:.2f}" not in cache]
        if missing:
            raise SystemExit(f"--cached-only: {len(missing)} crops missing from {dest.name} (first: {missing[0]}); no ASR run")
        print(f"crops: 0 to run, {len(windows)} cached -> {dest.name}")
        return cache

    screen = crops([(s, e) for s, e, _ in P], cp, temps=(0.0,))
    cand = []
    for s, e, why in P:
        for seg in screen.get(f"{s:.2f}-{e:.2f}", {}).get("T0.0", []):
            t = seg["t"]
            if ja_chars(t) < 2 or seg.get("nsp", 0) > 0.8: continue
            cov = covered(t, cues, seg["s"], seg["e"])
            if cov < 0.5:
                cand.append((seg["s"], seg["e"], t, round(cov, 2), "CHECK-VOICING" if HALLU.search(t) else "", why))
    if not a.no_filter:
        from .rescan_filter import filter_candidates, summary
        total = len(cand)
        cand, stats, dropped = filter_candidates(sh, cand, cues, threshold=a.silence_db)
        print(summary(len(cand), total, stats))
        df = sh.out / "logs" / f"rescan_{a.ver}_filtered.tsv"
        with open(df, "w", encoding="utf-8") as f:
            f.write("start\tend\tT0.0\tcoverage_by_existing\tflag\twindow_why\tdrop_reason\n")
            for (s, e, t, cov, fl, why), reason in dropped:
                f.write(f"{fmt(s)}\t{fmt(e)}\t{t}\t{cov}\t{fl}\t{why}\t{reason}\n")
    else:
        # Clear any stale filtered log beside an unfiltered candidate list.
        df = sh.out / "logs" / f"rescan_{a.ver}_filtered.tsv"
        if df.exists():
            df.write_text("start\tend\tT0.0\tcoverage_by_existing\tflag\twindow_why\tdrop_reason\n", encoding="utf-8")
    conf = crops([(round(max(0, c[0] - 0.4), 2), round(c[1] + 0.4, 2)) for c in cand],
                 sh.out / "crops" / f"rescan_{a.ver}_confirm.json") if cand else {}
    cf = sh.out / "logs" / f"rescan_{a.ver}_candidates.tsv"
    with open(cf, "w") as f:
        f.write("start\tend\tT0.0\tT0.4_confirm\tcoverage_by_existing\tflag\twindow_why\n")
        for s, e, t, cov, fl, why in cand:
            k = f"{round(max(0, s - 0.4), 2):.2f}-{round(e + 0.4, 2):.2f}"
            t4 = " / ".join(x["t"] for x in conf.get(k, {}).get("T0.4", []))
            f.write(f"{fmt(s)}\t{fmt(e)}\t{t}\t{t4}\t{cov}\t{fl}\t{why}\n")
    print(f"rescan: {len(cand)} candidates -> {cf} (verify each; nothing inserted)")
