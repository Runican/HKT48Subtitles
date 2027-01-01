"""endscan: cheap end-greeting screener (+ optional large-v3 investigation of deviant hits).

Why: on 250318 the blind talk-segment finder marked the closing end_greetings span (2:00:30-2:05:30) "skip",
and the user had to insert 19 lines of impromptu talk at 2:04:50-2:05:38 by hand. The end of a show is usually
just members walking the stage saying ありがとう / ありがとうございます, which is not worth subbing line by line,
but now and then there is impromptu talk in there (user, 2026-12-08).

SCREENER MODEL = FILTER ONLY. The screener runs faster-whisper base (or small) -- never large-v3 -- and its
text is used ONLY to decide whether a stretch deviates from the ありがとう wall. Screener text never reaches
cues, inserts or the ASS. Only the large-v3 investigation crops (--investigate) produce candidate JA.

Steps
  1. End span [--from .. --to]:
       --from T   explicit start.
       otherwise  the start of the finder end-greeting span (segment_finder/candidates*.json: type/slug
                  end_greetings or sendoff) that lies after the last talk segment of segments_def.json before
                  it; else the end of that last talk segment ("the end of the last talk segment, or the last song").
       end        --to T, else the audio end.
     Translate segments inside the span (e.g. a trailing outro) are kept in the scan but tagged in_talk_segment,
     because they are already transcribed by the normal passes.
  2. Screener: faster-whisper base, ja, beam 1, in fixed 20 s chunks (30 s swallowed the 2:04:50 talk start in
     a "Thank you" loop; 15 s returned empty output for the whole talk; 20 s heard it). VAD is OFF by default: on 250318 the
     Silero VAD dropped the soft impromptu talk in the ありがとう wall (whole-span VAD-on missed 2:04:50-2:05:20
     entirely). --vad turns it on. CPU (no GPU on this VM).
  3. Normalize each screener segment: NFKC, katakana->hiragana, drop punctuation / prolonged marks and Latin
     "thank you", then repeatedly remove ありがとう / ありがとうございます / ありがとうございました / ございます /
     ございました / 拍手 and fillers (えー, あー, はい, はーい, せーの, うん, ねー ...), including base mishearings of
     ありがとう (ありがお, ありがどう, ありがとございます ...). Deviant if the leftover has >= --min-kana (4) JA
     characters, or >= --min-latin (2) Latin words. (--min-words N optionally counts leftover bunsetsu-like
     chunks, split at particles, instead of the Latin-word test; off by default.)
     Deviant segments within --merge-gap (5 s) are merged into one hit; each hit is padded by --pad (10 s),
     clipped to the span.
  4. Output logs/endscan_hits.tsv (hit_start, hit_end = padded; deviant_start, deviant_end = screener segments;
     screener_text, leftover, ...), logs/endscan_segments.tsv (every screener segment + leftover),
     logs/endscan_screen.json (raw screener output, resumable per chunk).
  5. --investigate: `subs vmcheck` first; if the VM is busy, stop and report (exit 3). Never use a smaller model
     for this step. Otherwise run the normal large-v3 VAD-off crops path (crops.run_crops, T0.0 + T0.4) on every
     padded hit and write logs/endscan_candidates.json: a list of candidate JA cues with the rescan candidate
     columns (start, end, T0.0, T0.4_confirm, coverage_by_existing, flag, window_why) plus start_sec/end_sec so
     verified lines can be copied into inserts.tsv (start end name JA) for `subs ja-cues` / `subs build`.
"""
from __future__ import annotations
import argparse, glob, json, re, sys, time, unicodedata
from pathlib import Path
from .common import Show, fmt, tm, ja_chars

SCREENER_MODELS = ("base", "small")   # filter only; never used for cue text
END_TYPES = ("end_greetings", "sendoff")

# --- normalizer -------------------------------------------------------------------------------------------
# ありがとう(+ございます/ございました) and base mishearings of it (ありがお, ありがどう, ありあと, ありがとございます ...).
# Deliberately NOT matched: あいかた / あいかと / あいこと = 相方 ("partner"), which was the topic of the 250318 end talk.
_ARI = r"(?:ありがとう|ありがと|ありがお|ありがどう|ありあと|ありがーと)"
_GOZ = r"(?:[ごこ]ざ[いい]?ま(?:す|した|し)|[ごこ]ざます)?"
GREETING_PATTERNS = [
    _ARI + _GOZ,
    r"[ごこ]ざ[いい]?ま(?:す|した|し)",
    r"有(?:り)?難う(?:御座い?ま(?:す|した))?",
    r"拍手", r"はくしゅ", r"ぱちぱち",
    r"thank\s*you(?:\s*very\s*much)?", r"thanks",
]
FILLER_PATTERNS = [
    r"せ[ーえ]の",
    r"えーと", r"えっと", r"えー+",
    r"あー+",
    r"はーい", r"はあい", r"はい",
]
_GREET = [re.compile(p) for p in GREETING_PATTERNS]
_FILL = [re.compile(p) for p in FILLER_PATTERNS]
# prolonged-sound marks (ー 〜) are kept until after greeting/filler removal, so ありがとー / えー / せーの still match
_PUNCT = re.compile(r"[、。，．,\.!?！？…‥・:：;；\-—–♪\[\]【】「」『』（）()\"'“”‘’/\\|*<>＜＞]+")
_MUSIC = re.compile(r"[\[【\(（]?\s*(音楽|music)\s*[\]】\)）]?", re.I)


def kata2hira(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in s)


def normalize(text: str) -> str:
    """Lower-case, NFKC, katakana->hiragana, no punctuation/prolonged marks/music tags."""
    s = unicodedata.normalize("NFKC", text or "")
    s = kata2hira(s).lower()
    s = _MUSIC.sub("", s)
    return _PUNCT.sub("", s)


def leftover_spaced(text: str) -> str:
    """Leftover with word spaces kept (for counting Latin words)."""
    s = normalize(text)
    prev = None
    while prev != s:
        prev = s
        for p in _GREET + _FILL:
            s = p.sub(" ", s)
    return s


def leftover(text: str) -> str:
    """What remains after removing greetings and fillers (repeat until stable)."""
    return re.sub(r"[\sー〜～]+", "", leftover_spaced(text))


def counts(lo: str, lo_spaced: str | None = None):
    ja = ja_chars(lo)
    lat = len(re.findall(r"[a-z]+", lo_spaced if lo_spaced is not None else lo))
    chunks = len([c for c in re.split(r"[はがをにでとへもやのねよかな]", lo) if c])
    return ja, lat, chunks


def is_deviant(text: str, min_kana=4, min_latin=2, min_words=0):
    lo = leftover(text)
    ja, lat, chunks = counts(lo, leftover_spaced(text))
    dev = ja >= min_kana or (min_latin > 0 and lat >= min_latin) or (min_words > 0 and chunks > min_words)
    return dev, lo, ja, lat, chunks


# --- end span ---------------------------------------------------------------------------------------------
def finder_segments(w: Path):
    out = []
    for fn in sorted(glob.glob(str(w / "segment_finder" / "candidates*.json"))):
        try:
            j = json.loads(Path(fn).read_text())
        except Exception:
            continue
        S = j.get("segments", []) if isinstance(j, dict) else j
        for s in S if isinstance(S, list) else []:
            if isinstance(s, dict) and isinstance(s.get("start"), (int, float)) and isinstance(s.get("end"), (int, float)):
                out.append(dict(s, _file=Path(fn).name))
    return out


def audio_path(sh: Show) -> Path:
    if sh.audio.exists():
        return sh.audio
    wavs = sorted((sh.w / "source").glob("*.wav")) if (sh.w / "source").is_dir() else []
    if len(wavs) == 1:
        return wavs[0]
    raise SystemExit(f"audio not found: {sh.audio} (nor a single source/*.wav)")


def audio_dur(p: Path) -> float:
    import soundfile as sf
    i = sf.info(str(p))
    return i.frames / i.samplerate


def end_span(sh: Show, dur: float, frm=None, to=None):
    """Return (start, end, how).

    Start = --from, else the start of the finder end-greeting span (end_greetings/sendoff in the second half of
    the show), else the end of the last talk segment in segments_def.json that ends before the audio end (a
    trailing outro that runs to the end is skipped, so the greeting gap before it is included).
    End = --to, else the audio end.
    """
    end = tm(to) if to else dur
    talk = sorted(sh.segments, key=lambda x: x[1])
    if frm:
        return tm(frm), end, "override --from"
    egs = [s for s in finder_segments(sh.w)
           if (str(s.get("type", "")).lower() in END_TYPES or str(s.get("slug", "")).lower() in END_TYPES)
           and s["start"] >= 0.5 * dur]
    if egs:
        eg = min(egs, key=lambda s: s["start"])
        before = [t for t in talk if t[2] <= eg["start"] + 1.0]
        how = f"finder {eg.get('type')}/{eg.get('slug')} start ({eg['_file']}, translate={eg.get('translate')})"
        if before:
            how += f"; last talk segment before it: {before[-1][0]} ends {fmt(before[-1][2])}"
        return float(eg["start"]), end, how
    body = [t for t in talk if t[2] < dur - 15]
    if body:
        return body[-1][2], end, f"end of last talk segment {body[-1][0]} (segments_def; no finder end_greetings)"
    return max(0.0, dur - 600), end, "fallback: last 10 min (no finder end_greetings, no segments_def)"


def skip_end_spans(sh: Show, dur: float):
    """Finder end-greeting spans marked skip (translate false) in the tail of the show."""
    return [s for s in finder_segments(sh.w)
            if (str(s.get("type", "")).lower() in END_TYPES or str(s.get("slug", "")).lower() in END_TYPES)
            and s.get("translate") is False and s["start"] >= 0.5 * dur]


def gate_warning(sh: Show):
    """Warning text if a finder 'skip' end-greeting span exists but endscan has not been run; else None."""
    try:
        dur = float(sh.get("dur") or 0)
    except Exception:
        dur = 0
    skips = skip_end_spans(sh, dur) if dur else []
    if not skips:
        return None
    log = sh.w / "logs" / "endscan_hits.tsv"
    if log.exists():
        return None
    spans = ", ".join(f"{fmt(float(s['start']))}-{fmt(float(s['end']))}" for s in skips)
    return (f"WARNING endscan: finder skip end-greeting span {spans} has no logs/endscan_hits.tsv -> run "
            f"`subs endscan` (cheap base screener, filter only) and investigate deviant hits (250318: 19 user inserts at 2:04:50-2:05:38)")


# --- screener ---------------------------------------------------------------------------------------------
def screen(audio: Path, a0: float, a1: float, model="base", chunk=30.0, vad=False, cache: Path | None = None,
           threads=8):
    assert model in SCREENER_MODELS, f"screener model must be one of {SCREENER_MODELS} (filter only)"
    done = json.loads(cache.read_text()) if cache and cache.exists() else {}
    key_cfg = dict(model=model, chunk=chunk, vad=vad, a0=round(a0, 2), a1=round(a1, 2))
    if done.get("config") != key_cfg:
        done = {"config": key_cfg, "chunks": {}}
    starts = []
    t = a0
    while t < a1 - 0.5:
        starts.append(round(t, 2)); t += chunk
    todo = [s for s in starts if f"{s:.2f}" not in done["chunks"]]
    t_start = time.time()
    if todo:
        import soundfile as sf
        from faster_whisper import WhisperModel
        sr = sf.info(str(audio)).samplerate
        x, sr = sf.read(str(audio), dtype="float32", start=int(a0 * sr), stop=int(a1 * sr) + 1)
        xoff = int(a0 * sr) / sr
        m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=threads)
        for s in todo:
            e = min(s + chunk, a1)
            kw = dict(language="ja", beam_size=1, condition_on_previous_text=False, vad_filter=vad)
            if vad:
                kw["vad_parameters"] = dict(min_silence_duration_ms=400)
            it, _ = m.transcribe(x[int((s - xoff) * sr):int((e - xoff) * sr)], **kw)
            segs = [dict(s=round(g.start + s, 2), e=round(g.end + s, 2), t=g.text.strip(),
                         nsp=round(g.no_speech_prob, 2), lp=round(g.avg_logprob, 2)) for g in it]
            done["chunks"][f"{s:.2f}"] = segs
            if cache:
                cache.write_text(json.dumps(done, ensure_ascii=False))
            print(f"  screener chunk {fmt(s)}-{fmt(e)}: {len(segs)} segments", flush=True)
    segs = [g for s in starts for g in done["chunks"].get(f"{s:.2f}", [])]
    segs.sort(key=lambda g: (g["s"], g["e"]))
    return segs, time.time() - t_start, len(todo)


def window_groups(hits, max_len=20.0):
    """Union of overlapping padded hit windows (for the investigation crops); split unions longer than max_len.

    max_len 20 s: on 250318 large-v3 crops of 60 s (and T0.0 of a 20 s crop) over the end talk collapsed into a
    loop of 有難う御座いました; the T0.4 pass of the 20 s crops heard the partner talk. Always read both temps.
    """
    G = []
    for h in sorted(hits, key=lambda h: h["start"]):
        if G and h["start"] <= G[-1][1]:
            G[-1][1] = max(G[-1][1], h["end"])
        else:
            G.append([h["start"], h["end"]])
    out = []
    for a, b in G:
        while b - a > max_len + 1e-6:
            out.append((round(a, 2), round(a + max_len, 2))); a += max_len
        out.append((round(a, 2), round(b, 2)))
    return out


def hits_from_segments(segs, span, talk, merge_gap=5.0, pad=10.0, min_kana=4, min_latin=2, min_words=0):
    a0, a1 = span
    rows = []
    for g in segs:
        if g["e"] <= a0 or g["s"] >= a1:
            continue
        dev, lo, ja, lat, ch = is_deviant(g["t"], min_kana, min_latin, min_words)
        rows.append(dict(g, leftover=lo, ja=ja, lat=lat, chunks=ch, deviant=dev))
    dev = [r for r in rows if r["deviant"]]
    hits = []
    for r in dev:
        if hits and r["s"] - hits[-1]["dev_end"] <= merge_gap:
            h = hits[-1]
            h["dev_end"] = max(h["dev_end"], r["e"]); h["segs"].append(r)
        else:
            hits.append(dict(dev_start=r["s"], dev_end=r["e"], segs=[r]))
    for h in hits:
        h["start"] = max(a0, h["dev_start"] - pad)
        h["end"] = min(a1, h["dev_end"] + pad)
        inside = [n for n, s, e in talk if s < h["dev_end"] and e > h["dev_start"]]
        h["in_talk_segment"] = ",".join(inside)
    # Padded hits are NOT merged: padding is only investigation context. Each hit keeps its own deviant core,
    # and overlapping padded windows share one large-v3 crop through window_groups().
    merged = hits
    return rows, merged


# --- main -------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs endscan", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default="."); ap.add_argument("--out", help="write logs here instead of the workdir")
    ap.add_argument("--from", dest="frm", help="end-span start HH:MM:SS (override)")
    ap.add_argument("--to", help="end-span end HH:MM:SS (default: audio end)")
    ap.add_argument("--span-only", action="store_true", help="print the end span and exit (no model)")
    ap.add_argument("--screener-model", choices=SCREENER_MODELS, default="base",
                    help="FILTER ONLY: cheap model used to spot deviations from the arigatou wall; its text never reaches cues/ASS")
    ap.add_argument("--chunk", type=float, default=20.0, help="screener chunk length s (fixed chunks stop whole-span ballooning)")
    ap.add_argument("--vad", action="store_true", help="screener VAD on (default off: VAD dropped soft end-greeting talk on 250318)")
    ap.add_argument("--min-kana", type=int, default=4, help="deviant if leftover JA characters >= this")
    ap.add_argument("--min-latin", type=int, default=2, help="deviant if leftover Latin words >= this (0 = off)")
    ap.add_argument("--min-words", type=int, default=0, help="optional: deviant if leftover bunsetsu-like chunks > this (0 = off)")
    ap.add_argument("--merge-gap", type=float, default=5.0, help="merge deviant segments separated by <= this many s")
    ap.add_argument("--pad", type=float, default=10.0, help="pad each hit by +- this many s")
    ap.add_argument("--cues", help="cue JSON of the current version (marks hits already covered by cues)")
    ap.add_argument("--investigate", action="store_true", help="large-v3 VAD-off crops (T0.0+T0.4) on each padded hit -> logs/endscan_candidates.json")
    ap.add_argument("--force", action="store_true", help="skip the VM-busy refusal for --investigate (only if the load is your own)")
    ap.add_argument("--reuse-screen", action="store_true", help="reuse logs/endscan_screen.json chunks if config matches")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out)
    audio = audio_path(sh)
    dur = audio_dur(audio)
    s0, s1, how = end_span(sh, dur, a.frm, a.to)
    talk = sorted(sh.segments, key=lambda x: x[1])
    inside = [(n, s, e) for n, s, e in talk if s < s1 and e > s0]
    print(f"end span {fmt(s0)}-{fmt(s1)} ({(s1 - s0) / 60:.1f} min) <- {how}")
    for n, s, e in inside:
        print(f"  translate segment inside span: {n} {fmt(s)}-{fmt(e)} (already transcribed by the normal passes)")
    if a.span_only:
        return
    cache = sh.out / "logs" / "endscan_screen.json"
    if not a.reuse_screen and cache.exists():
        cache.unlink()
    segs, dt, n_todo = screen(audio, s0, s1, a.screener_model, a.chunk, a.vad, cache)
    rows, hits = hits_from_segments(segs, (s0, s1), talk, a.merge_gap, a.pad, a.min_kana, a.min_latin, a.min_words)
    cues = []
    if a.cues:
        cues = json.loads(Path(a.cues).read_text())["cues"]
    sf_ = sh.out / "logs" / "endscan_segments.tsv"
    with open(sf_, "w", encoding="utf-8") as f:
        f.write("start\tend\tnsp\tdeviant\tleftover\tleftover_ja_chars\tleftover_latin_words\tscreener_text\n")
        for r in rows:
            f.write(f"{fmt(r['s'])}\t{fmt(r['e'])}\t{r['nsp']}\t{'DEV' if r['deviant'] else ''}\t{r['leftover']}\t{r['ja']}\t{r['lat']}\t{r['t']}\n")
    hf = sh.out / "logs" / "endscan_hits.tsv"
    with open(hf, "w", encoding="utf-8") as f:
        f.write("hit_start\thit_end\tdeviant_start\tdeviant_end\tn_deviant_segments\tin_talk_segment\tscreener_text\tleftover\n")
        for h in hits:
            txt = " / ".join(r["t"] for r in h["segs"])
            lo = " / ".join(r["leftover"] for r in h["segs"])
            f.write(f"{fmt(h['start'])}\t{fmt(h['end'])}\t{fmt(h['dev_start'])}\t{fmt(h['dev_end'])}\t{len(h['segs'])}\t"
                    f"{h['in_talk_segment']}\t{txt}\t{lo}\n")
    n_dev = sum(r["deviant"] for r in rows)
    print(f"screener {a.screener_model} (FILTER ONLY, never cue text): {len(rows)} segments in span, {n_dev} deviant, "
          f"{len(hits)} hits after merge/pad; {dt:.0f}s for {n_todo} new chunks -> {hf}")
    for h in hits:
        print(f"  HIT {fmt(h['start'])}-{fmt(h['end'])} (deviant {fmt(h['dev_start'])}-{fmt(h['dev_end'])})"
              f"{' [in ' + h['in_talk_segment'] + ']' if h['in_talk_segment'] else ''}: "
              + " / ".join(r["t"] for r in h["segs"])[:120])
    if not a.investigate:
        return
    from . import vmcheck
    if not vmcheck.check() and not a.force:
        print("endscan --investigate: VM BUSY -> paused. Investigation needs large-v3; never use a smaller model for it. "
              "Recheck with `subs vmcheck` on a timed wait.", flush=True)
        sys.exit(3)
    from .crops import run_crops
    wins = window_groups(hits)
    print(f"investigate: {len(hits)} hits -> {len(wins)} large-v3 crop windows "
          + ", ".join(f"{fmt(a)}-{fmt(b)}" for a, b in wins), flush=True)
    cp = sh.out / "crops" / "endscan.json"; cp.parent.mkdir(exist_ok=True)
    res = run_crops(sh, wins, cp, False, temps=(0.0, 0.4)) if wins else {}
    from .rescan import covered, HALLU
    cands = []
    for s, e in wins:
        r = res.get(f"{s:.2f}-{e:.2f}", {})
        t4 = r.get("T0.4", [])
        hs = [h for h in hits if h["end"] > s and h["start"] < e]
        inside = ",".join(sorted(set(n for h in hs for n in h["in_talk_segment"].split(",") if n)))
        # candidates from BOTH temps: dedupe identical (start, end, text); a T0.4-only line is still a candidate
        pool = []
        for T in ("T0.0", "T0.4"):
            for seg in r.get(T, []):
                pool.append((T, seg))
        seen = set()
        for T, seg in sorted(pool, key=lambda x: (x[1]["s"], x[1]["e"], x[0])):
            t = seg["t"]
            k = (round(seg["s"], 1), round(seg["e"], 1), t)
            if k in seen:
                continue
            seen.add(k)
            if ja_chars(t) < 2 and not re.search(r"[A-Za-z]", t):
                continue
            cov = covered(t, cues, seg["s"], seg["e"]) if cues else 0.0
            other = "T0.4" if T == "T0.0" else "T0.0"
            ov = [x["t"] for x in r.get(other, []) if x["e"] > seg["s"] - 0.3 and x["s"] < seg["e"] + 0.3 and x is not seg]
            dev, lo, *_ = is_deviant(t, a.min_kana, a.min_latin, a.min_words)
            dev_o = any(is_deviant(x, a.min_kana, a.min_latin, a.min_words)[0] for x in ov)
            cands.append({
                "start": fmt(seg["s"]), "end": fmt(seg["e"]), "start_sec": seg["s"], "end_sec": seg["e"],
                "T0.0": t if T == "T0.0" else " / ".join(ov),
                "T0.4_confirm": " / ".join(ov) if T == "T0.0" else t,
                "temp": T, "coverage_by_existing": round(cov, 2),
                "flag": "CHECK-VOICING" if HALLU.search(t) else "",
                "window_why": f"endscan_hit {fmt(s)}-{fmt(e)}" + (f" in_{inside}" if inside else ""),
                "greeting_only": not (dev or dev_o), "leftover": lo, "nsp": seg.get("nsp"),
            })
    cf = sh.out / "logs" / "endscan_candidates.json"
    cf.write_text(json.dumps(cands, ensure_ascii=False, indent=1))
    print(f"endscan investigate: {len(cands)} large-v3 candidate JA cues ({sum(not c['greeting_only'] for c in cands)} not greeting-only) "
          f"-> {cf} (verify each; nothing inserted)")


if __name__ == "__main__":
    main()
