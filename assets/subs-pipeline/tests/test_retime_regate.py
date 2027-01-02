#!/usr/bin/env python3
"""Behavior test: thankyou-retime moves and speaker names survive repeated gates (synthetic, no model)."""
import contextlib, copy, io, json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from subspipe import thankyou_retime as TR, gate
from subspipe.common import fmt

fails = []

def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + (f"  {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)

def put(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

def get(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def dialogues(p):
    return [l.split(",", 9) for l in p.read_text(encoding="utf-8-sig").splitlines() if l.startswith("Dialogue:")]

def fixture(d):
    (d / "versions").mkdir()
    (d / "segments" / "intro").mkdir(parents=True)
    put(d / "glossary.json", {})
    put(d / "subs.json", dict(title="Test Show", dur=16, segments=[["intro", 0, 16]],
                              glossary=str(d / "glossary.json")))
    put(d / "silence_full.json", dict(dur=16, intervals=[dict(start=0, end=16, dur=16)]))
    put(d / "allow_gaps.json", [])
    put(d / "segments/intro/asr.json", dict(segments=[dict(words=[
        dict(start=10.0, end=10.2, word="あ"), dict(start=12.0, end=12.5, word="こんにちは")])]))
    rows = [
        (1.0, 2.0, "はなちゃん！", "Hana-chan!", "Crowd"),
        (3.0, 4.0, "ありがとうございます", "Thank you very much.", "Kurihara Sae"),
        (6.0, 7.5, "今日はいい天気です", "The weather is nice today.", "Kurihara Sae"),
        (8.0, 9.0, "おはようございます", "Good morning.", "Member"),
        (10.0, 13.0, "こんにちは", "Hello there.", "Morisaki Saaya"),
    ]
    cues = [dict(start=a, end=b, text_ja=ja, text=en, en=en, text_en=en, name=n, speaker=n,
                 seg="intro", idx=i) for i, (a, b, ja, en, n) in enumerate(rows)]
    data = dict(offset_sec=0, dur=16, cues=cues, title="Test Show")
    put(d / "stitched_v01.json", data)
    put(d / "versions/v01_cues.json", data)
    nl = chr(10)
    text = "[Events]" + nl + "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text" + nl
    for c in cues:
        text += ",".join(["Dialogue: 0", fmt(c["start"]), fmt(c["end"]), "Default", "Member", "0", "0", "60", "", c["en"]]) + nl
    (d / "versions/v01_pre_onset.ass").write_bytes(("\ufeff" + text).encode("utf-8"))

MOVE = dict(old_start=3.0, old_end=4.0, new_start=4.5, new_end=5.5)

def run_gate(d):
    r = subprocess.run([str(ROOT / "bin/subs"), "gate", "v01", "--earlystart", "--promote", "--workdir", str(d)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

def apply(d):
    with contextlib.redirect_stdout(io.StringIO()):
        TR.apply_moves(TR.V.ReadShow(d), "v01", [dict(MOVE)])

def verify(d, label):
    for rel in ("versions/v01.ass", "Test Show.ass"):
        p = d / rel
        D = dialogues(p)
        check(f"{label}: {rel} keeps moved timing", len(D) == 5 and D[1][1:3] == ["0:00:04.50", "0:00:05.50"], D)
        check(f"{label}: {rel} keeps speakers", [x[4] for x in D] ==
              ["Crowd", "Kurihara Sae", "Kurihara Sae", "Member", "Morisaki Saaya"], D)
        check(f"{label}: {rel} keeps other onset fixes and BOM",
              D[4][1] == "0:00:11.50" and p.read_bytes().startswith(chr(0xFEFF).encode("utf-8")), D)
    C = get(d / "versions/v01_cues.json")["cues"]
    check(f"{label}: current cues keep timing and marker",
          (C[1]["start"], C[1]["end"]) == (4.5, 5.5) and C[1].get("thankyou_retimed") is True, C[1])

def make_legacy(d):
    drop_to_original = True
    for rel in ("stitched_v01.json", "versions/v01_cues.json"):
        data = get(d / rel)
        for c in data["cues"]:
            c.pop("thankyou_retimed", None)
        if drop_to_original and rel == "versions/v01_cues.json":
            data["cues"][1]["start"], data["cues"][1]["end"] = 3.0, 4.0
        put(d / rel, data)
    if drop_to_original:
        for rel in ("versions/v01.ass", "Test Show.ass"):
            p = d / rel
            p.write_bytes(p.read_bytes().replace(b"0:00:04.50,0:00:05.50", b"0:00:03.00,0:00:04.00"))

tmp = Path(tempfile.mkdtemp(prefix="retime_regate_"))
try:
    d = tmp / "main"; d.mkdir(); fixture(d)
    rc, out = run_gate(d)
    check("first gate passes", rc == 0 and "GATE PASS" in out, out)
    apply(d)
    legacy = tmp / "legacy"; shutil.copytree(d, legacy); make_legacy(legacy)
    retry = tmp / "retry"; shutil.copytree(d, retry); make_legacy(retry)
    for n in (1, 2):
        rc, out = run_gate(d)
        check(f"re-gate {n} passes", rc == 0 and "GATE PASS" in out, out)
        verify(d, f"re-gate {n}")

    # A gate must not depend on the log once the current cue carries the marker.
    (d / "logs/set_edits.jsonl").rename(d / "logs/saved_edits.jsonl")
    rc, out = run_gate(d)
    check("marked timing survives without log", rc == 0, out)
    verify(d, "no log")

    # The later automatic thank-you fix must not undo an applied retime either.
    (d / "original.wav").write_bytes(b"")
    from subspipe import thankyou_fix
    original = thankyou_fix.run_thankyou_fix
    def changing_fix(sh, ver, ass_path, **kw):
        p = Path(ass_path)
        p.write_bytes(p.read_bytes().replace(b"0:00:04.50,0:00:05.50", b"0:00:04.80,0:00:05.60"))
    thankyou_fix.run_thankyou_fix = changing_fix
    try:
        code = None
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                gate.main(["v01", "--workdir", str(d), "--promote"])
            except SystemExit as e:
                code = e.code
        check("gate with simulated thank-you fix passes", code == 0, code)
    finally:
        thankyou_fix.run_thankyou_fix = original
        (d / "original.wav").unlink()
    verify(d, "automatic thank-you fix")

    for name in ("legacy", "retry"):
        x = tmp / name
        cfg = get(x / "subs.json"); cfg["glossary"] = str(x / "glossary.json"); put(x / "subs.json", cfg)

    rc, out = run_gate(legacy)
    check("gate recovers a legacy move reverted by the old gate", rc == 0, out)
    verify(legacy, "legacy")
    apply(retry)
    rc, out = run_gate(retry)
    check("retimer reapplies a move reverted by the old gate", rc == 0, out)
    verify(retry, "retry")

    # Unrelated disagreement still refuses and writes nothing.
    bad = tmp / "bad"; shutil.copytree(retry, bad)
    data = get(bad / "stitched_v01.json"); data["cues"][3]["start"] = 8.5; put(bad / "stitched_v01.json", data)
    before = (bad / "versions/v01_cues.json").read_bytes()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            TR.apply_moves(TR.V.ReadShow(bad), "v01", [dict(old_start=8.0, old_end=9.0, new_start=8.2, new_end=9.0)])
        check("unrelated disagreement refused", False)
    except SystemExit:
        check("unrelated disagreement refused", (bad / "versions/v01_cues.json").read_bytes() == before)

    # The final onset check still applies to a retimed cue.
    # Use a longer gap by extending the saved retimed cue.
    data = get(d / "versions/v01_cues.json")
    data["cues"][1]["start"], data["cues"][1]["end"] = 3.8, 5.9
    put(d / "versions/v01_cues.json", data)
    asr = dict(segments=[dict(words=[dict(start=3.8, end=3.9, word="あ"), dict(start=5.6, end=5.8, word="え")])])
    put(d / "segments/intro/asr.json", asr)
    promoted = (d / "Test Show.ass").read_bytes()
    rc, out = run_gate(d)
    check("final onset check still fails on LEAD in a retimed cue", rc != 0 and "GATE FAIL" in out and "LEAD=1" in out, out)
    check("failed gate does not promote", (d / "Test Show.ass").read_bytes() == promoted)

    count = tmp / "count"; shutil.copytree(retry, count)
    pre = count / "versions/v01_pre_onset.ass"
    pre.write_bytes(b"".join(pre.read_bytes().splitlines(keepends=True)[:-1]))
    data = get(count / "versions/v01_cues.json")
    for c in data["cues"]:
        c["name"] = c["speaker"] = "Member"
    put(count / "versions/v01_cues.json", data)
    before = (count / "versions/v01.ass").read_bytes()
    rc, out = run_gate(count)
    check("count mismatch stops without changing retimed version",
          rc != 0 and ("STOP timing carry-over" in out or "STOP speaker carry-over" in out) and before == (count / "versions/v01.ass").read_bytes(), out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
