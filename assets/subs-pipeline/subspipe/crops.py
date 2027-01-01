"""crops: tight-window re-ASR with large-v3, VAD OFF, temperatures 0.0 and 0.4, word timestamps.

The standard evidence step for a suspect line: cut mid-phrase, stub, soft under cheers, user-timed insert,
crosstalk, or a missed-line candidate. Never turn VAD off for the whole show; crop instead.
  subs crops 1234.5-1238.0 2210-2214.2 [--file windows.txt] [-o crops/name.json]
Windows are seconds on the original timeline (a-b), one per arg or per line in --file.
Output JSON {"a-b": {"T0.0": [...], "T0.4": [...]}} is resumable, with a per-window .jsonl checkpoint.
Both temps agreeing = strong; disagreeing = doubt list / user ear. A crop that 'hears' a stock phrase on pure
cheer is a hallucination: check voicing (python3 /workspace/scripts/voicing.py <segdir> a-b) before inserting.
"""
import argparse, fcntl, json
from pathlib import Path
from .common import Show, MODEL
from .checkpoint import atomic_json, append_journal, journal_path, read_journal
from . import vmcheck

_MODELS = {}


def key(a, b):
    return f"{a:.2f}-{b:.2f}"


def load_cache(path):
    path = Path(path)
    out = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for rec in read_journal(journal_path(path)):
        out[rec["window"]] = rec["result"]
    return out


def get_model(force=False):
    if MODEL not in _MODELS:
        vmcheck.guard(force)
        from faster_whisper import WhisperModel
        _MODELS[MODEL] = WhisperModel(MODEL, device="cpu", compute_type="int16", cpu_threads=8)
    return _MODELS[MODEL]


def group_windows(windows, segments=None, max_len=28.0, max_gap=12.0):
    """Group nearby windows into contiguous spans <= max_len, never across talk-segment boundaries."""
    def owner(a, b):
        if segments is None:
            return None
        for i, (_, s, e) in enumerate(segments):
            if s - 0.02 <= a and b <= e + 0.02:
                return i
        # Confirmation crops pad candidates by 0.4 s and may slightly cross a segment edge.
        overlaps = [(min(b, e) - max(a, s), i) for i, (_, s, e) in enumerate(segments)]
        if overlaps:
            ov, i = max(overlaps)
            _, s, e = segments[i]
            if ov > 0 and a >= s - 0.42 and b <= e + 0.42:
                return i
        return ("outside", a, b)

    groups = []
    for a, b in sorted(set((float(a), float(b)) for a, b in windows)):
        own = owner(a, b)
        if groups:
            g = groups[-1]
            if (g["owner"] == own and a - g["end"] <= max_gap
                    and max(b, g["end"]) - g["start"] <= max_len + 1e-6):
                g["end"] = max(b, g["end"])
                g["windows"].append((a, b))
                continue
        groups.append({"start": a, "end": b, "owner": own, "windows": [(a, b)]})
    return groups


def transcribe(m, sf_audio, a, b, T, vad=False):
    sr = sf_audio.samplerate
    start, stop = int(a * sr), int(b * sr)
    sf_audio.seek(start)
    x = sf_audio.read(max(0, stop - start), dtype="float32")
    it, _ = m.transcribe(x, language="ja", vad_filter=vad, beam_size=5, temperature=T,
                         word_timestamps=True, condition_on_previous_text=False)
    return [{"s": round(s.start + a, 2), "e": round(s.end + a, 2), "t": s.text.strip(),
             "nsp": round(s.no_speech_prob, 2),
             "w": [[round(w.start + a, 2), round(w.end + a, 2), w.word, round(w.probability, 2)]
                   for w in (s.words or [])]}
            for s in it]


def split_group(result, a, b):
    """Map a grouped transcription back to one original window, retaining wordless segments."""
    out = {}
    for T, segments in result.items():
        arr = []
        for s in segments:
            words = [w for w in s.get("w", []) if a - 0.03 <= (w[0] + w[1]) / 2 <= b + 0.03]
            if words:
                arr.append({"s": max(a, words[0][0]), "e": min(b, words[-1][1]),
                            "t": "".join(w[2] for w in words).strip(), "nsp": s["nsp"], "w": words})
            elif not s.get("w") and s.get("t") and s["s"] < b and s["e"] > a:
                arr.append(dict(s, s=max(a, s["s"]), e=min(b, s["e"])))
        out[T] = arr
    return out


def run_crops(sh, windows, outp, force=False, temps=(0.0, 0.4), grouped=False, quiet=False, vad=False):
    outp = Path(outp)
    windows = list(windows)
    out = load_cache(outp)
    if not any(key(a, b) not in out for a, b in windows):
        print(f"crops: 0 to run, {len(windows)} cached -> {outp}", flush=True)
        if out and (not outp.exists() or json.loads(outp.read_text(encoding="utf-8")) != out):
            atomic_json(outp, out)
        return out
    outp.parent.mkdir(parents=True, exist_ok=True)
    lock_path = outp.with_suffix(outp.suffix + ".lock")
    with open(lock_path, "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f"crops: another process is writing {outp}")
        try:
            return _run_locked(sh, windows, outp, force, temps, grouped, quiet, vad)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def _run_locked(sh, windows, outp, force, temps, grouped, quiet, vad=False):
    out = load_cache(outp)
    todo, seen = [], set()
    for a, b in windows:
        k = key(a, b)
        if k not in out and k not in seen:
            todo.append((a, b))
            seen.add(k)
    cached = sum(key(a, b) in out for a, b in windows)
    print(f"crops: {len(todo)} to run, {cached} cached -> {outp}", flush=True)
    if not todo:
        return out
    m = get_model(force)
    import soundfile as sf
    if grouped:
        groups = group_windows(todo, sh.segments)
        print(f"crops: {len(todo)} windows -> {len(groups)} contiguous groups", flush=True)
    else:
        groups = [{"start": a, "end": b, "windows": [(a, b)]} for a, b in todo]
    jp = journal_path(outp)
    done = 0
    with sf.SoundFile(str(sh.audio)) as audio:
        for gi, g in enumerate(groups, 1):
            ga, gb = g["start"], g["end"]
            r = {f"T{T}": transcribe(m, audio, ga, gb, T, vad=vad) for T in temps}
            for a, b in g["windows"]:
                k = key(a, b)
                item = r if len(g["windows"]) == 1 else split_group(r, a, b)
                append_journal(jp, {"window": k, "model": MODEL, "group": key(ga, gb), "result": item})
                out[k] = item
                done += 1
                if not quiet:
                    print(f"{a:.2f}-{b:.2f} |", " / ".join(s["t"] for s in item.get("T0.0", []))[:90], "|",
                          " / ".join(s["t"] for s in item.get("T0.4", []))[:90], flush=True)
            atomic_json(outp, out)
            if quiet and (gi % 10 == 0 or gi == len(groups)):
                print(f"crops progress: {done}/{len(todo)} windows, {gi}/{len(groups)} groups", flush=True)
    print("DONE CROPS", flush=True)
    return out


def parse(ws):
    return [tuple(map(float, w.split("-"))) for w in ws if w.strip() and not w.startswith("#")]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs crops", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default="."); ap.add_argument("win", nargs="*"); ap.add_argument("--file")
    ap.add_argument("-o", "--outp", default="crops/crops.json"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--grouped", action="store_true",
                    help="group nearby windows within the same talk segment (up to 28 s); default keeps tight evidence crops")
    ap.add_argument("--quiet", action="store_true", help="print periodic progress instead of every crop")
    a = ap.parse_args(argv)
    sh = Show(a.workdir); ws = list(a.win) + (open(a.file).read().split() if a.file else [])
    outp = sh.w / a.outp; outp.parent.mkdir(parents=True, exist_ok=True)
    run_crops(sh, parse(ws), outp, a.force, grouped=a.grouped, quiet=a.quiet)
