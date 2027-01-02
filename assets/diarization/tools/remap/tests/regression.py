#!/usr/bin/env python3
"""Regression for the fixed remap command.

Runs remap.py into /workspace/work/diarizer_remap_regress/<case>/ (never into a show folder) and
compares the outputs with the delivered files. Show folders are hashed before and after.

  /workspace/work/.venv_diar/bin/python tests/regression.py [--cases 261228_v02,...]
"""
import argparse, csv, hashlib, json, subprocess, sys, time
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "remap.py"
PY = "/workspace/work/.venv_diar/bin/python"
W = Path("/workspace/work")
OUT = W / "diarizer_remap_regress"
S28 = W / "hkt48_20261228_kiv4_kokoten"

CASES = [
    # name, show, to, from, extra args, reference suffix note
    dict(name="261228_v02", show="hkt48_20261228_kiv4_kokoten", to="v02", frm="v01", extra=[]),
    dict(name="261228_v01_replay", show="hkt48_20261228_kiv4_kokoten", to="v01", frm="passd",
         extra=["--replay-embeddings", str(S28 / "diarization/remap_v01_work/reembed_v01.json"),
                "--overlap-rescore", "never"],
         note="261228 audio is gone; re-embedded cues use the embeddings saved by the delivered remap"),
    dict(name="261228_v01", show="hkt48_20261228_kiv4_kokoten", to="v01", frm="passd", extra=[], dry_if_no_audio=True),
    dict(name="261229_v01", show="hkt48_20261229_h6_mokugekisha_1230", to="v01", frm="passd", extra=[]),
    dict(name="261229_v02", show="hkt48_20261229_h6_mokugekisha_1230", to="v02", frm="v01", extra=[],
         exact={"speaker_hints": "4c2a8a2cc7c0675d49cb1ca507ef67a21b76b958744a3591380d7209b8024dee",
                "possible_overlaps": "a8d6d51219504d7a113f453a7f5a51768a7cb6b92669152f1c01f77d538b869a"},
         verdict="NEEDS DIARIZER: yes: 1 medium disagreement"),
    dict(name="261227_v01", show="hkt48_20261227_h6_mokugekisha", to="v01", frm="passd", extra=[]),
    dict(name="261227_v02", show="hkt48_20261227_h6_mokugekisha", to="v02", frm="v01", extra=[]),
    dict(name="261226_v01", show="hkt48_20261226_kiv4_kokoten", to="v01", frm="passd", extra=[]),
    dict(name="261226_v02", show="hkt48_20261226_kiv4_kokoten", to="v02", frm="v01", extra=[]),
    dict(name="250228_v01", show="hkt48_20250228_kiv4_kokoten", to="v01", frm="passd", extra=[]),
]

# Known, explained differences: (case, file, row start) -> cause
KNOWN = {
    ("261228_v02", "possible_overlaps", "0:33:16.15"): "delivered v02 overlaps were written with csv.writer quoting; tool writes plain TSV like every other delivered overlap file",
    ("261228_v02", "possible_overlaps", "1:08:32.94"): "csv.writer quoting in the delivered file",
    ("261228_v02", "possible_overlaps", "1:08:39.20"): "csv.writer quoting in the delivered file",
    ("261228_v02", "possible_overlaps", "1:43:24.10"): "csv.writer quoting in the delivered file",
    ("261228_v01_replay", "speaker_hints", "1:06:25.32"): "versions/v01 was re-saved after sign-off with tag Nagano Rara; signed-off hints say Member (tool output equals speaker_hints_v01_publish.tsv)",
    ("261228_v01_replay", "possible_overlaps", "0:36:26.24"): "overlap rescoring skipped (no audio); delivered rescored this retimed flag",
    ("261228_v01_replay", "possible_overlaps", "1:06:25.32"): "overlap rescoring skipped (no audio) and post-sign-off tag change",
    ("261229_v01", "speaker_hints", "0:00:11.22"): "versions/v01 re-saved after the remap (14:22 vs 14:21): zenza tags Member -> guest names",
    ("261229_v01", "speaker_hints", "0:00:20.42"): "versions/v01 re-saved after the remap",
    ("261229_v01", "speaker_hints", "0:00:24.25"): "versions/v01 re-saved after the remap",
    ("261227_v01", "speaker_hints", "0:22:24.24"): "older remap re-embedded this unchanged unsure All cue and filled scores that Pass D left blank; settled rule carries unchanged unsure cues",
    ("261227_v01", "possible_overlaps", "1:24:24.95"): "older remap did not rescore the retimed flag; newer 261228/261229 convention rescores it (weak)",
    ("261227_v02", "possible_overlaps", "1:53:41.66"): "older overlap check ranked against a population that rescored every changed/added cue; 261228/261229 method keeps saved scores for unflagged cues; weak either way",
    ("261226_v02", "speaker_hints", "0:32:18.63"): "delivered remap re-embedded this end extension because it judged that the extension recovered speech; settled rule carries medium end extensions (reading-time)",
    ("261226_v02", "speaker_hints", "0:05:08.84"): "guest centroid rebuilt from the current repo bank differs slightly from the 261226 snapshot (3 Pass D zenza rows reproduce with +-0.005)",
    ("261226_v02", "speaker_hints", "0:05:10.46"): "guest centroid rebuilt from the current repo bank differs slightly",
    ("261226_v02", "speaker_hints", "0:05:11.58"): "guest centroid rebuilt from the current repo bank differs slightly",
    ("261226_v02", "speaker_hints", "0:05:14.32"): "guest centroid rebuilt from the current repo bank differs slightly",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rd(p):
    return list(csv.reader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))


def unquote(v):
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return v[1:-1].replace('""', '"')
    return v


def show_hashes(S):
    out = {}
    for sub in ("versions", "diarization"):
        for p in sorted((S / sub).rglob("*")):
            if p.is_file():
                out[str(p)] = sha(p)
    return out


def compare(mine, ref, kind):
    A, B = rd(mine), rd(ref)
    cols = min(len(A[0]), len(B[0]))
    res = dict(rows_mine=len(A) - 1, rows_ref=len(B) - 1, cols_mine=len(A[0]), cols_ref=len(B[0]),
               byte_identical=sha(mine) == sha(ref), sha_mine=sha(mine), sha_ref=sha(ref),
               hint_conf_disagree=0, max_score_diff=0.0, diffs=[], content_identical_unquoted=True)
    for a, b in zip(A[1:], B[1:]):
        if kind == "speaker_hints" and a[5:7] != b[5:7]:
            res["hint_conf_disagree"] += 1
        for k in ((7, 8) if kind == "speaker_hints" else ()):
            if a[k] and b[k]:
                res["max_score_diff"] = max(res["max_score_diff"], abs(float(a[k]) - float(b[k])))
        d = [k for k in range(cols) if a[k] != b[k]]
        if d:
            res["diffs"].append(dict(start=a[0], columns=[A[0][k] for k in d], mine_ref=[(a[k], b[k]) for k in d]))
        if [unquote(x) for x in a[:cols]] != [unquote(x) for x in b[:cols]]:
            res["content_identical_unquoted"] = False
    if len(A) != len(B):
        res["content_identical_unquoted"] = False
    res["max_score_diff"] = round(res["max_score_diff"], 4)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="")
    a = ap.parse_args()
    want = set(a.cases.split(",")) if a.cases else None
    OUT.mkdir(parents=True, exist_ok=True)
    report = []
    before = {}
    for c in CASES:
        if want and c["name"] not in want:
            continue
        S = W / c["show"]
        before.setdefault(c["show"], show_hashes(S))
        od = OUT / c["name"]
        cmd = [PY, str(TOOL), "--show", str(S), "--to", c["to"], "--from", c["frm"], "--out", str(od), "--force"]
        t = time.time()
        r = subprocess.run(cmd + c["extra"], capture_output=True, text=True)
        el = round(time.time() - t, 2)
        entry = dict(case=c["name"], cmd=" ".join(cmd[1:] + c["extra"]), exit=r.returncode, wall_s=el,
                     stdout_lines=len(r.stdout.splitlines()), note=c.get("note"))
        if r.returncode == 3:
            d = subprocess.run(cmd[:1] + cmd[1:-1] + ["--dry-run"] if False else
                               [PY, str(TOOL), "--show", str(S), "--to", c["to"], "--from", c["frm"], "--dry-run"],
                               capture_output=True, text=True)
            entry["status"] = "missing audio"
            entry["dry_run"] = d.stdout
            report.append(entry)
            print(f"{c['name']}: missing audio (exit 3)\n{d.stdout}")
            continue
        if r.returncode != 0:
            entry["status"] = "error"
            entry["stderr"] = r.stderr[-2000:]
            report.append(entry)
            print(f"{c['name']}: ERROR\n{r.stderr[-2000:]}")
            continue
        D = S / "diarization"
        for kind in ("speaker_hints", "possible_overlaps"):
            ref = D / f"{kind}_{c['to']}.tsv"
            mine = od / f"{kind}_{c['to']}.tsv"
            if not ref.exists() or not mine.exists():
                continue
            cmp = compare(mine, ref, kind)
            for d in cmp["diffs"]:
                d["cause"] = KNOWN.get((c["name"], kind, d["start"]), "UNEXPLAINED")
            cmp["unexplained"] = [d for d in cmp["diffs"] if d["cause"] == "UNEXPLAINED"]
            entry[kind] = cmp
        if c.get("exact"):
            bad_expect = []
            for kind, expected in c["exact"].items():
                mine = od / f"{kind}_{c['to']}.tsv"
                if not mine.exists() or sha(mine) != expected:
                    bad_expect.append(f"{kind} does not match expected sha256 {expected}")
            last = r.stdout.splitlines()[-1] if r.stdout.splitlines() else ""
            if c.get("verdict") and last != c["verdict"]:
                bad_expect.append(f"verdict {last!r}, expected {c['verdict']!r}")
            entry["expectation_failures"] = bad_expect
        fh = od / f"speaker_hints_review_fullname_{c['to']}.tsv"
        entry["fullname_identical_to_hints"] = fh.exists() and sha(fh) == sha(od / f"speaker_hints_{c['to']}.tsv")
        report.append(entry)
        print(f"== {c['name']} exit {r.returncode} wall {el}s stdout {entry['stdout_lines']} lines; "
              f"fullname==hints {entry['fullname_identical_to_hints']}")
        for kind in ("speaker_hints", "possible_overlaps"):
            if kind in entry:
                x = entry[kind]
                print(f"   {kind}: byte_identical={x['byte_identical']} content_identical(unquoted)="
                      f"{x['content_identical_unquoted']} hint/conf disagreements={x['hint_conf_disagree']} "
                      f"max score diff={x['max_score_diff']} differing rows={len(x['diffs'])} "
                      f"unexplained={len(x['unexplained'])}")
                for d in x["diffs"]:
                    print(f"      {d['start']} {d['columns']} {d['mine_ref']} -> {d['cause']}")
        for failure in entry.get("expectation_failures", []):
            print(f"   EXPECTATION FAILED: {failure}")
        if r.stdout.splitlines():
            print("   " + r.stdout.splitlines()[-1])
    changed = []
    for show, h in before.items():
        now = show_hashes(W / show)
        changed += [p for p in set(h) | set(now) if h.get(p) != now.get(p)]
    print("show folders unchanged:" , not changed, changed[:5])
    (OUT / "regression_report.json").write_text(json.dumps(dict(report=report, show_files_changed=changed),
                                                           ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [e["case"] for e in report if any(e.get(k, {}).get("unexplained") for k in ("speaker_hints", "possible_overlaps"))]
    failed = [e["case"] for e in report if e.get("expectation_failures")]
    print("cases with unexplained differences:", bad or "none")
    return 1 if bad or changed or failed else 0


if __name__ == "__main__":
    sys.exit(main())
