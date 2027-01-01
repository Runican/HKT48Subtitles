"""build: first build of a version from the translation sheets.

Inputs (workdir): segments/<seg>/cues_ja.json, en_maps/<seg>.tsv (idx \\t Full Name \\t EN; `idx|DROP` style
drop = EN 'DROP'), optional edits.json ({"seg:idx": {start,end,ja,drop}, "_insert": [cue,...]}) and
inserts.tsv (start \\t end \\t name \\t JA \\t EN; seconds, original timeline).
Steps: stitch -> stock phrases ritual_ok -> tighten (voice-run trim of cues long for their JA)
-> merge an intro 'Thank you!' into the same speaker's next line when it runs straight on
-> cap 6.5 s, de-collide 80 ms, min reading time -> stitched_<ver>.json + versions/<ver>_cues.json
-> write_ass.py -> versions/<ver>_pre_onset.ass. Then `subs gate <ver> --promote`.
Refuses while any EN is TODO:/[WIP] unless --wip (never deliver a --wip build).
EN must be English: no leftover romaji/unglossed JA; never an EN phrasebook in show scripts.
"""
import argparse, json, os, re, sys, wave
from pathlib import Path
import numpy as np
from .common import Show, script, run, DEFAULT_STOCK

RIT = {"thank you!", "thank you", "yay!", "please take care of us today!", "please take care of me!", "please!",
       "please take care of us!"}


class Tight:
    """Voice-run tightening for cues stretched over cheers/BGM (autocorrelation voicing, 50 ms hop)."""
    def __init__(self, wav):
        w = wave.open(str(wav)); self.sr = w.getframerate()
        self.x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)

    def runs(self, a, b, hop=0.05, win=0.04):
        F, t, SR = [], a, self.sr
        while t < b:
            s = self.x[int(t * SR):int((t + win) * SR)].astype(np.float32) / 32768
            if len(s) < 8: break
            s = s - s.mean(); e = float(np.sqrt((s ** 2).mean()) + 1e-9)
            ac = np.correlate(s, s, "full")[len(s) - 1:]
            v = float(ac[int(SR / 500):int(SR / 120)].max() / (ac[0] + 1e-9)) if ac[0] > 0 else 0
            F.append((t, 20 * np.log10(e), v)); t += hop
        if not F: return []
        peak = max(f[1] for f in F); out, cur, miss = [], None, 0
        for t, db, v in F:
            if v >= 0.55 and db > peak - 25:
                cur = [t, t + hop] if cur is None else [cur[0], t + hop]; miss = 0
            elif cur:
                miss += 1
                if miss > 2:
                    if cur[1] - cur[0] >= 0.25: out.append(cur)
                    cur, miss = None, 0
        if cur and cur[1] - cur[0] >= 0.25: out.append(cur)
        return out

    def __call__(self, c):
        L = len(c["text_ja"].replace(" ", "")); d = c["end"] - c["start"]
        if d <= 2.0 or d <= 1.2 + 0.25 * L: return None
        r = self.runs(c["start"], c["end"])
        if not r: return None
        ns = round(max(c["start"], r[0][0] - 0.15), 3); ne = round(min(c["end"], r[-1][1] + 0.35), 3)
        if ne - ns < 0.6: ne = round(min(c["end"], ns + 0.6), 3)
        return None if (ns, ne) == (c["start"], c["end"]) else (ns, ne)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs build", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ver"); ap.add_argument("--workdir", default="."); ap.add_argument("--out")
    ap.add_argument("--wip", action="store_true"); ap.add_argument("--no-tighten", action="store_true")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out); W = sh.w; stock = sh.stock_re(); dstock = re.compile(DEFAULT_STOCK, re.I)
    allc, todo = [], []
    edits = json.load(open(W / "edits.json")) if (W / "edits.json").exists() else {}
    for slug, A, B in sh.segments:
        d = json.load(open(W / "segments" / slug / "cues_ja.json")); off = d["offset_sec"]
        en = {}
        for ln in open(W / "en_maps" / f"{slug}.tsv", encoding="utf-8"):
            if ln.strip():
                p = ln.rstrip("\n").split("\t"); en[int(p[0])] = (p[1], p[2])
        if len(en) != len(d["cues"]): sys.exit(f"{slug}: en {len(en)} != ja {len(d['cues'])}")
        for i, c in enumerate(d["cues"]):
            name, txt = en[i]; e = edits.get(f"{slug}:{i}", {})
            if txt == "DROP" or e.get("drop"): continue
            if txt.startswith("TODO") or "[WIP]" in txt: todo.append((slug, i, txt))
            allc.append({"start": round(e.get("start", c["start"] + off), 3), "end": round(e.get("end", c["end"] + off), 3),
                         "text_ja": e.get("ja", c["text_ja"]), "text": txt, "en": txt, "text_en": txt,
                         "name": name, "speaker": name, "seg": slug, "idx": i})
    if (W / "inserts.tsv").exists():
        for ln in open(W / "inserts.tsv", encoding="utf-8"):
            if not ln.strip() or ln.startswith("#"): continue
            s, e, name, ja, txt = ln.rstrip("\n").split("\t")
            if txt == "DROP": continue
            if txt.startswith("TODO"): todo.append(("insert", s, txt))
            allc.append({"start": float(s), "end": float(e), "text_ja": ja, "text": txt, "en": txt, "text_en": txt,
                         "name": name, "speaker": name, "seg": "insert"})
    for x in edits.get("_insert", []):
        y = dict(x); y.setdefault("en", y["text"]); y.setdefault("text_en", y["text"]); y.setdefault("speaker", y.get("name", "Member"))
        allc.append(y)
    allc.sort(key=lambda c: (c["start"], c.get("layer", 0)))
    for c in allc:
        t = c["text"].strip()
        if t.lower() in RIT or stock.match(t) or dstock.match(t): c["ritual_ok"] = True
    if not a.no_tighten:
        T = Tight(sh.audio); nt = 0
        for c in allc:
            if c.get("seg") == "insert" or c.get("no_tighten"): continue
            r = T(c)
            if r: c["start"], c["end"] = r; nt += 1
        print("tightened", nt)
    merged, nm = [], 0
    for c in allc:
        p = merged[-1] if merged else None
        if (p and p.get("seg") == "intro" and p["text"].lower() in ("thank you!", "thank you very much!") and p["name"] == c["name"]
                and p["name"] not in ("Member", "Crowd") and 0 <= c["start"] - p["end"] < 0.3 and c["end"] - p["start"] <= 6.5):
            p["end"] = c["end"]; p["text_ja"] += c["text_ja"]
            p["text"] = p["en"] = p["text_en"] = c["text"] if c["text"].lower().startswith("thank you") else p["text"] + " " + c["text"]
            if not c.get("ritual_ok"): p.pop("ritual_ok", None)
            nm += 1; continue
        merged.append(c)
    allc = merged; print("thank-you merges", nm)
    for c in allc:
        if c["end"] <= c["start"]: c["end"] = round(c["start"] + 0.4, 3)
        if c["end"] - c["start"] > 6.5: c["end"] = round(c["start"] + 6.5, 3)
    base = [c for c in allc if not c.get("overlap_ok")]
    for x, y in zip(base, base[1:]):
        if x["end"] > y["start"] - 0.08:
            x["end"] = round(y["start"] - 0.08 if y["start"] - 0.08 > x["start"] + 0.15 else y["start"] - 0.01, 3)
    for i, c in enumerate(base):
        need = len(c["text"]) / 17.0
        if c["end"] - c["start"] < need:
            lim = base[i + 1]["start"] - 0.08 if i + 1 < len(base) else sh.dur
            c["end"] = round(max(c["end"], min(c["start"] + need, lim, c["start"] + 6.5)), 3)
    if todo and not a.wip:
        print("TODO left:", len(todo)); [print(" ", t) for t in todo[:80]]; sys.exit(1)
    st = {"offset_sec": 0, "dur": sh.dur, "cues": allc, "title": sh.title}
    for p in (sh.out / f"stitched_{a.ver}.json", sh.out / "versions" / f"{a.ver}_cues.json"):
        json.dump(st, open(p, "w"), ensure_ascii=False, indent=1)
    out = sh.out / "versions" / f"{a.ver}_pre_onset.ass"
    run([sys.executable, script("write_ass.py"), sh.out / f"stitched_{a.ver}.json", "-o", out, "--offset", "0", "--title", sh.title])
    print("cues", len(allc), "todo", len(todo), "->", out, "| next: subs gate", a.ver, "--promote")
