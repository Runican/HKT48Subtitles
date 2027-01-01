"""prep (Pass A): ingest audio, whole-show silence map, per-segment cuts.

  subs prep --src SOURCE.mkv   -> original.wav (16 kHz mono) if missing, sha256 in audio.sha256
  always                        -> silence_full.json (silencedetect -30 dB, d=1.2) + silence_raw.txt
  for each segment              -> segments/<seg>/original.wav + meta.json {offset_sec, dur, slug}
Writes dur back into subs.json when it is 0. Segments come from subs.json (finder output or user bounds;
user/ear bounds win over the finder).
"""
import argparse, hashlib, json, re, subprocess
from pathlib import Path
from .common import Show


def silencedetect(wav: Path, dur: float):
    r = subprocess.run(["ffmpeg", "-i", str(wav), "-af", "silencedetect=noise=-30dB:d=1.2", "-f", "null", "-"],
                       capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    if len(en) < len(st): en.append(dur)
    return r.stderr, [(round(a, 3), round(b, 3)) for a, b in zip(st, en) if b > a]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs prep", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default="."); ap.add_argument("--src", help="source media to convert")
    a = ap.parse_args(argv)
    sh = Show(a.workdir)
    if a.src and not sh.audio.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(sh.audio)], check=True)
        (sh.w / "audio.sha256").write_text(hashlib.sha256(sh.audio.read_bytes()).hexdigest() + "  " + sh.audio.name + "\n")
    if sh.audio.exists() and not (sh.w / "audio.sha256").exists():  # audio supplied as ready 16 kHz wav (no --src)
        (sh.w / "audio.sha256").write_text(hashlib.sha256(sh.audio.read_bytes()).hexdigest() + "  " + sh.audio.resolve().name + "\n")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(sh.audio)],
                               capture_output=True, text=True).stdout.strip())
    if not sh.cfg.get("dur"):
        sh.cfg["dur"] = round(dur, 2); (sh.w / "subs.json").write_text(json.dumps(sh.cfg, ensure_ascii=False, indent=1))
    raw, iv = silencedetect(sh.audio, dur)
    (sh.w / "silence_raw.txt").write_text(raw)
    json.dump({"noise_db": -30, "min_dur": 1.2, "dur": round(dur, 2),
               "intervals": [{"start": s, "end": e, "dur": round(e - s, 3)} for s, e in iv]},
              open(sh.silence, "w"), indent=1)
    print(f"DONE silence {len(iv)} intervals, quiet {sum(e - s for s, e in iv):.1f}s of {dur:.1f}s")
    if not (sh.w / (sh.cfg.get("segments") if isinstance(sh.cfg.get("segments"), str) else "x")).exists() and isinstance(sh.cfg.get("segments"), str):
        print("no segments file yet: run the talk-segment finder (or take user bounds), then re-run prep"); return
    for n, s, e in sh.segments:
        d = sh.w / "segments" / n; d.mkdir(parents=True, exist_ok=True)
        if not (d / "original.wav").exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-t", str(e - s), "-i", str(sh.audio), str(d / "original.wav")], check=True)
        json.dump({"offset_sec": s, "dur": e - s, "slug": n}, open(d / "meta.json", "w"))
        print("DONE segment", n)
