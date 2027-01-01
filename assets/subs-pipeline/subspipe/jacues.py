"""ja-cues: stitch Japanese cues (no EN) into versions/<ver>_cues.json.

For the pre-translation / Diarizer handoff. Does not write an ASS and does not require en_maps.
Keeps verified crop times: no tighten, cap, de-collide, or thank-you merge (those belong to `subs build`).

  segments/<seg>/cues_ja.json
  + edits.json  ({"seg:idx": {start,end,ja,drop}, "_insert": [cue,...]} — start/end are on the original timeline)
  + inserts.tsv (start \\t end \\t name \\t JA [\\t EN ignored])
  -> versions/<ver>_cues.json  and  stitched_<ver>.json

Inserts are assigned to the talk segment that contains their start. A cue that overlaps another
is marked overlap_ok (stacked later; not merged).
"""
import argparse, json
from pathlib import Path
from .common import Show, fmt

def _name(n):
    n = (n or "").strip()
    return "Member" if n in ("", "Generic") else n


def load_edits(W: Path):
    p = W / "edits.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def load_inserts_tsv(W: Path):
    p = W / "inserts.tsv"
    out = []
    if not p.exists():
        return out
    for ln in p.read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        parts = ln.rstrip("\n").split("\t")
        if len(parts) < 4:
            raise SystemExit(f"inserts.tsv needs start,end,name,JA: {ln}")
        s, e, name, ja = parts[0], parts[1], parts[2], parts[3]
        out.append({"start": float(s), "end": float(e), "text_ja": ja, "name": name or "Member"})
    return out


def seg_at(segments, t):
    for n, a, b in segments:
        if a - 1e-6 <= t < b + 1e-6:
            return n
    # allow a cue ending on the segment end
    for n, a, b in segments:
        if a - 1e-6 <= t <= b + 1e-6:
            return n
    return "insert"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs ja-cues", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ver")
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out)
    W = sh.w
    edits = load_edits(W)
    allc, n_edit, n_drop = [], 0, 0
    for slug, off, end in sh.segments:
        p = W / "segments" / slug / "cues_ja.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        for i, c in enumerate(d["cues"]):
            e = edits.get(f"{slug}:{i}", {})
            if e.get("drop"):
                n_drop += 1
                continue
            rec = {
                "start": round(float(e.get("start", c["start"] + off)), 3),
                "end": round(float(e.get("end", c["end"] + off)), 3),
                "text_ja": e.get("ja", c.get("text_ja") or ""),
                "text": "",
                "en": "",
                "text_en": "",
                "name": _name(c.get("name") or c.get("speaker")),
                "speaker": _name(c.get("speaker") or c.get("name")),
                "seg": slug,
                "src_idx": i,
                "source": "edit" if e else "asr",
            }
            if e:
                n_edit += 1
            allc.append(rec)
    inserted = list(edits.get("_insert") or []) + load_inserts_tsv(W)
    # de-dup identical start/end/ja from _insert + tsv
    seen = set()
    n_ins = 0
    for x in inserted:
        rec = {
            "start": round(float(x["start"]), 3),
            "end": round(float(x["end"]), 3),
            "text_ja": x.get("text_ja") or x.get("ja") or "",
            "text": "",
            "en": "",
            "text_en": "",
            "name": _name(x.get("name")),
            "speaker": _name(x.get("speaker") or x.get("name")),
            "seg": x.get("seg") or seg_at(sh.segments, float(x["start"])),
            "source": "insert",
        }
        if x.get("overlap_ok"):
            rec["overlap_ok"] = True
        key = (rec["start"], rec["end"], rec["text_ja"])
        if key in seen:
            continue
        seen.add(key)
        allc.append(rec)
        n_ins += 1
    allc.sort(key=lambda c: (c["start"], c["end"], c.get("source") != "insert"))
    # mark overlaps (keep both; later cue gets overlap_ok)
    for i, c in enumerate(allc):
        if c["end"] <= c["start"]:
            c["end"] = round(c["start"] + 0.4, 3)
        for p in allc[:i]:
            if c["start"] < p["end"] - 0.02 and c["end"] > p["start"] + 0.02:
                c["overlap_ok"] = True
                break
        c["idx"] = i
        c["cue_id"] = str(i)
    st = {"title": sh.title, "offset_sec": 0, "dur": sh.dur, "version": a.ver,
          "cues": allc}
    for p in (sh.out / f"stitched_{a.ver}.json", sh.out / "versions" / f"{a.ver}_cues.json"):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ja-cues {a.ver}: {len(allc)} cues (edits {n_edit}, inserts {n_ins}, dropped {n_drop}) -> {sh.out / 'versions' / (a.ver + '_cues.json')}")
    for n, s, e in sh.segments:
        k = sum(1 for c in allc if c["seg"] == n)
        n_in = sum(1 for c in allc if c["seg"] == n and c.get("source") == "insert")
        print(f"  {n}: {k}" + (f" (+{n_in} insert)" if n_in else ""))
