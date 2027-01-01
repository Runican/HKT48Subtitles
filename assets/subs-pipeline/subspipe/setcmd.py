"""set: small post-gate edits applied consistently to every copy of a version.

  subs set --ver V (--at H:MM:SS.cc | --key K) [--speaker NAME] [--ja TEXT] [--en TEXT] [--dry-run]
  subs set --ver V --file EDITS.tsv [--dry-run]

EDITS.tsv columns (header required): at | key, speaker, ja, en   ('=' or empty = keep; '#' comments).
--at matches the cue whose start equals the time within 0.01 s; --key matches cue_id (or idx).
Refuses missing or ambiguous matches, speakers outside the show cast (+ Member/Crowd/Unknown), and
empty EN. Updates stitched_<ver>.json, versions/<ver>_cues.json, versions/<ver>.ass and the promoted
root '<title>.ass' when it is byte-identical to versions/<ver>.ass. ASS bytes keep their BOM and line
endings; only the Name / Text fields of the matched Dialogue lines change. Appends each edit to
logs/set_edits.jsonl and prints old -> new plus the new sha256 of every file written.
Timings are never changed (use apply-review / the gate for that).
"""
from __future__ import annotations
import argparse, csv, datetime, hashlib, json, os, sys
from pathlib import Path
from .common import fmt, tm
from . import viewdata as V

KEEP = ("", "=", None)


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def parse_time(s):
    s = str(s).strip()
    return tm(s) if ":" in s else float(s)


def load_edits(a):
    E = []
    if a.file:
        with open(a.file, encoding="utf-8-sig", newline="") as f:
            rows = [r for r in csv.reader(f, delimiter="\t") if r and not r[0].startswith("#")]
        if not rows or not ({"at", "key"} & set(h.strip() for h in rows[0])):
            raise SystemExit("--file needs a header with 'at' or 'key' (plus speaker, ja, en)")
        hdr = [h.strip() for h in rows[0]]
        for r in rows[1:]:
            d = dict(zip(hdr, r))
            E.append(dict(at=(d.get("at") or "").strip(), key=(d.get("key") or "").strip(),
                          speaker=d.get("speaker"), ja=d.get("ja"), en=d.get("en")))
    if a.at or a.key:
        E.append(dict(at=a.at or "", key=a.key or "", speaker=a.speaker, ja=a.ja, en=a.en))
    if not E:
        raise SystemExit("nothing to edit: give --at/--key or --file")
    for e in E:
        if bool(e["at"]) == bool(e["key"]):
            raise SystemExit(f"each edit needs exactly one of --at / --key: {e}")
        for k in ("speaker", "ja", "en"):
            if isinstance(e[k], str):
                e[k] = e[k].strip() if k == "speaker" else e[k]
        if all(e[k] in KEEP for k in ("speaker", "ja", "en")):
            raise SystemExit(f"edit changes nothing: {e}")
        if e["en"] not in KEEP and not e["en"].strip():
            raise SystemExit(f"empty EN refused: {e}")
        if e["ja"] not in KEEP and not e["ja"].strip():
            raise SystemExit(f"empty JA refused: {e}")
    return E


def find(C, e):
    if e["key"]:
        hits = [i for i, c in enumerate(C) if str(c.get("cue_id", "")) == e["key"]]
        if not hits:
            hits = [i for i, c in enumerate(C) if str(c.get("idx", "")) == e["key"]]
        what = f"key {e['key']}"
    else:
        t = parse_time(e["at"])
        hits = [i for i, c in enumerate(C) if abs(float(c["start"]) - t) <= 0.01 + 1e-9]
        what = f"start {e['at']}"
    if len(hits) != 1:
        raise SystemExit(f"{what}: {'no cue' if not hits else str(len(hits)) + ' cues'} matched"
                         + (f" ({', '.join(fmt(C[i]['start']) for i in hits)})" if hits else ""))
    return hits[0]


def ass_parse(b):
    bom = b.startswith(b"\xef\xbb\xbf")
    text = b[3:].decode("utf-8") if bom else b.decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    return bom, nl, text.split(nl)


def ass_build(bom, lines, nl):
    return (b"\xef\xbb\xbf" if bom else b"") + nl.join(lines).encode("utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs set", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ver", required=True); ap.add_argument("--workdir", default=".")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--at", help="cue start time H:MM:SS.cc (tolerance 0.01 s)")
    g.add_argument("--key", help="cue_id (or idx)")
    ap.add_argument("--speaker"); ap.add_argument("--ja"); ap.add_argument("--en")
    ap.add_argument("--file", help="TSV of several edits (at/key, speaker, ja, en)")
    ap.add_argument("--dry-run", action="store_true", help="show the changes, write nothing")
    a = ap.parse_args(argv)
    if a.file and (a.at or a.key or a.speaker or a.ja or a.en):
        raise SystemExit("--file cannot be combined with --at/--key/--speaker/--ja/--en")
    sh = V.ReadShow(a.workdir); W = sh.w
    E = load_edits(a)
    cast = set(V.cast_names(sh)) | {"Member", "Crowd", "Unknown"}
    for e in E:
        if e["speaker"] not in KEEP and e["speaker"] not in cast:
            raise SystemExit(f"speaker {e['speaker']!r} is not in the show cast (+ Member/Crowd/Unknown)")

    cj = W / "versions" / f"{a.ver}_cues.json"; st = W / f"stitched_{a.ver}.json"; ass = W / "versions" / f"{a.ver}.ass"
    if not cj.exists():
        raise SystemExit(f"{cj} not found")
    files = {}
    for p in (cj, st):
        if p.exists():
            files[p] = p.read_bytes()
    C = json.loads(files[cj].decode("utf-8-sig"))["cues"]
    S = json.loads(files[st].decode("utf-8-sig"))["cues"] if st in files else None
    if S is not None and len(S) != len(C):
        raise SystemExit(f"{st.name} has {len(S)} cues, {cj.name} has {len(C)}; refusing")
    A = None
    if ass.exists():
        files[ass] = ass.read_bytes()
        A = ass_parse(files[ass])
        dl = [k for k, l in enumerate(A[2]) if l.startswith("Dialogue:")]
        if len(dl) != len(C):
            raise SystemExit(f"{ass.name} has {len(dl)} Dialogue lines, {cj.name} has {len(C)}; refusing")
    root = W / f"{sh.title}.ass"
    root_same = root.exists() and ass.exists() and root.read_bytes() == files[ass]

    log, plan = [], []
    for e in E:
        i = find(C, e)
        c = C[i]
        if S is not None:
            s = S[i]
            if abs(s["start"] - c["start"]) > 0.011 or (s.get("text_ja") != c.get("text_ja")):
                raise SystemExit(f"cue {i}: {st.name} and {cj.name} disagree; refusing")
        if A is not None:
            p = A[2][dl[i]].split(",", 9)
            if abs(tm(p[1]) - c["start"]) > 0.011:
                raise SystemExit(f"cue {i}: {ass.name} line starts at {p[1]}, cues say {fmt(c['start'])}; refusing")
        ch = {}
        if e["speaker"] not in KEEP and e["speaker"] != c.get("speaker"):
            ch["speaker"] = (c.get("speaker"), e["speaker"])
        if e["ja"] not in KEEP and e["ja"] != c.get("text_ja"):
            ch["ja"] = (c.get("text_ja"), e["ja"])
        if e["en"] not in KEEP and e["en"] != (c.get("en") or c.get("text")):
            ch["en"] = (c.get("en") or c.get("text"), e["en"])
        if not ch:
            print(f"{fmt(c['start'])}: already as requested, no change"); continue
        plan.append((i, ch))
        print(f"{fmt(c['start'])} key={c.get('cue_id', i)}:")
        for k, (o, n) in ch.items():
            print(f"  {k}: {o!r} -> {n!r}")
    if not plan:
        print("nothing changed"); return
    if a.dry_run:
        print("dry run: nothing written"); return

    for i, ch in plan:
        for cues in ([C] + ([S] if S is not None else [])):
            c = cues[i]
            if "speaker" in ch:
                c["speaker"] = c["name"] = ch["speaker"][1]
            if "ja" in ch:
                c["text_ja"] = ch["ja"][1]
            if "en" in ch:
                for k in ("text", "en", "text_en"):
                    if k in c or k == "text":
                        c[k] = ch["en"][1]
        if A is not None:
            p = A[2][dl[i]].split(",", 9)
            if "speaker" in ch:
                p[4] = ch["speaker"][1]
            if "en" in ch:
                p[9] = ch["en"][1].replace("\n", "\\N")
            A[2][dl[i]] = ",".join(p)
    new = {}
    for p in (cj, st):
        if p in files:
            d = json.loads(files[p].decode("utf-8-sig"))
            d["cues"] = C if p == cj else S
            new[p] = json.dumps(d, ensure_ascii=False, indent=1).encode("utf-8")
    if A is not None:
        new[ass] = ass_build(A[0], A[2], A[1])
        if root_same:
            new[root] = new[ass]
    for p, b in new.items():
        tmp = p.with_name(p.name + ".set_tmp")
        tmp.write_bytes(b); os.chmod(tmp, p.stat().st_mode & 0o777); os.replace(tmp, p)
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    (W / "logs").mkdir(exist_ok=True)
    with open(W / "logs" / "set_edits.jsonl", "a", encoding="utf-8") as f:
        for i, ch in plan:
            f.write(json.dumps(dict(time=now, ver=a.ver, cue=i, key=C[i].get("cue_id"), start=fmt(C[i]["start"]),
                                    changes={k: dict(old=o, new=n) for k, (o, n) in ch.items()},
                                    files=[str(p.relative_to(W)) for p in new]), ensure_ascii=False) + "\n")
    print(f"wrote {len(plan)} edit(s); logged to logs/set_edits.jsonl")
    for p in new:
        print(f"  sha256 {sha_b(new[p])}  {p.relative_to(W)}")
    if root.exists() and not root_same and ass in new:
        print(f"  note: root {root.name} differs from versions/{a.ver}.ass and was left unchanged")
    if A is not None:
        print(f"  ASS BOM {'kept' if A[0] else 'absent (kept absent)'}; line endings {'CRLF' if A[1] == chr(13) + chr(10) else 'LF'}")
