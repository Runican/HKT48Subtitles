#!/usr/bin/env python3
"""Tests for tl-pack/tl-apply, set, handoff, status, diar-remap. Works on copies only.

  python3 tests/test_glue.py

Copies the two reference shows (without wavs) into /workspace/tmp/subs-test/tests/ and checks:
  - 261229 tl round trip == versions/v01_translated_cues.json (byte-identical), en_maps identical, edits.json equal
  - tl-apply refusals: blank EN, missing row, glossary reject, unknown speaker
  - set reproduces the 261229 post-edit files byte for byte from the pre-edit state; BOM kept; refusals
  - handoff/status run on both shows; status on a fresh workdir
"""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path

SUBS = "/home/box/shared/subs-pipeline/bin/subs"
SRC = {"a": Path("/workspace/work/hkt48_20261229_h6_mokugekisha_1230"), "b": Path("/workspace/work/hkt48_20261228_kiv4_kokoten")}
T = Path("/workspace/tmp/subs-test/tests")
FAILS = []


def run(*args, cwd):
    r = subprocess.run([SUBS, *args], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def copy(src, name):
    dst = T / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.wav", "*.flac"))
    return dst


def fill(D, ref, ja=False):
    import csv
    by = {str(c.get("cue_id")): c for c in json.load(open(ref))["cues"]}
    for p in sorted(D.glob("*.tsv")):
        if p.name.endswith("_glossary.tsv"):
            continue
        rows = list(csv.reader(open(p, encoding="utf-8"), delimiter="\t"))
        for r in rows[1:]:
            c = by[r[0]]; r[5] = c["en"]; notes = []
            if c["speaker"] != r[2]:
                notes.append("speaker=" + c["speaker"])
            if ja and c["text_ja"] != r[3]:
                notes.append("ja=" + c["text_ja"])
            r[6] = ";".join(notes)
        p.write_text("\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8")


def edit_row(D, key, **cols):
    import csv
    for p in D.glob("*.tsv"):
        if p.name.endswith("_glossary.tsv"):
            continue
        rows = list(csv.reader(open(p, encoding="utf-8"), delimiter="\t"))
        hit = False
        for r in rows[1:]:
            if r[0] == key:
                for k, v in cols.items():
                    r[{"en": 5, "note": 6}[k]] = v
                hit = True
        if hit:
            p.write_text("\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8")
            return
    raise KeyError(key)


def main():
    if T.exists():
        shutil.rmtree(T)
    T.mkdir(parents=True)
    live = {p: sha(p) for s in SRC.values() for p in s.rglob("*") if p.is_file() and p.suffix != ".wav"}

    # tl round trip on 261229
    W = copy(SRC["a"], "tl_a")
    ref = T / "ref_a_translated.json"; shutil.copy(W / "versions/v01_translated_cues.json", ref)
    refmaps = T / "ref_a_enmaps"; shutil.copytree(W / "en_maps", refmaps); shutil.copy(W / "edits.json", T / "ref_a_edits.json")
    rc, out = run("tl-pack", "--ver", "v01", cwd=W)
    check("tl-pack 261229", rc == 0 and (W / "tl/v01/manifest.json").exists(), out)
    fill(W / "tl/v01", ref)
    rc, out = run("tl-apply", "--ver", "v01", cwd=W)
    check("tl-apply refuses to overwrite without --force", rc != 0, out)
    rc, out = run("tl-apply", "--ver", "v01", "--force", cwd=W)
    got = W / "versions/v01_translated_cues.json"
    check("tl round trip byte-identical translated cues", rc == 0 and sha(got) == sha(ref), out)
    check("stitched translated identical", (W / "stitched_v01_translated.json").read_bytes() == got.read_bytes())
    rc, out = run("cues-diff", str(ref), str(got), cwd=W)
    check("cues-diff ZERO_DIFF", rc == 0 and "ZERO_DIFF" in out, out)
    check("en_maps identical", all((W / "en_maps" / p.name).read_bytes() == p.read_bytes() for p in refmaps.glob("*.tsv")))
    check("edits.json equal", json.load(open(W / "edits.json")) == json.load(open(T / "ref_a_edits.json")))

    # refusals
    edit_row(W / "tl/v01", "550", en="")
    rc, out = run("tl-apply", "--ver", "v01", "--force", cwd=W)
    check("blank EN refused", rc == 1 and "blank EN" in out, out)
    fill(W / "tl/v01", ref); edit_row(W / "tl/v01", "197", en="Yuuri!")
    rc, out = run("tl-apply", "--ver", "v01", "--force", cwd=W)
    check("glossary reject refused", rc == 1 and "REJECT" in out, out)
    fill(W / "tl/v01", ref); edit_row(W / "tl/v01", "195", note="speaker=Nobody Here")
    rc, out = run("tl-apply", "--ver", "v01", "--force", cwd=W)
    check("unknown note speaker refused", rc == 1 and "not in cast" in out, out)
    fill(W / "tl/v01", ref)
    p = W / "tl/v01/mc3_02.tsv"; L = p.read_text(encoding="utf-8").split("\n"); del L[3]; p.write_text("\n".join(L), encoding="utf-8")
    rc, out = run("tl-apply", "--ver", "v01", "--force", cwd=W)
    check("missing row refused", rc == 1 and "keys differ" in out, out)

    # set
    W = copy(SRC["a"], "set_a")
    root = W / f"{json.load(open(W / 'subs.json'))['title']}.ass"
    post = {p.name: p.read_bytes() for p in (W / "versions/v01_cues.json", W / "stitched_v01.json", W / "versions/v01.ass", root)}
    for t in ("0:00:11.22", "0:00:20.42", "0:00:24.25"):
        rc, out = run("set", "--ver", "v01", "--at", t, "--speaker", "Member", cwd=W)
        assert rc == 0, out
    f = T / "edits.tsv"
    f.write_text("at\tspeaker\tja\ten\n0:00:11.22\tYamakawa Maria\t=\t\n0:00:20.42\tYamakawa Maria\t\t=\n", encoding="utf-8")
    rc, out = run("set", "--ver", "v01", "--file", str(f), cwd=W)
    rc2, out2 = run("set", "--ver", "v01", "--at", "0:00:24.25", "--speaker", "Tsurukawa Nachi", cwd=W)
    same = all(p.read_bytes() == post[p.name] for p in (W / "versions/v01_cues.json", W / "stitched_v01.json", W / "versions/v01.ass", root))
    check("set reproduces the post-edit files byte for byte", rc == 0 and rc2 == 0 and same, out + out2)
    check("ASS BOM kept", (W / "versions/v01.ass").read_bytes().startswith(b"\xef\xbb\xbf") and root.read_bytes().startswith(b"\xef\xbb\xbf"))
    before = sha(W / "versions/v01.ass")
    r1 = run("set", "--ver", "v01", "--at", "0:00:11.22", "--speaker", "Mari-tan", cwd=W)[0]
    r2 = run("set", "--ver", "v01", "--at", "0:00:12.00", "--speaker", "Member", cwd=W)[0]
    r3 = run("set", "--ver", "v01", "--key", "3", "--en", " ", cwd=W)[0]
    check("set refuses bad speaker / missing cue / empty EN, writes nothing", r1 and r2 and r3 and sha(W / "versions/v01.ass") == before)
    check("set edits logged", len((W / "logs/set_edits.jsonl").read_text().splitlines()) == 6)

    # handoff + status
    for key, ver in (("a", "v01"), ("b", "v02")):
        W = copy(SRC[key], "hs_" + key)
        for kind in ("passd", "lore", "publish", "remap-diarizer"):
            rc, out = run("handoff", kind, "--ver", ver, cwd=W)
            check(f"handoff {kind} {SRC[key].name}", rc == 0 and "sha256" in out and "missing" not in out, out)
        rc, out = run("status", cwd=W)
        check(f"status {SRC[key].name}", rc == 0 and "next:" in out and len(out.splitlines()) <= 25, out)
    F = T / "fresh"; F.mkdir(); shutil.copy(SRC["a"] / "subs.json", F / "subs.json")
    rc, out = run("status", cwd=F)
    check("status fresh workdir", rc == 0 and "subs prep" in out, out)

    changed = [str(p) for p, h in live.items() if not p.exists() or sha(p) != h]
    check("live show files untouched", not changed, ", ".join(changed[:5]))
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
