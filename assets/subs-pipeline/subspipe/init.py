"""init: write <workdir>/subs.json (show config) from the template; never overwrites.

Fields: title (exact root filename + [Script Info] Title), dur (s), audio (16 kHz mono wav),
segments (file or inline [[name,start,end],...] on the original timeline), silence (whole-show
silence JSON), allow_gaps (documented non-speech gaps; per-version allow_gaps_<ver>.json wins),
glossary (repo glossary), max_dur (optional check_cues override), stock_ok_regex (optional; EN stock
phrases that may sit beside crowd cues), repo_path (where the accepted ASS goes in the repo), cast.
"""
import argparse, json, shutil
from pathlib import Path

TPL = Path(__file__).resolve().parent.parent / "templates" / "subs.json"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs init", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workdir"); ap.add_argument("--title", default=""); ap.add_argument("--dur", type=float)
    a = ap.parse_args(argv)
    w = Path(a.workdir); w.mkdir(parents=True, exist_ok=True); p = w / "subs.json"
    if p.exists():
        raise SystemExit(f"{p} exists; edit it by hand")
    cfg = json.loads(TPL.read_text())
    if a.title: cfg["title"] = a.title
    if a.dur: cfg["dur"] = a.dur
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1)); print("wrote", p)
