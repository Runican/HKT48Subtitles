"""Tests for subs thankyou-retime (no model, no audio: pure decision logic + apply path)."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from subspipe import thankyou_retime as TR  # noqa: E402

fails = []


def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + (f"  {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


def W(*items):
    return [dict(s=s, e=e, t=t, p=p) for s, e, t, p in items]


# --- arigatou token detection
h = TR.arigatou_hits(W((0, 0.3, "できた?", 0.5), (1.0, 1.4, "ありがとうございます", 0.47)))
check("plain token", len(h) == 1 and h[0]["s"] == 1.0, h)
h = TR.arigatou_hits(W((0, 0.2, "お", 0.1), (0.2, 0.5, "め", 0.9), (0.5, 0.9, "でとう", 0.9), (0.9, 1.5, "ございます", 0.9)))
check("omedetou is not arigatou", h == [], h)
h = TR.arigatou_hits(W((0, 0.2, "沙", 0.6), (0.2, 0.4, "恵", 0.6), (0.4, 0.6, "です", 0.9), (1.5, 2.0, "ありがとうございます", 0.3)))
check("join does not start at earlier words", len(h) == 1 and h[0]["s"] == 1.5, h)
h = TR.arigatou_hits(W((2.0, 2.2, "ありが", 0.6), (2.2, 2.8, "とうございます", 0.6)))
check("split token joined from its own fragment", len(h) == 1 and h[0]["s"] == 2.0, h)
h = TR.arigatou_hits(W((1.0, 1.5, "ありがとうございます", 0.3), (1.4, 1.9, "ありがとう", 0.3), (4.0, 4.5, "ありがとうございます", 0.3)))
check("same utterance merged, later one kept", len(h) == 2 and h[1]["s"] == 4.0, h)

# --- temperature support
c = TR.cluster([], [dict(s=5.0, e=6.0, t="ありがとうございました", p=0.34)])
check("T0.4-only kept when T0.0 silent and not glued", len(TR.supported(c, 3.0)) == 1)
check("T0.4-only glued to crop start dropped", TR.supported(c, 4.9) == [])
c = TR.cluster([dict(s=3.0, e=3.5, t="ありがとうございます", p=0.9)], [dict(s=1.0, e=2.0, t="ありがとうございました", p=0.3)])
check("T0.4-only dropped when T0.0 heard an arigatou elsewhere", [g["s"] for g in TR.supported(c, 0.0)] == [3.0], c)

# --- decisions
def fc(start, end, nxt_start, nxt_ty=False, prev_end=None):
    nxt = dict(start=nxt_start, end=nxt_start + 1, text_ja="ありがとうございます" if nxt_ty else "私の思い出は")
    return dict(i=1, cue=dict(start=start, end=end, text_ja="ありがとうございます"), next=nxt,
                prev=dict(start=(prev_end or start) - 1, end=prev_end if prev_end is not None else start - 0.5))

def G(s, e, p=0.8, temps=("T0.0",)):
    return dict(s=s, e=e, p=p, temps=list(temps), t="ありがとうございます")

d = TR.decide(fc(100.0, 100.3, 104.0, prev_end=99.5), [], [dict(G(102.9, 103.8))], 0.0)
check("follow-up hit -> MOVE", d["action"] == "MOVE" and abs(d["new_start"] - 102.85) < 0.011, d)
check("moved cue ends before next line", d["new_end"] <= 104.0 - 0.08 + 1e-9 and d["new_end"] - d["new_start"] >= 0.5, d)
d = TR.decide(fc(100.0, 100.3, 102.0), [G(100.1, 100.6)], None, 0.0)
check("hit at cue -> KEEP", d["action"] == "KEEP" and d["new_start"] == 100.0, d)
d = TR.decide(fc(100.0, 101.6, 104.3), [G(99.8, 100.4), G(102.4, 103.0)], None, 0.0)
check("two hits, first in place -> KEEP+INSERT", d["action"] == "KEEP+INSERT" and abs(d["insert"][0] - 102.35) < 0.011, d)
d = TR.decide(fc(100.0, 100.3, 106.0), [G(100.6, 100.8), G(104.5, 104.7)], None, 0.0)
check("two hits, first late -> MOVE+INSERT", d["action"] == "MOVE+INSERT", d)
d = TR.decide(fc(100.0, 100.3, 103.0, nxt_ty=True), [], [], 0.0)
check("no hit + next is thank-you -> DELETE", d["action"] == "DELETE", d)
d = TR.decide(fc(100.0, 100.3, 103.0), [], [dict(G(100.3, 102.0), glued=True)], 0.0)
check("only boundary-glued follow-up hit -> EAR_CHECK", d["action"] == "EAR_CHECK", d)
d = TR.decide(fc(100.0, 100.3, 103.0), [G(102.0, 102.5, p=0.05)], None, 0.1)
check("min-prob drops weak hit", d["action"] == "EAR_CHECK", d)

# --- apply path on a synthetic workdir
tmp = Path(tempfile.mkdtemp(prefix="ty_retime_test_"))
try:
    (tmp / "versions").mkdir()
    cues = [dict(start=10.0, end=11.0, text_ja="ヒーロー", text="Hero!", en="Hero!", speaker="Crowd", name="Crowd", cue_id="1"),
            dict(start=12.0, end=12.3, text_ja="ありがとうございます", text="Thank you very much!", en="Thank you very much!",
                 speaker="Member", name="Member", cue_id="2"),
            dict(start=15.0, end=17.0, text_ja="私は", text="I", en="I", speaker="Member", name="Member", cue_id="3")]
    (tmp / "subs.json").write_text(json.dumps(dict(title="T", dur=20, audio="original.wav")))
    (tmp / "versions" / "v01_cues.json").write_text(json.dumps(dict(cues=cues), ensure_ascii=False))
    (tmp / "stitched_v01.json").write_text(json.dumps(dict(cues=cues), ensure_ascii=False))
    ass = "\ufeff[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + \
        "".join(f"Dialogue: 0,0:00:{c['start']:05.2f},0:00:{c['end']:05.2f},Default,{c['name']},0,0,60,,{c['en']}\n" for c in cues)
    (tmp / "versions" / "v01.ass").write_text(ass, encoding="utf-8")
    (tmp / "T.ass").write_text(ass, encoding="utf-8")
    TR.apply_moves(TR.V.ReadShow(tmp), "v01", [dict(old_start=12.0, old_end=12.3, new_start=13.5, new_end=14.4)])
    C = json.loads((tmp / "versions" / "v01_cues.json").read_text())["cues"]
    S = json.loads((tmp / "stitched_v01.json").read_text())["cues"]
    A = (tmp / "versions" / "v01.ass").read_bytes()
    check("apply updates cues", C[1]["start"] == 13.5 and C[1]["end"] == 14.4, C[1])
    check("apply updates stitched", S[1]["start"] == 13.5 and S[1]["end"] == 14.4)
    check("apply updates ASS", b"Dialogue: 0,0:00:13.50,0:00:14.40,Default,Member" in A)
    check("apply updates identical root ASS", (tmp / "T.ass").read_bytes() == A)
    check("apply keeps BOM", A.startswith(b"\xef\xbb\xbf"))
    check("apply leaves other cues", C[0]["start"] == 10.0 and C[2]["start"] == 15.0)
    check("apply logs to set_edits", "thankyou-retime" in (tmp / "logs" / "set_edits.jsonl").read_text())
    try:
        TR.apply_moves(TR.V.ReadShow(tmp), "v01", [dict(old_start=12.0, old_end=12.3, new_start=13.0, new_end=13.5)])
        check("apply refuses unmatched start", False)
    except SystemExit:
        check("apply refuses unmatched start", True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

r = subprocess.run([str(ROOT / "bin" / "subs"), "thankyou-retime", "--help"], capture_output=True, text=True)
check("CLI registered", r.returncode == 0 and "--apply" in r.stdout, r.stderr[-300:])

print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
