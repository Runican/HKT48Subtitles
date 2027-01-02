#!/usr/bin/env python3
"""Tests for subs plan, tl-apply key-drift handling, and gate speaker carry-over. Works on copies only.

  python3 tests/test_plan_drift_gate.py
"""
import json, shutil, subprocess, sys
from pathlib import Path

SUBS = "/home/box/shared/subs-pipeline/bin/subs"
FIX = Path("/workspace/work/hkt48_20261229_kiv4_kokoten")
T = Path("/workspace/tmp/subs-test/plan")
FAILS = []
CUR = [None]


def run(*args, cwd=None):
    r = subprocess.run([SUBS, *map(str, args)], cwd=cwd or CUR[0], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def copy_fix(name):
    d = T / name
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(FIX, d, ignore=shutil.ignore_patterns("*.wav"))
    return d


def snapshot(root):
    return {str(p.relative_to(root)): (p.stat().st_size, p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}


def main():
    if T.exists():
        shutil.rmtree(T)
    T.mkdir(parents=True)
    before = snapshot(FIX)

    # ---------------- plan
    out = T / "briefs"
    rc, o = run("plan", "--workdir", FIX, "-o", out)
    names = sorted(p.name for p in out.glob("brief_*.md"))
    check("plan writes all phase briefs", rc == 0 and names == sorted([
        "brief_1a.md", "brief_1b-pack.md", "brief_1b-verify-01-02.md", "brief_1b-verify-03-04.md",
        "brief_1b-verify-05-06.md", "brief_1b-verify-07-08.md", "brief_1b-verify-09.md",
        "brief_1b-apply.md", "brief_2.md", "brief_3.md"]), names)
    vb = [n for n in names if "verify" in n]
    ok = True
    for n in vb:
        txt = (out / n).read_text()
        cnt = txt.split("batch(es) only:")[1].split(".")[0].count("pack_v01_raw_")
        ok &= 1 <= cnt <= 2
    check("verify briefs hold 1-2 batches each", ok)
    allt = "\n".join((out / n).read_text() for n in names)
    check("briefs carry title, slug, cast, repo path", "HKT48 261229 KIV4 LOD 1700 1080p DMM HD@UNITEDLAB" in allt
          and "hkt48_20261229_kiv4_kokoten" in allt and "Eguchi Kokoha" in allt and "repo_path: unreviewedShows/" in allt)
    check("every brief has stop point, no per-show scripts, no messaging, report",
          all(("STOP" in (out / n).read_text() and "per-show scripts" in (out / n).read_text()
               and "Do not message" in (out / n).read_text() and "Report:" in (out / n).read_text()) for n in names))
    b1a = (out / "brief_1a.md").read_text()
    check("1a: vmcheck, large-v3 only, pause if busy, never downgrade",
          "subs vmcheck" in b1a and "large-v3 only" in b1a and "pause" in b1a and "Never use a smaller" in b1a)
    bp = (out / "brief_1b-pack.md").read_text()
    check("1b-pack stops after review-pack", "subs recover" in bp and "subs review-pack" in bp and "STOP as soon as the pack" in bp)
    b3 = (out / "brief_3.md").read_text()
    check("3: pregate before gate, retime --apply, re-gate, no remap",
          b3.index("subs pregate") < b3.index("subs gate v01") and "thankyou-retime" in b3 and "--apply" in b3
          and "Do not run the remap" in b3)
    b2 = (out / "brief_2.md").read_text()
    check("2: translation only, stops after tl-apply", "subs tl-apply" in b2 and "STOP after tl-apply" in b2)
    ba = (out / "brief_1b-apply.md").read_text()
    check("1b-apply: review-apply, empty segments, handoff files", "subs review-apply" in ba and "Empty-segment" in ba
          and "handoff passd" in ba and "handoff lore" in ba)
    check("briefs are short (< 2.5 KB each)", all((out / n).stat().st_size < 2500 for n in names))
    rc, o = run("plan", "--workdir", FIX, "--phase", "1b-verify-04", "-o", T / "one")
    check("--phase 1b-verify-04 writes only its pair", rc == 0 and [p.name for p in (T / "one").glob("*")] == ["brief_1b-verify-03-04.md"], o)
    rc, o = run("plan", "--workdir", FIX, "--phase", "3", "-o", T / "one3")
    check("--phase 3 writes only brief_3", rc == 0 and [p.name for p in (T / "one3").glob("*")] == ["brief_3.md"], o)
    rc, o = run("plan", "--workdir", FIX, "--phase", "nope", "-o", T / "bad")
    check("unknown phase refused", rc != 0)
    rc, o = run("plan", "--workdir", FIX, "--status")
    check("status on finished show: done", rc == 0 and "next phase: done" in o, o)

    # status progression on copies
    d = copy_fix("st")
    for p in (d / "review").glob("decisions_*"):
        p.unlink()
    for p in list((d / "versions").glob("v01*")):
        if "pre_diar" not in p.name and "raw" not in p.name:
            p.unlink()
    (d / "versions" / "v01_pre_diar_cues.json").unlink()
    rc, o = run("plan", "--workdir", d, "--status")
    check("status: unfilled batches -> first verify pair", "next phase: 1b-verify-01-02" in o, o)
    for p in (d / "review").glob("pack_*"):
        p.unlink()
    rc, o = run("plan", "--workdir", d, "--status")
    check("status: no pack -> 1b-pack", "next phase: 1b-pack" in o, o)
    rc, o = run("plan", "--workdir", d, "-o", T / "nopack")
    check("plan before pack: no verify briefs, says why", rc == 0 and not list((T / "nopack").glob("*verify*")) and "verify briefs appear" in o, o)
    shutil.rmtree(d / "segments")
    rc, o = run("plan", "--workdir", d, "--status")
    check("status: no segments -> 1a", "next phase: 1a" in o, o)
    d = copy_fix("st2")
    (d / "versions" / "v01_pre_diar_cues.json").unlink()
    rc, o = run("plan", "--workdir", d, "--status")
    check("status: batches filled, no pre_diar -> 1b-apply", "next phase: 1b-apply" in o, o)
    d = copy_fix("st3")
    (d / "versions" / "v01_translated_cues.json").unlink()
    for p in list((d / "versions").glob("v01*.ass")):
        p.unlink()
    rc, o = run("plan", "--workdir", d, "--status")
    check("status: pre_diar, not translated -> 2", "next phase: 2" in o, o)
    check("plan never modified the fixture", snapshot(FIX) == before)

    # ---------------- tl-apply drift
    d = copy_fix("tl"); CUR[0] = d
    rc, o = run("tl-apply", "--workdir", ".", "--ver", "v01", "--force")
    check("tl-apply unchanged on correct batches", rc == 0 and
          (d / "versions/v01_translated_cues.json").read_bytes() == (FIX / "versions/v01_translated_cues.json").read_bytes(), o[-300:])
    parts = sorted((d / "tl").glob("en_part*.tsv"))
    rc, o = run("tl-apply", "--workdir", ".", "--ver", "v01", "--force", "--draft", *parts)
    check("KIV4 draft without JA: refused, warns keys may be shifted, nothing written",
          rc == 1 and "renumbered" in o and "shifted" in o, o[-400:])

    # draft with start+ja, keys shifted as in KIV4 (lines 659 and 939 omitted, later keys renumbered)
    man = json.loads((d / "tl/v01/manifest.json").read_text())
    rows = {}
    for b in man["batches"]:
        for ln in (d / "tl/v01" / b["file"]).read_text(encoding="utf-8").splitlines()[1:]:
            p = ln.split("\t"); rows[int(p[0])] = p
    draft = {}
    for f in parts:
        for ln in f.read_text(encoding="utf-8").splitlines():
            p = ln.split("\t"); draft[int(p[0])] = p
    dj = T / "draft_ja.tsv"
    with open(dj, "w", encoding="utf-8") as fo:
        fo.write("key\tstart\tja\ten\tnote\n")
        for k, p in sorted(draft.items()):
            t = k if k <= 658 else (k + 1 if k <= 937 else k + 2)
            fo.write("\t".join([str(k), rows[t][1], rows[t][3], p[1], p[2] if len(p) > 2 else ""]) + "\n")
    rc, o = run("tl-apply", "--workdir", ".", "--ver", "v01", "--force", "--draft", dj)
    check("KIV4 draft with JA: realigned, reports exactly missing keys 659, 939",
          rc == 1 and "no draft row: 659, 939" in o, o[-400:])

    # batch files: rows deleted and keys renumbered
    files = [b["file"] for b in man["batches"]]
    blocks = [[l.split("\t") for l in (d / "tl/v01" / f).read_text(encoding="utf-8").splitlines()[1:]] for f in files]
    flat = [r for b in blocks for r in b]
    flat = [r for i, r in enumerate(flat) if i not in (659, 939)]
    for i, r in enumerate(flat):
        r[0] = str(i)
    j = 0
    for f, b in zip(files, blocks):
        o_ = ["key\tstart\tspeaker\tja\tprev_ja\ten\tnote"]
        for _ in b:
            if j < len(flat):
                o_.append("\t".join(flat[j])); j += 1
        (d / "tl/v01" / f).write_text("\n".join(o_) + "\n", encoding="utf-8")
    rc, o = run("tl-apply", "--workdir", ".", "--ver", "v01", "--force")
    check("renumbered batch rows: refused, names missing keys 659 and 939",
          rc == 1 and "key drift" in o and "(2): 659, 939" in o and "--realign" in o, o[:400])
    rc, o = run("tl-apply", "--workdir", ".", "--ver", "v01", "--force", "--realign")
    check("--realign: still refuses, lists only the missing keys", rc == 1 and "missing 1: 659" in o and "missing 1: 939" in o
          and o.count("keys differ") == 2, o[:600])

    # renumbered rows, but the two missing lines re-translated and appended with their own keys -> --realign succeeds
    d2 = copy_fix("tl2"); CUR[0] = d2
    src_rows = {}
    for f in files:
        for ln in (d2 / "tl/v01" / f).read_text(encoding="utf-8").splitlines()[1:]:
            p = ln.split("\t"); src_rows[int(p[0])] = p
    j = 0
    for f, b in zip(files, blocks):
        o_ = ["key\tstart\tspeaker\tja\tprev_ja\ten\tnote"]
        for _ in b:
            if j < len(flat):
                o_.append("\t".join(flat[j])); j += 1
        (d2 / "tl/v01" / f).write_text("\n".join(o_) + "\n", encoding="utf-8")
    last = d2 / "tl/v01" / files[-1]
    with open(last, "a", encoding="utf-8") as fo:
        for k in (659, 939):
            fo.write("\t".join(src_rows[k]) + "\n")
    rc, o = run("tl-apply", "--workdir", ".", "--ver", "v01", "--force", "--realign")
    a = json.loads((d2 / "versions/v01_translated_cues.json").read_text())["cues"] if rc == 0 else []
    b_ = json.loads((FIX / "versions/v01_translated_cues.json").read_text())["cues"]
    check("--realign with the missing keys restored: same translation as the published one",
          rc == 0 and len(a) == len(b_) and all(x["en"] == y["en"] for x, y in zip(a, b_)), o[:500])

    # deleted row, keys kept: missing key listed exactly
    d3 = copy_fix("tl3"); CUR[0] = d3
    f0 = d3 / "tl/v01" / files[5]
    L = f0.read_text(encoding="utf-8").splitlines()
    gone = L[3].split("\t")[0]
    f0.write_text("\n".join(L[:3] + L[4:]) + "\n", encoding="utf-8")
    rc, o = run("tl-apply", "--workdir", ".", "--ver", "v01", "--force")
    check("deleted row with keys kept: missing key listed", rc == 1 and f"missing 1: {gone}" in o, o[:300])

    # ---------------- gate speaker carry-over
    d = copy_fix("gate")
    rc, o = run("gate", "v01", "--earlystart", "--promote", "--workdir", d)
    names_member = sum(1 for l in (d / "versions/v01.ass").read_text(encoding="utf-8-sig").splitlines()
                       if l.startswith("Dialogue:") and l.split(",")[4] == "Member")
    check("re-gate keeps speaker names (KIV4 re-gate scenario)", rc == 0 and names_member == 306 and "carry-over" in o, o[-300:])
    check("re-gated ASS byte-identical to published v01.ass",
          (d / "versions/v01.ass").read_bytes() == (FIX / "versions/v01.ass").read_bytes())
    root = d / (json.loads((d / "subs.json").read_text())["title"] + ".ass")
    check("promoted root ASS keeps speaker names", root.read_bytes() == (FIX / "versions/v01.ass").read_bytes())
    cj = json.loads((d / "versions/v01_cues.json").read_text())["cues"]
    check("cues.json keeps speaker names", sum(1 for c in cj if c.get("name") == "Member") == 306)
    bom = (d / "versions/v01.ass").read_bytes().startswith(b"\xef\xbb\xbf")
    check("BOM kept", bom)

    # mismatch: previous cues count differs -> refuse, ASS not left rebuilt without names
    d = copy_fix("gate2")
    cjp = d / "versions/v01_cues.json"
    data = json.loads(cjp.read_text()); data["cues"] = data["cues"][:-1]
    cjp.write_text(json.dumps(data, ensure_ascii=False))
    rc, o = run("gate", "v01", "--workdir", d)
    check("count mismatch with named cues: gate stops with a clear message", rc != 0 and "speaker carry-over" in o, o[-300:])
    check("...and leaves versions/v01.ass unchanged (names intact)",
          (d / "versions/v01.ass").read_bytes() == (FIX / "versions/v01.ass").read_bytes())

    # first gate: no previous cues.json -> unchanged behaviour
    d = copy_fix("gate3")
    (d / "versions/v01_cues.json").unlink()
    (d / "versions/v01.ass").unlink()
    rc, o = run("gate", "v01", "--workdir", d)
    check("first gate without previous cues.json runs as before", "carry-over" not in o and "GATE" in o, o[-300:])

    check("fixture untouched at end", snapshot(FIX) == before)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAIL: {FAILS}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
