"""soundalike: flag JA ASR text that sounds like, but is not spelled as, a cast name or glossary term.

  subs soundalike [--ver vNN | --cues FILE | --raw] [--all] [--limit 40] [--no-write]

Read-only on cues: writes only logs/soundalike_<ver>.tsv (unless --no-write) and prints the same TSV.
Readings: pykakasi for cue text; glossary kana forms, and romaji -> kana of member en_full, for names
(dictionary name readings are often wrong). Matching is a mora-aware edit distance on sliding windows.
"""
from __future__ import annotations
import argparse, json, re, sys, unicodedata
from pathlib import Path
from .common import GLOSSARY, fmt
from . import viewdata as V
from . import glossary_view as GV

STOP_PATH = Path(__file__).resolve().parent.parent / "templates" / "soundalike_stop.json"
HONORIFICS = ("ちゃん", "ちゃーん", "さん", "さーーん", "くん", "様", "さま", "先輩", "せんぱい", "氏", "たん", "ぴ")
SMALL = set("ぁぃぅぇぉゃゅょゎ")
VOWEL = {}
for _v, _row in zip("aiueo", ["あかがさざただなはばぱまやらわ", "いきぎしじちぢにひびぴみり", "うくぐすずつづぬふぶぷむゆる",
                              "えけげせぜてでねへべぺめれ", "おこごそぞとどのほぼぽもよろを"]):
    for _c in _row:
        VOWEL[_c] = _v
VOWEL.update({"ゔ": "u", "ゕ": "a", "ゖ": "e"})
# voiced/semi-voiced -> base
UNVOICE = {}
for _b, _d, _h in zip("かきくけこさしすせそたちつてとはひふへほ", "がぎぐげござじずぜぞだぢづでどばびぶべぼ", "ぱぴぷぺぽ"):
    UNVOICE[_d] = _b
for _b, _h in zip("はひふへほ", "ぱぴぷぺぽ"):
    UNVOICE[_h] = _b
UNVOICE["ゔ"] = "う"

_KKS = None


def kakasi():
    global _KKS
    if _KKS is None:
        try:
            import pykakasi
        except ImportError:
            raise SystemExit("soundalike needs pykakasi: pip install pykakasi (see requirements.txt)")
        _KKS = pykakasi.kakasi()
    return _KKS


def hira(s):
    return V.kana(unicodedata.normalize("NFKC", str(s or "")))


KANA_ONLY = re.compile(r"^[ぁ-ゖァ-ヺー・\s]+$")


def is_kana(s):
    return bool(KANA_ONLY.match(unicodedata.normalize("NFKC", str(s or ""))))


# ---------------------------------------------------------------- readings with alignment
def read_text(text, overrides=None):
    """Return (reading, spans): spans[i] = (start, end) in text of the token that produced reading[i].

    overrides maps a surface spelling to its kana reading (glossary names whose dictionary reading is
    wrong); such spellings are cut out of the text and read from the glossary.
    """
    text = unicodedata.normalize("NFKC", str(text or ""))
    reading, spans, tids = [], [], []
    order = overrides.get("_order", ()) if overrides else ()
    counter = [0]

    def emit(h, a, b, tid=None):
        if tid is None:
            tid = counter[0]
            counter[0] += 1
        for ch in h:
            reading.append(ch)
            spans.append((a, b))
            tids.append(tid)

    pieces, i = [], 0
    while i < len(text):
        hit = next((sf for sf in order if text.startswith(sf, i)), None)
        if hit:
            pieces.append((text[i:i + len(hit)], i, overrides[hit]))
            i += len(hit)
            continue
        j = i + 1
        while j < len(text) and not any(text.startswith(sf, j) for sf in order):
            j += 1
        pieces.append((text[i:j], i, None))
        i = j
    for piece, base, fixed in pieces:
        if fixed is not None:
            emit(fixed, base, base + len(piece))
            counter[0] += 1
            continue
        pos = 0
        for tok in kakasi().convert(piece):
            orig = tok["orig"]
            j = piece.find(orig, pos)
            if j < 0:
                j = pos
            h = hira(tok["hira"]) or hira(orig)
            emit(h, base + j, base + j + len(orig))
            counter[0] += 1
            pos = j + len(orig)
    return split_affixes("".join(reading), spans, tids, text)


SUFFIXES = ("でした", "ました", "です", "ます", "ちゃん", "ちゃーん", "さん", "くん", "じゃ")
PREFIXES = ("の", "が", "は", "を", "に", "へ", "と", "で", "も", "って")


def split_affixes(reading, spans, tids, text):
    """Give grammar glued to a token by the tokenizer (よりです, てんすひなです, のあみゆん) its own token,
    so token-aligned windows can stop before it. Only the token ids change; reading and spans stay."""
    tids = list(tids)
    n = len(reading)
    nxt = (max(tids) + 1) if tids else 0
    bounds, i = [], 0
    while i < n:
        j = i
        while j < n and tids[j] == tids[i]:
            j += 1
        bounds.append((i, j))
        i = j
    for i, j in bounds:
        a, b = spans[i][0], spans[j - 1][1]
        surf = text[a:b]
        for suf in SUFFIXES:
            if surf.endswith(suf) and len(surf) > len(suf) and reading[i:j].endswith(suf) and (j - i) > len(suf):
                for q in range(j - len(suf), j):
                    tids[q] = nxt
                nxt += 1
                j -= len(suf)
                surf = surf[: -len(suf)]
                break
        for pre in PREFIXES:
            if surf.startswith(pre) and len(surf) > len(pre) and reading[i:j].startswith(pre) and (j - i) > len(pre):
                for q in range(i, i + len(pre)):
                    tids[q] = nxt
                nxt += 1
                break
    return reading, spans, tids


# ---------------------------------------------------------------- romaji -> kana
_ROMA = {
    "kya": "きゃ", "kyu": "きゅ", "kyo": "きょ", "gya": "ぎゃ", "gyu": "ぎゅ", "gyo": "ぎょ",
    "sha": "しゃ", "shu": "しゅ", "sho": "しょ", "sya": "しゃ", "syu": "しゅ", "syo": "しょ",
    "ja": "じゃ", "ju": "じゅ", "jo": "じょ", "jya": "じゃ", "jyu": "じゅ", "jyo": "じょ",
    "cha": "ちゃ", "chu": "ちゅ", "cho": "ちょ", "tya": "ちゃ", "tyu": "ちゅ", "tyo": "ちょ",
    "nya": "にゃ", "nyu": "にゅ", "nyo": "にょ", "hya": "ひゃ", "hyu": "ひゅ", "hyo": "ひょ",
    "bya": "びゃ", "byu": "びゅ", "byo": "びょ", "pya": "ぴゃ", "pyu": "ぴゅ", "pyo": "ぴょ",
    "mya": "みゃ", "myu": "みゅ", "myo": "みょ", "rya": "りゃ", "ryu": "りゅ", "ryo": "りょ",
    "shi": "し", "chi": "ち", "tsu": "つ", "fu": "ふ", "ji": "じ",
    "ka": "か", "ki": "き", "ku": "く", "ke": "け", "ko": "こ", "ga": "が", "gi": "ぎ", "gu": "ぐ", "ge": "げ", "go": "ご",
    "sa": "さ", "si": "し", "su": "す", "se": "せ", "so": "そ", "za": "ざ", "zi": "じ", "zu": "ず", "ze": "ぜ", "zo": "ぞ",
    "ta": "た", "ti": "ち", "tu": "つ", "te": "て", "to": "と", "da": "だ", "di": "ぢ", "du": "づ", "de": "で", "do": "ど",
    "na": "な", "ni": "に", "nu": "ぬ", "ne": "ね", "no": "の", "ha": "は", "hi": "ひ", "hu": "ふ", "he": "へ", "ho": "ほ",
    "ba": "ば", "bi": "び", "bu": "ぶ", "be": "べ", "bo": "ぼ", "pa": "ぱ", "pi": "ぴ", "pu": "ぷ", "pe": "ぺ", "po": "ぽ",
    "ma": "ま", "mi": "み", "mu": "む", "me": "め", "mo": "も", "ya": "や", "yu": "ゆ", "yo": "よ",
    "ra": "ら", "ri": "り", "ru": "る", "re": "れ", "ro": "ろ", "wa": "わ", "wo": "を",
    "a": "あ", "i": "い", "u": "う", "e": "え", "o": "お",
}


def romaji_kana(word):
    w = unicodedata.normalize("NFKD", str(word or "")).lower()
    w = "".join(c for c in w if not unicodedata.combining(c))
    w = re.sub(r"[^a-z]", "", w)
    out, i = [], 0
    while i < len(w):
        c = w[i]
        if c == "n" and (i + 1 == len(w) or w[i + 1] not in "aiueoy"):
            if i + 1 < len(w) and w[i + 1] == "n":
                i += 1
            out.append("ん"); i += 1; continue
        if i + 1 < len(w) and w[i + 1] == c and c not in "aiueon":
            out.append("っ"); i += 1; continue
        for L in (3, 2, 1):
            if w[i:i + L] in _ROMA:
                out.append(_ROMA[w[i:i + L]]); i += L; break
        else:
            return ""  # unknown letter sequence
    return "".join(out)


# ---------------------------------------------------------------- morae
def morae(reading, tids=None):
    """Split a hiragana reading into mora units; returns list of (mora, start_index[, token_id])."""
    out = []
    for i, ch in enumerate(reading):
        if ch in SMALL and out and out[-1][0] not in ("ー", "ん", "っ"):
            out[-1] = (out[-1][0] + ch,) + tuple(out[-1][1:])
        elif tids is None:
            out.append((ch, i))
        else:
            out.append((ch, i, tids[i]))
    return out


def m_vowel(m):
    if m == "ー":
        return None
    return VOWEL.get(m[-1]) if m[-1] in VOWEL else VOWEL.get(m[0])


def m_base(m):
    """Consonant identity ignoring voicing; small kana kept."""
    head = UNVOICE.get(m[0], m[0])
    return head + m[1:]


CONFUSE = [({"ひ", "し"}, 0.35), ({"び", "じ"}, 0.35), ({"ぴ", "し"}, 0.4),
           ({"つ", "す"}, 0.35), ({"づ", "ず"}, 0.3),
           ({"り", "い"}, 0.45), ({"る", "う"}, 0.5),
           ({"ち", "し"}, 0.45), ({"ち", "つ"}, 0.5),
           ({"ふ", "ひ"}, 0.45), ({"ふ", "ぶ"}, 0.4),
           ({"ん", "む"}, 0.5), ({"ん", "う"}, 0.6),
           ({"に", "み"}, 0.6), ({"ぬ", "む"}, 0.6),
           ({"わ", "あ"}, 0.5), ({"や", "あ"}, 0.6)]


def sub_cost(a, b, prev_vowel):
    if a == b:
        return 0.0
    if a == "ー" or b == "ー":
        other = b if a == "ー" else a
        ov = m_vowel(other)
        if ov and prev_vowel and ov == prev_vowel:
            return 0.1
        return 0.6
    if m_base(a) == m_base(b):
        return 0.25  # voiced/unvoiced
    sa, sb = {a[0], b[0]}, None
    best = 1.0
    for pair, c in CONFUSE:
        if a[0] in pair and b[0] in pair and a[1:] == b[1:]:
            best = min(best, c)
    # same consonant, different vowel: moderate
    if best == 1.0 and m_base(a)[0] == m_base(b)[0] and m_base(a)[0] not in "あいうえお":
        best = 0.7
    return best


def indel_cost(m, prev_vowel, nxt_vowel=None):
    if m == "ー":
        return 0.15
    if m == "っ":
        return 0.35
    if m == "ん":
        return 0.6
    v = m_vowel(m)
    if len(m) == 1 and m in "あいうえお" and v and (v == prev_vowel):
        return 0.2  # long vowel written with a kana
    return 1.0


def dist(a, b):
    """Reference mora edit distance (slow); kept for tests."""
    ia, ib = [m for m, _ in morae("".join(a))], [m for m, _ in morae("".join(b))]
    pa, pb = phones(ia), phones(ib)
    return pdist(pa, pb)


# ---- phoneme representation -------------------------------------------------------------------------------
_CONS = {}
for _c, _row in zip(["", "k", "g", "s", "z", "t", "d", "n", "h", "b", "p", "m", "y", "r", "w"],
                    ["あいうえお", "かきくけこ", "がぎぐげご", "さしすせそ", "ざじずぜぞ", "たちつてと", "だぢづでど",
                     "なにぬねの", "はひふへほ", "ばびぶべぼ", "ぱぴぷぺぽ", "まみむめも", "やゆよ", "らりるれろ", "わ"]):
    for _k in _row:
        _CONS[_k] = _c
_CONS.update({"を": "", "ゔ": "b"})
_YOON = {"ゃ": "a", "ゅ": "u", "ょ": "o", "ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o"}


def phones(ms):
    """Mora list -> phone tokens: consonants, y, vowels; 'N' for ん, 'Q' for っ, 'L' for ー."""
    out = []
    for m in ms:
        if m == "ん":
            out.append("N"); continue
        if m == "っ":
            out.append("Q"); continue
        if m == "ー":
            out.append("L"); continue
        head = m[0]
        if head in _YOON:
            out += ["y", _YOON[head]]; continue
        c = _CONS.get(head)
        if len(m) == 2 and m[1] in _YOON and c is not None:
            if c:
                out.append(c)
            out += ["y", _YOON[m[1]]]
            continue
        v = VOWEL.get(m[-1])
        if c is None or v is None:
            out.append("?" + m); continue
        if False:
            if c:
                out.append(c)
            out += ["y", _YOON[m[1]]]
            continue
        if head in "やゆよ":
            out += ["y", v]; continue
        if c:
            out.append(c)
        if head == "ふ":
            out.append("F")  # bilabial fricative marker kept as vowel u below
        out.append(v)
    # drop the marker: ふ is treated as h + u (close enough)
    return [x for x in out if x != "F"]


VOWELS = set("aiueo")
CONS_CONF = [{"h", "s"}, {"t", "s"}, {"t", "c"}, {"r", "y"}, {"n", "m"}, {"w", "y"}]


def psub(a, b):
    if a == b:
        return 0.0
    if a == "L" or b == "L":
        return 0.5
    av, bv = a in VOWELS, b in VOWELS
    if av and bv:
        return 0.6
    if av != bv:
        if "N" in (a, b):
            return 0.7
        return 1.0
    # consonants
    pair = {a, b}
    if pair in ({"k", "g"}, {"s", "z"}, {"t", "d"}, {"h", "b"}, {"h", "p"}, {"b", "p"}):
        return 0.25
    for cp in CONS_CONF:
        if pair == cp:
            return 0.45
    if "N" in pair:
        return 0.7
    return 0.9


def pind(x, prev, nxt):
    if x == "L":
        return 0.1
    if x == "Q":
        return 0.3
    if x in VOWELS and (x == prev or x == nxt):
        return 0.2
    if x == "N":
        return 0.5
    if x == "y":
        return 0.45
    if x in VOWELS:
        return 0.8
    return 0.9


def pdist(a, b, maxd=None):
    n, m = len(a), len(b)
    prev = [0.0] * (m + 1)
    for j in range(1, m + 1):
        prev[j] = prev[j - 1] + pind(b[j - 1], b[j - 2] if j >= 2 else None, None)
    for i in range(1, n + 1):
        ai = a[i - 1]
        cur = [prev[0] + pind(ai, a[i - 2] if i >= 2 else None, None)] + [0.0] * m
        best = cur[0]
        for j in range(1, m + 1):
            bj = b[j - 1]
            v = min(prev[j - 1] + psub(ai, bj),
                    prev[j] + pind(ai, a[i - 2] if i >= 2 else None, a[i] if i < n else None),
                    cur[j - 1] + pind(bj, b[j - 2] if j >= 2 else None, b[j] if j < m else None))
            cur[j] = v
            if v < best:
                best = v
        if maxd is not None and best > maxd:
            return maxd + 1
        prev = cur
    # normalise by mora count, not phone count: return distance in mora-equivalents
    return prev[m]


class MoraIndex:
    """Integer ids for morae plus precomputed substitution / indel costs (fast DP)."""

    def __init__(self):
        self.ids = {}
        self.mor = []
        self.vow = []
        self.sub = [[[] for _ in range(0)] for _ in range(6)]
        self.ind = [[] for _ in range(6)]
        self.vid = {None: 0, "a": 1, "i": 2, "u": 3, "e": 4, "o": 5}

    def id(self, m):
        i = self.ids.get(m)
        if i is None:
            i = len(self.mor)
            self.ids[m] = i
            self.mor.append(m)
            self.vow.append(self.vid.get(m_vowel(m), 0))
            for row in self.sub:
                for r in row:
                    r.append(0.0)
                row.append([0.0] * len(self.mor))
            for r in self.ind:
                r.append(0.0)
            for pv, v in self.vid.items():
                for j, om in enumerate(self.mor):
                    self.sub[v][i][j] = sub_cost(m, om, pv)
                    self.sub[v][j][i] = sub_cost(om, m, pv)
                self.ind[v][i] = indel_cost(m, pv)
        return i



_IDX = MoraIndex()


def edist(a, b, maxd=None):
    """Distance on integer-id mora lists, with optional cut-off (returns maxd+1 when exceeded)."""
    sub, ind, vow = _IDX.sub, _IDX.ind, _IDX.vow
    m = len(b)
    prev = [0.0] * (m + 1)
    for j in range(1, m + 1):
        prev[j] = prev[j - 1] + ind[vow[b[j - 2]] if j >= 2 else 0][b[j - 1]]
    pa = 0
    for i in range(1, len(a) + 1):
        ai = a[i - 1]
        cur = [prev[0] + ind[pa][ai]] + [0.0] * m
        best = cur[0]
        for j in range(1, m + 1):
            bj = b[j - 1]
            pv = pa if i >= 2 else (vow[b[j - 2]] if j >= 2 else 0)
            v = min(prev[j - 1] + sub[pv][ai][bj],
                    prev[j] + ind[pa][ai],
                    cur[j - 1] + ind[vow[b[j - 2]] if j >= 2 else 0][bj])
            cur[j] = v
            if v < best:
                best = v
        if maxd is not None and best > maxd:
            return maxd + 1
        prev = cur
        pa = vow[ai]
    return prev[m]


# ---------------------------------------------------------------- targets
def strip_hon(s):
    for h in sorted(HONORIFICS, key=len, reverse=True):
        if s.endswith(h) and len(s) > len(h) + 1:
            return s[: -len(h)]
    return s


def load_stop():
    try:
        d = json.loads(STOP_PATH.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    return {"reading": set(hira(x) for x in d.get("stop", [])),
            "surface": set(unicodedata.normalize("NFKC", x) for x in d.get("stop_surface", [])),
            "pairs": set((unicodedata.normalize("NFKC", a), b) for a, b in d.get("stop_pairs", [])),
            "plain_words": set(unicodedata.normalize("NFKC", x) for x in d.get("plain_words", []))}


class Target:
    __slots__ = ("reading", "mor", "surface", "eid", "ja", "en_full", "kind", "tier", "forms", "label")

    def __init__(self, reading, surface, e, kind, tier):
        self.reading = reading
        self.mor = [m for m, _ in morae(reading)]
        self.surface = surface
        self.eid = e.get("id")
        self.ja = (V.aslist(e.get("ja")) or [surface])[0]
        self.en_full = e.get("en_full") or e.get("en") or ""
        self.kind = kind
        self.tier = tier


PERSON_TYPES = {"member", "nick"}
PHRASE_TYPES = {"catchphrase", "song", "show", "jargon", "stage_jargon", "event"}
WEAK_TERM_TYPES = {"song", "show", "dialect", "event", "warning", "group"}
PERSON_KINDS = {"full", "surname", "nick", "given", "lookalike-trap", "team"}


def build_targets(entries, cast, min_morae=3):
    cast_ids = set()
    for e in entries:
        if e.get("type") in PERSON_TYPES and GV.cast_match(e, cast):
            cast_ids.add(e.get("id"))
            if e.get("type") == "nick":
                for m in entries:
                    if m.get("type") == "member" and GV.fold(m.get("en_full")) == GV.fold(e.get("en_full")):
                        cast_ids.add(m.get("id"))
    teams = set()
    for e in entries:
        if e.get("id") in cast_ids and e.get("team") in ("H", "KIV", "kenkyuusei"):
            teams.add(e.get("team"))
    targets = []
    overrides = {}  # surface token -> kana reading, for glossary spellings
    correct = {}   # normalized surface -> set(entry ids) of accepted spellings
    for e in entries:
        t = e.get("type")
        forms = V.aslist(e.get("ja")) + V.aslist(e.get("catch_ja"))
        for f in forms:
            correct.setdefault(GV.fold(f), set()).add(e.get("id"))
            correct.setdefault(GV.fold(strip_hon(f)), set()).add(e.get("id"))
    for e in entries:
        t = e.get("type")
        forms = [f for f in V.aslist(e.get("ja")) if f]
        if t in PERSON_TYPES:
            if e.get("id") in cast_ids or (t == "nick" and any(
                    m.get("id") in cast_ids and m.get("type") == "member" and GV.fold(m.get("en_full")) == GV.fold(e.get("en_full"))
                    for m in entries)):
                tier = 0
            elif e.get("team") in teams and e.get("team"):
                tier = 1
            else:
                tier = 2 if e.get("team") != "STU48" else 3
            full = str(e.get("en_full") or "")
            parts = [p for p in re.split(r"\s+", full) if re.fullmatch(r"[A-Za-zōūāīē\-]+", p)]
            kana_forms = [hira(f) for f in forms if is_kana(f)]
            if t == "member" and len(parts) >= 2 and forms:
                sur, giv = romaji_kana(parts[0]), romaji_kana("".join(parts[1:]))
                kanji_full = forms[0]
                if sur and giv:
                    targets.append(Target(sur + giv, kanji_full, e, "full", tier))
                    if not is_kana(kanji_full):
                        overrides[unicodedata.normalize("NFKC", kanji_full)] = sur + giv
                    # surname: only if the kanji surname is a listed form
                    surn = next((f for f in forms[1:] if not is_kana(f) and len(f) >= 2 and kanji_full.startswith(f)
                                 and f != kanji_full), None)
                    if surn and len(morae(sur)) >= min_morae:
                        targets.append(Target(sur, surn, e, "surname", tier))
                    if surn:
                            overrides.setdefault(unicodedata.normalize("NFKC", surn), sur)
                    if len(morae(giv)) >= min_morae:
                        pass  # romaji given names are written in Latin letters; ASR writes them in kana/kanji
            for f in forms:
                if is_kana(f):
                    r = strip_hon(hira(f))
                    if len(morae(r)) >= min_morae or (tier == 0 and len(morae(r)) >= 3):
                        targets.append(Target(r, f, e, "nick", tier))
        else:
            tier = 2 if t == "lookalike-trap" else 4
            for f in forms + [x for x in V.aslist(e.get("catch_ja"))]:
                if re.search(r"[A-Za-z0-9]", f) and not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", f):
                    continue
                r = "".join(hira(x["hira"]) for x in kakasi().convert(unicodedata.normalize("NFKC", f)))
                r = re.sub(r"[^ぁ-ゖー]", "", r)
                if is_kana(f):
                    r = re.sub(r"[^ぁ-ゖー]", "", hira(f))
                if not is_kana(f) and len(f) >= 2 and r:
                    overrides.setdefault(unicodedata.normalize("NFKC", f), r)
                if len(morae(r)) >= max(4, min_morae):
                    kind = t or "term"
                    if kind in PHRASE_TYPES and len(morae(r)) > 7:
                        continue  # long catchphrases/song titles match ordinary sentences
                    if kind in WEAK_TERM_TYPES:
                        continue
                    targets.append(Target(r, f, e, kind, tier))
    # dedupe identical reading+entry
    seen, out = set(), []
    for tg in targets:
        k = (tg.reading, tg.eid, tg.kind)
        if k in seen or not tg.reading:
            continue
        seen.add(k)
        out.append(tg)
    # known ASR spellings listed as rejects / lookalike traps: read them as written kana when kana,
    # otherwise keep the dictionary reading.
    overrides = {k: v for k, v in overrides.items() if v and len(k) >= 2}
    overrides["_order"] = sorted((k for k in overrides if k != "_order"), key=len, reverse=True)
    return out, correct, cast_ids, teams, overrides


# ---------------------------------------------------------------- scanning
def cue_key(c, i):
    return str(c.get("cue_id") or c.get("key") or (f"{c.get('seg')}:{c.get('src_idx')}" if c.get("seg") else i))


def scan_cue(text, targets, correct, stop, stop_surface, thr_by_len, min_morae=3, overrides=None):
    """Match windows made of whole consecutive tokens (a name is written as whole tokens)."""
    reading, spans, tids = read_text(text, overrides)
    M = morae(reading, tids)
    n = len(M)
    hits = []
    if n < min_morae:
        return hits
    idx = _IDX
    ids, okn = [], []
    for m, _, _t in M:
        ids.append(idx.id(m))
        okn.append(all(("ぁ" <= ch <= "ゖ") or ch == "ー" for ch in m))
    # phone sequence per mora, so windows can be compared as phone strings
    mph = [phones([m]) for m, _, _t in M]
    tids_t = [[idx.id(m) for m in tg.mor] for tg in targets]
    tph = [phones(tg.mor) for tg in targets]
    tplen = [len(x) for x in tph]
    text_n = unicodedata.normalize("NFKC", text)
    by_len = {}
    for k, tg in enumerate(targets):
        by_len.setdefault(len(tg.mor), []).append(k)
    sub = idx.sub[0]
    # token-aligned windows: start at a token start, end at a token end
    starts = [s for s in range(n) if s == 0 or M[s][2] != M[s - 1][2]]
    ends = [e for e in range(1, n + 1) if e == n or M[e][2] != M[e - 1][2]]
    wins = []
    for s0 in starts:
        for e0 in ends:
            if e0 <= s0:
                continue
            W = e0 - s0
            if W < min_morae or W > 16:
                continue
            if not all(okn[s0:e0]):
                continue
            # edge tokens that are particles, copulas or honorifics are not part of a name
            fs = spans[M[s0][1]]
            fe = spans[M[e0 - 1][1]]
            if text_n[fs[0]:fs[1]] in EDGE_SKIP or text_n[fe[0]:fe[1]] in EDGE_SKIP:
                continue
            wins.append((s0, e0))
    # katakana runs are often tokenised as one word (アミューチャー, アミューサンタ), so also allow windows
    # that start or end inside a katakana run, at mora boundaries.
    kata = [("ァ" <= text_n[spans[M[q][1]][0]] <= "ヶ") or text_n[spans[M[q][1]][0]] == "ー" for q in range(n)]
    kstarts = set(starts)
    kends = set(ends)
    for q in range(n):
        if kata[q] and (q == 0 or kata[q - 1]):
            kstarts.add(q)
        if kata[q] and (q + 1 == n or kata[q + 1]):
            kends.add(q + 1)
    have = set(wins)
    for s0 in sorted(kstarts):
        for e0 in sorted(kends):
            if e0 <= s0 or (s0, e0) in have:
                continue
            if not all(kata[s0:e0]):
                continue
            W = e0 - s0
            if W < min_morae or W > 12:
                continue
            if not all(okn[s0:e0]):
                continue
            wins.append((s0, e0))
    for L, ks in by_len.items():
        for s0, e0 in wins:
            W = e0 - s0
            if W < max(min_morae, L - 2) or W > L + 2:
                continue
            wm = ids[s0:e0]
            wp = [x for q in range(s0, e0) for x in mph[q]]
            w0, w1 = wp[0], wp[-1]
            span = None
            for k in ks:
                tg = targets[k]
                tp = tph[k]
                thr = thr_by_len(L, tg.tier)
                maxd = (1.0 - thr) * max(len(wp), len(tp)) + 1e-9
                if psub(w0, tp[0]) > 0.65 and (len(wp) < 2 or psub(wp[1], tp[0]) > 0.65) and (len(tp) < 2 or psub(w0, tp[1]) > 0.65):
                    continue
                if psub(w1, tp[-1]) > 0.65 and (len(wp) < 2 or psub(wp[-2], tp[-1]) > 0.65) and (len(tp) < 2 or psub(w1, tp[-2]) > 0.65):
                    continue
                d = pdist(wp, tp, maxd)
                if d > maxd:
                    continue
                score = 1.0 - d / max(len(wp), len(tp))
                if score < thr:
                    continue
                if span is None:
                    span = (spans[M[s0][1]][0], spans[M[e0 - 1][1]][1])
                hits.append(dict(c0=span[0], c1=span[1], surf=text_n[span[0]:span[1]],
                                 wread="".join(m for m, _, _ in M[s0:e0]), tg=tg, score=score, d=d,
                                 ntok=len({M[q][2] for q in range(s0, e0)})))
    return hits


def thr_default(L, tier):
    if L <= 3:
        base = 0.84
    elif L == 4:
        base = 0.78
    else:
        base = 0.74
    if tier >= 3:
        base += 0.04
    return base


EDGE_SKIP = {"の", "が", "は", "を", "に", "へ", "と", "で", "も", "や", "ね", "よ", "さ", "です", "ます",
             "ちゃん", "さん", "くん", "様", "こと", "って", "から", "まで", "だ", "な", "か", "けど", "ので",
             "です。", "、", "。", "！", "？", "!", "?"}
PARTICLES = set("のがはをにへとでもやねよさ")
EDGE_WORDS = ("ちゃん", "さん", "くん", "です", "ます")


def lv(r):
    """Collapse long vowels: あいちー/ああ -> ..., and trailing/! repeated vowels."""
    out = []
    ms = [m for m, _ in morae(r)]
    for k, m in enumerate(ms):
        if out:
            pv = m_vowel(out[-1])
            if m == "ー" or (m in "あいうえお" and m_vowel(m) == pv):
                continue
        out.append(m)
    return "".join(out)


KANJI = re.compile(r"[一-鿿豈-﫿]")


def kanji_differs(surf, tg, entries_by_id):
    """True when surf writes a kanji that no accepted spelling of the target entry uses."""
    ks = set(KANJI.findall(surf))
    if not ks:
        return False
    e = entries_by_id.get(tg.eid) or {}
    ok = set()
    for f in V.aslist(e.get("ja")) + [tg.surface]:
        ok |= set(KANJI.findall(f))
    return not ks <= ok


def surface_reading(surf, overrides):
    r, _, _ = read_text(surf, overrides)
    return r


def analyse(cues, entries, cast, limit=40, show_all=False, raw=False, opts=None):
    opts = opts or {}
    targets, correct, cast_ids, teams, overrides = build_targets(entries, cast)
    stops = load_stop()
    stop, stop_surface = stops["reading"], stops["surface"]
    # readings of every accepted spelling, so a differently written but identically read correct form is
    # recognised (愛知 = あいち = nick あいちー apart from the long vowel)
    accepted_read = {}
    for f, ids in list(correct.items()):
        if not f or re.search(r"[a-z0-9]", f):
            continue
        r = surface_reading(f, overrides)
        r = re.sub(r"[^ぁ-ゖー]", "", r)
        if r:
            accepted_read.setdefault(lv(r), set()).update(ids)
            accepted_read.setdefault(lv(strip_hon(r)), set()).update(ids)
    known_wrong = set()
    entries_by_id = {e.get("id"): e for e in entries}
    for e in entries:
        for r in V.aslist(e.get("reject")):
            r = r.strip()
            if len(r) >= 2 and re.fullmatch(r"[぀-ヿ一-鿿ー]+", r):
                known_wrong.add(GV.fold(r))
    rows = []
    for i, c in enumerate(cues):
        texts = []
        if raw and c.get("text_ja_raw"):
            texts.append(str(c["text_ja_raw"]))
        else:
            texts.append(V.ja(c))
            if c.get("text_ja_asr") and c.get("text_ja_asr") != V.ja(c):
                texts.append(str(c["text_ja_asr"]))
        best = {}
        for text in texts:
            hits = scan_cue(text, targets, correct, stop, stop_surface, thr_default, overrides=overrides)
            for h in hits:
                tg = h["tg"]
                surf = h["surf"]
                surf_f = GV.fold(surf)
                core = GV.fold(strip_hon(surf))
                wread = h["wread"]
                sread = re.sub(r"[^ぁ-ゖー]", "", surface_reading(surf, overrides))
                known = surf_f in known_wrong or core in known_wrong
                # exact accepted spelling of any entry -> not a mis-spelling
                if surf_f in correct or core in correct:
                    continue
                known = known and surf_f not in correct
                # same reading as an accepted spelling (kana/kanji variant of a correct form)
                if lv(sread) in accepted_read or lv(wread) in accepted_read or lv(strip_hon(sread)) in accepted_read:
                    # same sound as a correct form: only interesting when written with different kanji
                    if not kanji_differs(surf, tg, entries_by_id):
                        continue
                    same_sound = True
                else:
                    same_sound = False
                if not known and tg.kind not in ("full",) and h["d"] == 0 and is_kana(surf):
                    continue
                surf_n = unicodedata.normalize("NFKC", surf)
                if (wread in stop or sread in stop or surf_n in stop_surface or surf_f in stop_surface
                        or core in stop_surface or (surf_n, tg.surface) in stops["pairs"]
                        or (surf_n, tg.eid) in stops["pairs"]):
                    continue
                if not known and tg.tier == 3 and h["score"] < 0.90:
                    continue
                if not known and tg.tier == 4 and h["d"] > 0 and h["score"] < 0.90:
                    continue
                if not known and tg.tier == 4 and h["d"] == 0 and surf_n in stops["plain_words"]:
                    continue
                # hiragana verb/adjective endings are ordinary words, not names
                if not known and is_kana(surf_n) and not re.search(r"[ァ-ヶ]", surf_n) and re.search(
                        r"(ます|ました|ません|です|でした|てる|てた|ない|なかった|たい|って|けど|から)$", surf_n):
                    continue
                # a window that is a plain word plus a trailing particle/copula
                if not known and len(surf_n) >= 3 and surf_n[-1] in "はがをにのともで" and (
                        surf_n[:-1] in stops["plain_words"] or surf_n[:-1] in stop_surface):
                    continue
                # window is a longer phrase that merely contains the correct term (particle tails etc.)
                tsurf = GV.fold(tg.surface)
                if tg.tier == 4 and (tsurf in surf_f or (len(surf_f) >= 3 and surf_f in tsurf)):
                    continue
                if tg.tier == 4 and h["d"] > 0 and opts.get("terms_exact_only", False):
                    continue
                key = (h["c0"], h["c1"])
                rank = (round(h["score"], 3) + (0.06 if tg.kind in PERSON_KINDS else 0.0), -tg.tier,
                        1 if tg.kind == "full" else 0, -(h["c1"] - h["c0"]))
                if key not in best or rank > best[key][0]:
                    best[key] = (rank, h, text, known)
        chosen = []
        for key, val in sorted(best.items(), key=lambda kv: (-kv[1][0][0], kv[1][1]["tg"].tier)):
            if any(not (key[1] <= k2[0] or key[0] >= k2[1]) for k2, _ in chosen):
                continue
            chosen.append((key, val))
        for key, (rank, h, text, known) in chosen:
            tg = h["tg"]
            reason = {0: "cast", 1: "team", 2: "member/trap", 3: "other-group", 4: "term"}[tg.tier]
            if known:
                why = "known ASR trap spelling"
            elif h["d"] == 0:
                why = "same reading, different spelling"
            else:
                why = f"sound-alike (dist {h['d']:.2f})"
            rows.append(dict(start=float(c["start"]), key=cue_key(c, i), surf=h["surf"], wread=h["wread"],
                             cand=f"{tg.surface} / {tg.en_full}", score=h["score"], tier=tg.tier,
                             reason=f"{reason} {tg.kind}; {why}", text=text, eid=tg.eid, c0=h["c0"], c1=h["c1"]))
    rows.extend(reject_hits(cues, entries, raw, rows))
    rows.sort(key=lambda r: (-round(r["score"], 3), r["tier"], r["start"]))
    return rows, targets


def reject_hits(cues, entries, raw, existing):
    """Surface occurrences of glossary reject spellings (Japanese only) that no fuzzy flag already covers."""
    traps = []
    accepted = set()
    for e in entries:
        for f in V.aslist(e.get("ja")):
            if e.get("type") != "lookalike-trap":
                accepted.add(unicodedata.normalize("NFKC", f))
    for e in entries:
        forms = [r.strip() for r in V.aslist(e.get("reject"))]
        if e.get("type") == "lookalike-trap" and ("ASR" in str(e.get("en_full") or "") or "trap" in str(e.get("id"))):
            forms += [f for f in V.aslist(e.get("ja")) if f not in ("あやね", "あやねちゃん", "さやか", "ゆうか", "ゆうな", "りあ", "あいり", "ひな")]
        for r in forms:
            if len(r) >= 2 and re.fullmatch(r"[぀-ヿ一-鿿ー]+", r) and unicodedata.normalize("NFKC", r) not in accepted:
                traps.append((unicodedata.normalize("NFKC", r), e))
    traps.sort(key=lambda x: -len(x[0]))
    out = []
    for i, c in enumerate(cues):
        text = str(c.get("text_ja_raw") or "") if raw else V.ja(c)
        tn = unicodedata.normalize("NFKC", text)
        taken = []
        for trap, e in traps:
            pos = tn.find(trap)
            while pos >= 0:
                c0, c1 = pos, pos + len(trap)
                covered = any(r["key"] == cue_key(c, i) and not (c1 <= r["c0"] or c0 >= r["c1"]) for r in existing)
                if not covered and not any(not (c1 <= a or c0 >= b) for a, b in taken):
                    taken.append((c0, c1))
                    tier = 0
                    out.append(dict(start=float(c["start"]), key=cue_key(c, i), surf=text[c0:c1],
                                    wread=re.sub(r"[^ぁ-ゖー]", "", surface_reading(text[c0:c1], None)),
                                    cand=f"{(V.aslist(e.get('ja')) or [''])[0]} / {e.get('en_full') or e.get('en') or ''}",
                                    score=1.0, tier=tier, reason=f"{e.get('type')}; known ASR trap spelling",
                                    text=text, eid=e.get("id"), c0=c0, c1=c1))
                pos = tn.find(trap, pos + 1)
    return out


def render(rows):
    out = ["time\tkey\tja_snippet\theard_reading\tcandidate\tscore\treason"]
    for r in rows:
        out.append("\t".join([fmt(r["start"]), r["key"], V.clean(r["surf"], 40), r["wread"], V.clean(r["cand"], 60),
                              f"{r['score']:.2f}", r["reason"]]))
    return "\n".join(out) + "\n"


def raw_cues(sh):
    out = []
    for n, off, _ in V.segments(sh):
        p = sh.w / "segments" / n / "asr.json"
        if not p.exists():
            continue
        for si, s in enumerate(json.loads(p.read_text(encoding="utf-8")).get("segments", [])):
            out.append(dict(start=float(s["start"]) + off, end=float(s["end"]) + off, seg=n, src_idx=si,
                            cue_id=f"{n}:{si}", text_ja=s.get("text_ja") or "",
                            text_ja_raw=s.get("text_ja_raw") or s.get("text_ja") or ""))
    out.sort(key=lambda c: c["start"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs soundalike", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--ver", help="version: versions/<ver>_cues.json (default: latest version, else cues_ja)")
    g.add_argument("--cues", help="explicit cues JSON")
    ap.add_argument("--raw", action="store_true", help="scan raw pre-cleanup ASR segments/<seg>/asr.json (text_ja_raw)")
    ap.add_argument("--glossary", help="glossary JSON (default: subs.json glossary, else repo glossary)")
    ap.add_argument("--limit", type=int, default=40, help="rows printed/written (default 40)")
    ap.add_argument("--all", action="store_true", help="no row cap")
    ap.add_argument("--no-write", action="store_true", help="print only; do not write logs/soundalike_<ver>.tsv")
    ap.add_argument("-o", "--out", help="write the TSV here instead of logs/soundalike_<ver>.tsv")
    a = ap.parse_args(argv)
    sh = V.ReadShow(a.workdir)
    gp = Path(a.glossary) if a.glossary else Path(sh.cfg.get("glossary") or GLOSSARY)
    if not gp.is_absolute() and not gp.exists():
        gp = sh.w / gp
    entries = V.glossary_entries(gp)
    if a.raw:
        cues, src, label = raw_cues(sh), "segments/*/asr.json (raw)", "raw"
    else:
        cues, src = V.default_cues(sh, a.ver, a.cues, prefer_latest=True)
        if a.ver:
            label = a.ver
        else:
            m = re.search(r"(v\d+)_cues\.json$", src)
            label = m.group(1) if m else "cues"
    cast = V.cast_names(sh)
    rows, targets = analyse(cues, entries, cast, raw=a.raw)
    shown = rows if a.all else rows[: max(0, a.limit)]
    body = render(shown)
    if not a.no_write:
        out = Path(a.out) if a.out else sh.w / "logs" / f"soundalike_{label}.tsv"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8")
    print(f"soundalike {label}: {len(rows)} flags in {len(cues)} cues ({src}; {len(cast)} cast; {len(targets)} name/term readings)"
          + (f"; showing {len(shown)}" if len(shown) < len(rows) else "") + "; warnings only, cues unchanged")
    print(body, end="")
    if not a.no_write:
        print(f"wrote {out}")
