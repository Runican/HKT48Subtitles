"""post-asr (Pass C/D prep), per segment:
  segment silence.json (+_raw.txt) -> cleanup_ja.py (glossary; mush->same person / junk strip only)
  -> build_cues_from_asr.py (cues_ja.json) -> find_gaps.py (gaps.json: holes to re-ASR in Pass D)
  -> ja_lists/<seg>.txt (idx, show time, dur, JA) = the sheet you translate into en_maps/<seg>.tsv.
Next (new flow order): find missing lines (gap re-ASR + `subs rescan`), get Diarizer hints on the
untranslated JA (`subs hints`), then translate.
"""
import argparse, json, math, sys
from .common import Show, script, run, fmt
from .prep import silencedetect
from . import stretched


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs post-asr", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default="."); ap.add_argument("seg", nargs="*")
    ap.add_argument("--stretched-gap", type=float, default=stretched.STRETCHED_GAP, help="split internal word gaps of at least this many seconds (default 2.5)")
    a = ap.parse_args(argv)
    if not math.isfinite(a.stretched_gap) or a.stretched_gap <= 0:
        ap.error("--stretched-gap must be a positive number")
    sh = Show(a.workdir); (sh.w / "ja_lists").mkdir(exist_ok=True)
    for n, off, _ in sh.segments:
        if a.seg and n not in a.seg: continue
        d = sh.w / "segments" / n; meta = json.load(open(d / "meta.json"))
        raw, iv = silencedetect(d / "original.wav", meta["dur"])
        (d / "silence_raw.txt").write_text(raw)
        json.dump({"silence": [list(x) for x in iv], "noise_db": -30, "min_dur": 1.2}, open(d / "silence.json", "w"), indent=1)
        run([sys.executable, script("cleanup_ja.py"), d / "asr.json", "--glossary", sh.glossary, "-o", d / "asr.json"])
        rows = stretched.build_cues(d, n, off, a.stretched_gap)
        stretched.write_log(sh.w / "logs" / "stretched_gaps.tsv", n, rows)
        run([sys.executable, script("find_gaps.py"), d / "asr.json", "--silence", d / "silence_raw.txt", "--dur", meta["dur"], "-o", d / "gaps.json"])
        cj = json.load(open(d / "cues_ja.json"))
        with open(sh.w / "ja_lists" / f"{n}.txt", "w") as o:
            for i, c in enumerate(cj["cues"]):
                o.write(f"{i}\t{fmt(c['start'] + off)}\t{c['end'] - c['start']:.1f}\t{c['text_ja']}\n")
        print("DONE", n, len(cj["cues"]), "cues", flush=True)
