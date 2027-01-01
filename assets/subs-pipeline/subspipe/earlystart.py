"""earlystart (TRIAL, approved 2026-12-07): flag cues whose start probably sits too early.

Review-only. Never auto-fix: on 250320 the suggested start was off by ~1.2 s on average and would have
moved 3 correct cues by 3-4 s. Re-listen to each flagged cue and fix by ear.
  F1  : duration >= 3.0 s and < 2.0 JA chars/s (hiragana+katakana+kanji in text_ja)
  F4b : largest gap between two ASR words inside the cue >= 1.5 s (words from segments/*/asr.json)
250320 v03 grade: 18 flags, 12 of 35 real early starts (precision 67%), ~8 flags per show-hour.
Dropped (no signal on 250320): post-gap >= 4 s, first cue of a talk segment.
Output: <out>/logs/earlystart_<ver>.tsv (start, end, rule, dur, cps, max_gap, hint_start, speaker, JA, EN).
Grading script with the full study: /workspace/work/hkt48_20250320_kks5_kure_bd/qc_earlystart/.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from .common import Show, fmt, ja_chars

F1_MIN_DUR, F1_MAX_CPS, F4B_GAP, PAD = 3.0, 2.0, 1.5, 0.08


def flags(cues, words):
    out = []
    for c in cues:
        dur = c["end"] - c["start"]
        cps = ja_chars(c.get("text_ja")) / dur if dur > 0 else 99
        ww = sorted([w for w in words if w["e"] > c["start"] - PAD and w["s"] < c["end"] + PAD], key=lambda w: w["s"])
        gaps = [(ww[i + 1]["s"] - ww[i]["e"], ww[i + 1]["s"]) for i in range(len(ww) - 1)]
        mg, hint = max(gaps) if gaps else (None, None)
        rules = []
        if dur >= F1_MIN_DUR and cps < F1_MAX_CPS: rules.append("F1")
        if mg is not None and mg >= F4B_GAP: rules.append("F4b")
        if rules:
            out.append(dict(c=c, rules="+".join(rules), dur=dur, cps=cps, mg=mg,
                            hint=hint if mg and mg >= F4B_GAP else None))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs earlystart", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--out")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--ver", help="version whose versions/<ver>_cues.json to scan")
    g.add_argument("--cues", help="explicit cues JSON")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out)
    p = Path(a.cues) if a.cues else sh.ver_in(a.ver, "_cues.json")
    ver = a.ver or p.name.replace("_cues.json", "")
    cues = [c for c in json.loads(p.read_text())["cues"] if c.get("seg") != "encore_movie_caption"]
    F = flags(cues, sh.words())
    o = sh.out / "logs" / f"earlystart_{ver}.tsv"
    with open(o, "w", encoding="utf-8") as f:
        f.write("start\tend\trule\tdur\tja_cps\tmax_word_gap\thint_start(review only)\tspeaker\ttext_ja\ttext\n")
        for x in F:
            c = x["c"]
            f.write(f"{fmt(c['start'])}\t{fmt(c['end'])}\t{x['rules']}\t{x['dur']:.2f}\t{x['cps']:.2f}\t"
                    f"{'' if x['mg'] is None else round(x['mg'], 2)}\t{fmt(x['hint']) if x['hint'] else ''}\t"
                    f"{c.get('name', '')}\t{c.get('text_ja', '')}\t{c.get('text', '')}\n")
    hrs = sh.dur / 3600
    print(f"earlystart: {len(F)} flags ({len(F)/hrs:.1f}/show-hour) -> {o}  [re-listen each; never auto-fix]")


if __name__ == "__main__":
    main()
