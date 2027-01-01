"""glossary-view: compact glossary entries for this show's cast and the terms in its cues.

Prints one TSV line per relevant entry; read-only. Locked and reject values are preserved in full.
Default text: latest versions/vNN_cues.json, else cues_ja.json / segments/*/cues_ja.json.
"""
from __future__ import annotations
import argparse, json, re, unicodedata
from pathlib import Path
from .common import GLOSSARY
from . import viewdata as V


def fold(s):
    return V.kana(unicodedata.normalize("NFKC", str(s or "")).lower())


def is_hira(s):
    return bool(re.fullmatch(r"[ぁ-ゖー]+", s))


class Matcher:
    def __init__(self, texts):
        self.lines = [fold(t) for t in texts if t]
        self.blob = "\n".join(self.lines)

    def has(self, term):
        t = fold(term).strip()
        if not t or t not in self.blob:
            return False
        if re.fullmatch(r"[a-z0-9][a-z0-9 ._'&+-]*", t):
            return bool(re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", self.blob))
        # Short or common hiragana aliases are ambiguous inside longer words.
        if len(t) == 1 or (len(t) <= 2 and is_hira(t)):
            pat = re.escape(t)
            for line in self.lines:
                if t not in line:
                    continue
                if V.norm(line) == V.norm(t):
                    return True
                if re.search(pat + r"(?:ちゃん|さん|くん|様|さま|先輩)", line):
                    return True
                if len(t) == 2 and re.search(r"(?:^|[、。！？!?「」\s])" + pat + r"(?:$|[、。！？!?「」\s]|です|は|が|も|の)", line):
                    return True
            return False
        return True


def cast_match(e, cast):
    names = {fold(e.get("en_full")), fold(e.get("en")), fold(e.get("id"))} - {""}
    ja = {fold(x) for x in V.aslist(e.get("ja"))}
    for m in cast:
        f = fold(m)
        if e.get("type") == "member" and (f in names or f in ja):
            return True
        if e.get("type") == "nick" and f == fold(e.get("en_full")):
            return True
    return False


def reject_terms(e):
    """Plain Japanese rejected spellings can identify an ASR trap in the cue text."""
    out = []
    for r in V.aslist(e.get("reject")):
        r = r.strip()
        if len(r) >= 2 and re.fullmatch(r"[\u3040-\u30ff\u4e00-\u9fffー]+", r):
            out.append(r)
    return out


def select(entries, cast, texts):
    m = Matcher(texts)
    out = []
    for e in entries:
        inc = cast_match(e, cast)
        terms = V.aslist(e.get("ja")) + V.aslist(e.get("catch_ja")) + reject_terms(e)
        hit = any(m.has(t) for t in terms)
        if not hit:
            # English full names occasionally appear in ASR text.
            full = str(e.get("en_full") or "")
            if e.get("type") == "member" and full and re.search(r"[A-Za-z]", full):
                hit = m.has(full)
        if inc or hit:
            out.append((e, "cast+text" if inc and hit else "cast" if inc else "text"))
    return out


def render(e, why, notes=True):
    fields = [
        V.clean(e.get("id", ""), 1000),
        V.clean(e.get("type", ""), 1000),
        "LOCKED" if e.get("locked") else "",
        why,
        V.clean(" / ".join(V.aslist(e.get("ja"))), 10000),
        V.clean(e.get("en", ""), 10000),
    ]
    extra = []
    if e.get("en_full") and e.get("en_full") != e.get("en"):
        extra.append("full=" + str(e["en_full"]))
    for k in ("reject", "avoid", "en_alt", "catch_ja", "catch_en", "fuu_beat_en", "status_note"):
        vals = V.aslist(e.get(k))
        if vals:
            extra.append(k + "=" + " | ".join(vals))
    note = str(e.get("note") or "")
    if notes and note:
        extra.append("note=" + note)
    fields.append(V.clean("; ".join(extra), 100000))
    return "\t".join(fields)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs glossary-view", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--seg", action="append", help="only match text in this segment (repeatable); cast entries remain included")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--cues", help="explicit cues JSON")
    g.add_argument("--ver", help="version whose versions/<ver>_cues.json to match")
    ap.add_argument("--glossary", help="glossary JSON (default: subs.json glossary, else repo assets/hkt48/glossary.json)")
    ap.add_argument("--matched-only", action="store_true", help="omit cast entries that do not occur in the selected text")
    ap.add_argument("--no-notes", action="store_true", help="omit notes (locked/reject/avoid are still shown)")
    a = ap.parse_args(argv)
    sh = V.ReadShow(a.workdir)
    gp = Path(a.glossary) if a.glossary else Path(sh.cfg.get("glossary") or GLOSSARY)
    if not gp.is_absolute() and not gp.exists():
        gp = sh.w / gp
    entries = V.glossary_entries(gp)
    cs, src = V.default_cues(sh, a.ver, a.cues, prefer_latest=True)
    if a.seg:
        known = {n for n, _, _ in V.segments(sh)} | {c.get("seg") for c in cs}
        bad = [s for s in a.seg if s not in known]
        if bad:
            ap.error(f"unknown segment(s): {', '.join(bad)}")
        cs = [c for c in cs if any(V.in_segment(sh, c, s) for s in a.seg)]
    texts = []
    for c in cs:
        texts.append(V.ja(c))
        if c.get("text_ja_asr") and c.get("text_ja_asr") != V.ja(c):
            texts.append(str(c["text_ja_asr"]))
    cast = V.cast_names(sh)
    rows = select(entries, cast, texts)
    if a.matched_only:
        rows = [(e, w) for e, w in rows if w != "cast"]
    lines = ["id\ttype\tlock\tmatch\tja\ten\tdetails"]
    lines += [render(e, w, notes=not a.no_notes) for e, w in rows]
    body = "\n".join(lines) + "\n"
    scope = ",".join(a.seg) if a.seg else "show"
    print(f"glossary-view: {len(rows)} / {len(entries)} entries ({scope}; {len(cast)} cast; "
          f"{len(body.encode('utf-8'))} / {gp.stat().st_size} bytes)")
    print(body, end="")


if __name__ == "__main__":
    main()
