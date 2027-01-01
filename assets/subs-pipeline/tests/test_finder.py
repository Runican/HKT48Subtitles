#!/usr/bin/env python3
"""Tests for subs find-segments. Works on copies only, from cached features (no audio, no model).

  python3 tests/test_finder.py

Copies segment_finder caches of 261229 H6 (Mokugekisha) and 250424 Himawari into
/workspace/tmp/finder-test/tests/ and checks:
  - candidates_vN.json schema, versioning, song_landmarks.json, summary table
  - deterministic reruns (byte-identical candidates)
  - encore_call / end_greetings are translate:false; main talk slots found
  - segments_def.json is only written with --write, never overwritten without --force
  - --grade scores after the blind write and writes score_vs_grade_vN.json + REPORT_vN.md
  - no stage template: energy discovery with a limitation note
  - no audio and no --remote: refuses with a loud LIMITATION unless --allow-missing-audio
"""
import json, shutil, subprocess
from pathlib import Path

SUBS = "/home/box/shared/subs-pipeline/bin/subs"
TPL = Path("/home/box/shared/repos/HKT48Subtitles/assets/hkt48/stage_templates")
SRC = {"h6": Path("/workspace/work/hkt48_20261229_h6_mokugekisha_1230"),
       "hw": Path("/workspace/work/hkt48_20250424_himawari_saka_agari")}
T = Path("/workspace/tmp/finder-test/tests")
FAILS = []


ALLOW = ("--allow-missing-audio",)   # cached-feature copies have no audio; the guard is tested separately


def run(*args, cwd, allow=True):
    r = subprocess.run([SUBS, "find-segments", *(ALLOW if allow else ()), *args], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def fresh(key):
    d = T / key
    if d.exists():
        shutil.rmtree(d)
    (d / "segment_finder").mkdir(parents=True)
    for f in ("rms_0p5.json", "vad_1s.json", "vad_10s.json"):
        p = SRC[key] / "segment_finder" / f
        if p.exists():
            shutil.copy(p, d / "segment_finder" / f)
    return d


def main():
    h6 = fresh("h6")
    rc, out = run("--template", str(TPL / "mokugekisha.json"), cwd=h6)
    c1 = h6 / "segment_finder" / "candidates_v1.json"
    check("h6 runs", rc == 0 and c1.exists(), out[-400:])
    c = json.loads(c1.read_text())
    keys = {"name", "type", "start", "end", "confidence", "translate", "note"}
    check("schema", all(k in c for k in ("segments", "method", "template_id", "limitations"))
          and all(keys <= set(s) for s in c["segments"]))
    check("blind method label", c["method"].startswith("blind:"))
    check("summary table", "slot" in out and "translate segments:" in out and "proposed segments_def:" in out)
    check("no segments_def without --write", not (h6 / "segments_def.json").exists())
    tr = [s for s in c["segments"] if s["translate"]]
    names = {s["name"] for s in tr}
    check("main talk slots", {"intro", "mc2", "mc3", "mc4"} <= names, str(sorted(names)))
    skips = [s for s in c["segments"] if s["type"] in ("encore_call", "end_greetings")]
    check("encore_call/end_greetings skipped", skips and all(not s["translate"] for s in skips))
    total = sum(s["end"] - s["start"] for s in tr)
    check("translate minutes plausible (35-60)", 35 * 60 <= total <= 60 * 60, f"{total:.0f}s")

    rc, out = run("--template", "mokugekisha", cwd=h6)
    c2 = h6 / "segment_finder" / "candidates_v2.json"
    check("versioned + bare template name", rc == 0 and c2.exists(), out[-300:])
    check("deterministic", c2.exists() and c1.read_bytes() == c2.read_bytes())

    grade = T / "h6_grade.json"
    grade.write_text(json.dumps([["zenza_intro", 0, 37], ["intro", 1330, 2878], ["mc2", 4133, 4276],
                                 ["mc3", 4968, 5622], ["mc4", 6820, 7068]]))
    rc, out = run("--template", "mokugekisha", "--grade", str(grade), cwd=h6)
    rep = h6 / "segment_finder" / "REPORT_v3.md"
    sc = h6 / "segment_finder" / "score_vs_grade_v3.json"
    check("grade report written", rc == 0 and rep.exists() and sc.exists(), out[-300:])
    if sc.exists():
        res = json.loads(sc.read_text())
        check("grade mean IoU >= 0.7 on main slots", res.get("mean_iou", 0) >= 0.7, str(res.get("mean_iou")))

    rc, out = run("--template", "mokugekisha", "--write", cwd=h6)
    sd = h6 / "segments_def.json"
    ok = sd.exists()
    before = sd.read_bytes() if ok else b""
    sd.write_text("[[\"keep\", 1, 2]]") if ok else None
    rc, out = run("--template", "mokugekisha", "--write", cwd=h6)
    check("--write writes segments_def", ok and json.loads(before) and all(len(x) == 3 for x in json.loads(before)))
    check("--write refuses overwrite", "not writing" in out and sd.read_text() == "[[\"keep\", 1, 2]]", out[-200:])
    rc, out = run("--template", "mokugekisha", "--write", "--force", cwd=h6)
    check("--force overwrites", sd.read_bytes() == before)

    hw = fresh("hw")
    rc, out = run("--template", "himawarigumi_4th_saka_agari", cwd=hw)
    cw = hw / "segment_finder" / "candidates_v1.json"
    check("himawari runs", rc == 0 and cw.exists(), out[-400:])
    if cw.exists():
        names = {s["name"] for s in json.loads(cw.read_text())["segments"] if s["translate"]}
        check("himawari sketch + MCs", "sketch" in names and {"mc2", "mc3"} <= names, str(sorted(names)))

    nt = fresh("h6")
    rc, out = run("--no-probes", cwd=nt)
    cn = nt / "segment_finder" / "candidates_v1.json"
    check("no template: energy discovery", rc == 0 and cn.exists()
          and any("no stage template" in x for x in json.loads(cn.read_text())["limitations"]), out[-300:])

    g = fresh("h6")
    rc, out = run("--template", "mokugekisha", cwd=g, allow=False)
    check("no audio: refuses (exit 3)", rc == 3, f"rc={rc} {out[-200:]}")
    check("no audio: loud LIMITATION first", out.lstrip().startswith("LIMITATION:") and "probes" in out, out[:200])
    check("no audio: no candidates written", not list((g / "segment_finder").glob("candidates_v*.json")))
    rc, out = run("--template", "mokugekisha", cwd=g)
    check("--allow-missing-audio runs with loud LIMITATION", rc == 0 and "LIMITATION" in out
          and list((g / "segment_finder").glob("candidates_v*.json")), out[:300])
    if list((g / "segment_finder").glob("candidates_v1.json")):
        c = json.loads((g / "segment_finder" / "candidates_v1.json").read_text())
        check("candidates record audio status", c.get("audio", {}).get("probes", "").startswith(("skipped", "off"))),
    rc, out = run("--template", "mokugekisha", "--remote", "../escape.mp4", cwd=g, allow=False)
    check("unsafe remote path refused", rc == 2 and "LIMITATION" in out, f"rc={rc} {out[:200]}")

    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAIL: {FAILS}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
