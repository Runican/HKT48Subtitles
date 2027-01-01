#!/usr/bin/env python3
"""Tests for the transcript-cue refinement of subs find-segments (subspipe/finder_cues.py).

  python3 tests/test_finder_cues.py

Synthetic transcripts only (no audio, no model), plus a cached-feature run of the Otonoha copy in
/workspace/tmp/finder-test/ when it exists.
"""
import json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from subspipe import finder_cues as C

fails = 0
def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1

cues = C.load_cues()
lex = json.dumps(cues, ensure_ascii=False).lower()
check("lexicon has no stage-specific entries", not any(w in lex for w in ("otonoha", "kotonoha", "oto_no_ha", "音の葉", "音の")))

def scan(rows):
    return [dict(s=a, e=b, t=t, src="scan") for a, b, t in rows]

# lead-in detection: song lead-ins yes, post-song "聞いていただきました" no
items = scan([(10, 12, "それでは聞いてください"), (12, 13, "どうぞ"), (300, 303, "3曲続けて聞いていただきました"),
              (400, 402, "聞いてみてください")])
leads = C.lead_in_cues(items, cues)
check("lead-in cue detected", len(leads) == 1 and leads[0]["s"] == 10)
check("following どうぞ joins the lead-in", leads and leads[0]["e"] == 13)

# split an over-wide talk block around an interior song span
items = scan([(100, 103, "こんばんは"), (103, 106, "今日はよろしくお願いします"), (150, 153, "それでは聞いてください")]
             + [(153, 400, "ラララ")] + [(400, 404, "ありがとうございます"), (404, 408, "どうでしたか"), (408, 428, "今日の話をします")])
segs = [dict(name="mc", type="mc", start=100, end=430, confidence="high", translate=True, note="")]
out, ch = C.refine(segs, items, None)
check("over-wide talk block split in two", len(out) == 2)
check("left piece ends at the song", len(out) == 2 and abs(out[0]["end"] - 153) <= 1)
check("right piece starts after the song", len(out) == 2 and abs(out[1]["start"] - 400) <= 1)
check("split logged", any(c.startswith("split") for c in ch))

# pull a talk end back only when it clearly overruns a lead-in cue
items = scan([(100, 104, "みなさん"), (190, 193, "それでは聞いてください"), (193, 260, "ラララ")])
segs = [dict(name="mc", type="mc", start=100, end=225, confidence="high", translate=True, note="")]
out, ch = C.refine(segs, items, None)
check("end overrun pulled back to lead-in", abs(out[0]["end"] - 193) <= 0.5)
segs = [dict(name="mc", type="mc", start=100, end=198, confidence="high", translate=True, note="")]
out, ch = C.refine(segs, items, None)
check("end close to lead-in left alone (title call kept)", out[0]["end"] == 198)
segs = [dict(name="mc", type="mc", start=100, end=180, confidence="high", translate=True, note="")]
out, ch = C.refine(segs, items, None)
check("end never extended to a later lead-in", out[0]["end"] == 180)

# sparse probes only: no song spans, so no split
probes = {"100.0-130.0": [dict(s=100, e=103, t="それでは聞いてください")]}
items = C.transcript_items(None, probes)
segs = [dict(name="mc", type="mc", start=60, end=400, confidence="high", translate=True, note="")]
out, ch = C.refine(segs, items, None)
check("probe-only text never splits blocks", len(out) == 1)

# skip segments are untouched
segs = [dict(name="end_greetings", type="end_greetings", start=100, end=410, confidence="high", translate=False, note="")]
out, ch = C.refine(segs, scan([(150, 153, "それでは聞いてください"), (153, 400, "ラララ")]), None)
check("translate:false segments untouched", out[0]["start"] == 100 and out[0]["end"] == 410)

# setlist order keeps matches in order
def fake_match(text, songs):
    for s in songs:
        if s["ja"] in text:
            return (1.0, s, s["ja"])
    return (0.0, None, "")
tpl = {"songs": [{"ja": "あいうえお"}, {"ja": "かきくけこ"}]}
anc = C.setlist_anchors(scan([(10, 12, "かきくけこ"), (20, 22, "あいうえお"), (30, 32, "かきくけこ")]), tpl, fake_match)
check("setlist anchors follow setlist order", [a[1] for a in anc] == [1, 1])

# CLI: default auto leaves regular (probe) shows unchanged; --cue-refine off disables
SRC = Path("/workspace/tmp/finder-test/hkt48_20250413_otonoha_kotonoha")
if SRC.exists():
    W = Path("/workspace/tmp/finder-test/tests/cues_otonoha")
    shutil.rmtree(W, ignore_errors=True)
    (W / "segment_finder").mkdir(parents=True)
    (W / "original.wav").symlink_to((SRC / "original.wav").resolve())
    shutil.copy(SRC / "segments_def.json", W)
    for f in (SRC / "segment_finder").glob("*.json"):
        if not f.name.startswith(("candidates_", "score_")):
            shutil.copy(f, W / "segment_finder")
    tpl = "/home/box/shared/repos/HKT48Subtitles/assets/hkt48/stage_templates/oto_no_ha_koto_no_ha.json"
    subprocess.run([str(ROOT / "bin/subs"), "find-segments", "--workdir", str(W), "--template", tpl], capture_output=True)
    subprocess.run([str(ROOT / "bin/subs"), "find-segments", "--workdir", str(W), "--template", tpl, "--cue-refine", "off"], capture_output=True)
    on = json.loads((W / "segment_finder/candidates_v1.json").read_text())
    off = json.loads((W / "segment_finder/candidates_v2.json").read_text())
    check("quiet fallback: cue refinement runs by default", "transcript-cue refinement" in on["method"])
    check("--cue-refine off: no cue refinement", "transcript-cue refinement" not in off["method"])
    check("quiet fallback: over-wide block split", any(s["name"].endswith("_b1") for s in on["segments"]))
else:
    print("SKIP Otonoha cached run (copy missing)")

print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
