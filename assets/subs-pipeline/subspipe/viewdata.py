"""Read-only cue loading and text helpers for the compact review commands."""
from __future__ import annotations
import json, re, unicodedata
from pathlib import Path
from .common import Show, tm


class ReadShow(Show):
    """Same show config as Show, without creating output directories."""

    def __init__(self, workdir: str | Path = "."):
        self.w = Path(workdir).resolve()
        p = self.w / "subs.json"
        if not p.exists():
            raise SystemExit(f"no {p}; create one with: subs init {self.w}")
        self.cfg = json.loads(p.read_text(encoding="utf-8-sig"))
        self.out = self.w


def resolve(sh, path) -> Path:
    """Explicit paths are relative to cwd (as in other subs commands), then to the workdir."""
    p = Path(path)
    if p.is_absolute() or p.exists():
        return p
    if sh is not None and (sh.w / p).exists():
        return sh.w / p
    return p


def ja(c) -> str:
    for k in ("text_ja", "ja"):
        if c.get(k) is not None and c.get(k) != "":
            return str(c[k])
    return ""


def en(c) -> str:
    return str(c.get("text_en") or c.get("en") or c.get("text") or "")


def speaker(c) -> str:
    return str(c.get("name") or c.get("speaker") or "Member")


def norm(s, long_vowels=False) -> str:
    s = unicodedata.normalize("NFKC", str(s or "")).lower()
    s = re.sub(r"\{\\[^}]*\}", "", s)
    out = []
    for ch in s:
        if unicodedata.category(ch)[0] in "PSZC" or ch in "〜~":
            continue
        if long_vowels and ch in "ーｰ":
            continue
        out.append(ch)
    return "".join(out)


def kana(s) -> str:
    """Katakana -> hiragana, for matching names and cheers."""
    return "".join(chr(ord(ch) - 0x60) if "ァ" <= ch <= "ヶ" else ch for ch in s)


def clean(s, limit=60) -> str:
    s = re.sub(r"[\t\r\n]+", " ", str(s or "")).strip()
    return s if len(s) <= limit else s[: limit - 1] + "…"


def seconds(t) -> float:
    if isinstance(t, (int, float)):
        return float(t)
    t = str(t)
    return tm(t) if ":" in t else float(t)


def load(path, seg=None):
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"cues not found: {p}")
    d = json.loads(p.read_text(encoding="utf-8-sig"))
    if isinstance(d, dict):
        cs = d.get("cues")
        off = float(d.get("offset_sec") or 0)
    else:
        cs, off = d, 0.0
    if not isinstance(cs, list):
        raise SystemExit(f"no cue list in {p}")
    if seg is None and p.name == "cues_ja.json" and p.parent.parent.name == "segments":
        seg = p.parent.name
    out = []
    for c in cs:
        x = dict(c)
        x["start"] = seconds(c["start"]) + off
        x["end"] = seconds(c["end"]) + off
        if not x.get("seg"):
            x["seg"] = x.get("segment") or seg or ""
        out.append(x)
    out.sort(key=lambda c: (c["start"], c["end"]))
    return out


def segments(sh):
    try:
        return sh.segments
    except FileNotFoundError:
        return []


def default_cues(sh, ver=None, cues=None, only=None, prefer_latest=False):
    """Return (absolute-time cues, source description)."""
    if cues:
        p = resolve(sh, cues)
        return load(p), str(p)
    if ver:
        p = sh.w / "versions" / f"{ver}_cues.json"
        return load(p), str(p)
    if prefer_latest:
        vs = []
        for p in (sh.w / "versions").glob("v*_cues.json"):
            m = re.fullmatch(r"v(\d+)_cues\.json", p.name)
            if m:
                vs.append((int(m.group(1)), p))
        if vs:
            p = max(vs)[1]
            return load(p), str(p)
    root = sh.w / "cues_ja.json"
    if root.exists():
        return load(root), str(root)
    out, found = [], []
    segs = segments(sh)
    if not segs:
        segs = [(p.parent.name, 0.0, 0.0) for p in sorted((sh.w / "segments").glob("*/cues_ja.json"))]
    for n, off, _ in segs:
        if only and not only(n):
            continue
        p = sh.w / "segments" / n / "cues_ja.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8-sig"))
        cs = load(p, seg=n)
        if isinstance(d, dict) and "offset_sec" not in d:
            for c in cs:
                c["start"] += off
                c["end"] += off
        out += cs
        found.append(n)
    if found:
        out.sort(key=lambda c: (c["start"], c["end"]))
        return out, "segments/{" + ",".join(found) + "}/cues_ja.json"
    return [], ""


def in_segment(sh, c, seg):
    if c.get("seg"):
        return c["seg"] == seg
    return any(n == seg and a <= c["start"] < b for n, a, b in segments(sh))


def aslist(v):
    if v is None or v == "":
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v if x is not None and str(x) != ""]
    return [str(v)]


def glossary_entries(path):
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"glossary not found: {p}")
    g = json.loads(p.read_text(encoding="utf-8-sig"))
    es = g.get("entries") if isinstance(g, dict) else g
    if not isinstance(es, list):
        raise SystemExit(f"no glossary entries in {p}")
    return es


def cast_names(sh):
    c = sh.cfg.get("cast", "show.json")
    if isinstance(c, str):
        p = sh.w / c
        c = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else []
    if isinstance(c, dict):
        vals = []
        for k in ("members", "cast", "zenza_only", "guests"):
            v = c.get(k) or []
            if isinstance(v, list):
                vals += v
        c = vals
    out = []
    for x in c or []:
        if isinstance(x, dict):
            x = x.get("name") or x.get("en_full") or x.get("full_name") or ""
        if x and str(x) not in out:
            out.append(str(x))
    return out
