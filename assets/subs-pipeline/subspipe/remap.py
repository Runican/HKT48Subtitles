"""remap <seg>: after re-ASR rebuilt segments/<seg>/cues_ja.json, carry existing EN onto the new indices.

Matches old ja_lists/<seg>.txt rows to new cues by time (<= 3 s) and JA similarity (>= 0.75).
Writes en_maps/<seg>.tsv, moves old sheets to en_maps/old/, refreshes ja_lists/<seg>.txt.
Unmatched new cues get 'TODO: NEW <JA>'; lost old lines are printed (check them before building).
"""
import argparse, difflib, glob, json, os, shutil
from .common import Show, tm, fmt


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs remap", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("seg"); ap.add_argument("--workdir", default=".")
    a = ap.parse_args(argv); sh = Show(a.workdir); W = str(sh.w); slug = a.seg
    old = {}
    for ln in open(f"{W}/ja_lists/{slug}.txt", encoding="utf-8"):
        p = ln.rstrip("\n").split("\t"); old[int(p[0])] = (tm(p[1]), p[3])
    tsvs = sorted(glob.glob(f"{W}/en_maps/{slug}_*.tsv")) + ([f"{W}/en_maps/{slug}.tsv"] if os.path.exists(f"{W}/en_maps/{slug}.tsv") else [])
    en = {}
    for f in tsvs:
        for ln in open(f, encoding="utf-8"):
            if ln.strip():
                p = ln.rstrip("\n").split("\t"); en[int(p[0])] = (p[1], p[2])
    d = json.load(open(f"{W}/segments/{slug}/cues_ja.json")); off = d["offset_sec"]
    used, out, nnew = set(), [], 0
    for i, c in enumerate(d["cues"]):
        t, ja = c["start"] + off, c["text_ja"]; best, bs = None, 0
        for k, (ot, oj) in old.items():
            if k in used or k not in en or abs(ot - t) > 3: continue
            r = 1.0 if oj == ja else difflib.SequenceMatcher(None, oj, ja).ratio(); sc = r - abs(ot - t) * 0.05
            if r >= 0.75 and sc > bs: best, bs = k, sc
        if best is not None:
            used.add(best); name, txt = en[best]
            if old[best][1] != ja: print(f"CHANGED {i} {old[best][1]!r} -> {ja!r} :: {txt}")
            out.append((i, name, txt))
        else:
            nnew += 1; out.append((i, "Member", f"TODO: NEW {ja}"))
    lost = [k for k in en if k not in used and en[k][1] != "DROP"]
    for k in lost: print(f"LOST old {k} {old.get(k)} :: {en[k]}")
    os.makedirs(f"{W}/en_maps/old", exist_ok=True)
    for f in tsvs: shutil.move(f, f"{W}/en_maps/old/" + os.path.basename(f) + f".{len(os.listdir(W + '/en_maps/old'))}")
    with open(f"{W}/en_maps/{slug}.tsv", "w", encoding="utf-8") as o:
        for i, n, t in out: o.write(f"{i}\t{n}\t{t}\n")
    with open(f"{W}/ja_lists/{slug}.txt", "w") as o:
        for i, c in enumerate(d["cues"]): o.write(f"{i}\t{fmt(c['start'] + off)}\t{c['end'] - c['start']:.1f}\t{c['text_ja']}\n")
    print(f"{slug}: {len(out)} cues, new {nnew}, lost {len(lost)}")
