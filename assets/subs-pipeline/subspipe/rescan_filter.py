"""Conservative pre-filter for rescan candidates. Does not run ASR or insert cues."""
from __future__ import annotations
import array, difflib, json, math, re, sys, wave
from . import viewdata as V

# Pure crowd noise only. A sentence containing one of these words is kept.
_CHEER_WORDS = [
    "わぁ", "わああ", "わあぁ", "わぁー", "わーあ",
    "拍手喝采", "拍手", "歓声", "笑い声", "ぱちぱち", "わー", "わあ", "わお", "うおー", "うおお",
    "いえーい", "いぇーい", "いえい", "いぇい", "いぇー", "いえー", "ふー", "ふぅ", "ふっ",
    "きゃー", "きゃあ", "おー", "おお", "やったー", "わっ", "うわ", "うわー", "ひゅー",
    "applause", "cheers", "yeah", "woo",
]
_INTERJ = [
    "あはは", "あはっ", "はは", "ふふ", "えへへ", "うふふ", "あ", "え", "お", "う", "ん",
    "は", "ふ", "わ", "へ", "ほ", "や", "い", "な", "る", "あー", "えー", "おー", "うーん",
    "うん", "えっと", "あの", "まあ",
]
THANKS = re.compile(r"^(?:はい|どうも|皆さん|みなさん)*(?:(?:ありがとう|有難う|ありがとー|ありがと)(?:ございます|ございました)?)+$")


def nrm(s):
    return V.kana(V.norm(s, long_vowels=False))


def collapse(s):
    """Collapse elongated vowels/marks for comparing ASR spelling variants."""
    s = nrm(s)
    s = s.replace("ー", "")
    return re.sub(r"(.)\1{2,}", r"\1\1", s)


def _whole(s, words):
    """True if s is entirely composed of the given tokens."""
    if not s:
        return False
    ok = [False] * (len(s) + 1)
    ok[0] = True
    for i in range(len(s)):
        if ok[i]:
            for w in words:
                if s.startswith(w, i):
                    ok[i + len(w)] = True
    return ok[-1]


_CHEERS = sorted({V.kana(w) for w in _CHEER_WORDS} |
                 {V.kana(w).replace("ー", "") for w in _CHEER_WORDS if len(w.replace("ー", "")) >= 2 and w.replace("ー", "") != "いえ"},
                 key=len, reverse=True)


def pure_cheer(text):
    s = nrm(text)
    if not s:
        return False
    # Normalize runs of long-vowel marks.
    t = re.sub(r"ー+", "ー", s)
    if _whole(t, _CHEERS):
        return True
    # わわわ, わあああ, ふーふー, おおおお etc.
    if re.fullmatch(r"(?:わ[あわぁー]*|うお[おうー]*|ふ[うぅー]*|きゃ[あゃー]*|お[おー]*|い[えぇ]ー+い?|い[えぇ]い)+", t):
        # Single ordinary characters are already excluded by the rescan's JA-length check.
        return len(t) >= 2
    return False


def noise_loop(text):
    s = nrm(text)
    if len(s) < 4:
        return False
    # Whole candidate is one repeated kana or a short interjection.
    if re.fullmatch(r"([ぁ-ゖ])\1{3,}", s.replace("ー", "")):
        return True
    m = re.fullmatch(r"(.{1,4}?)\1{2,}", s)
    if m:
        unit = m.group(1)
        if unit in {V.kana(x) for x in _INTERJ} or pure_cheer(unit) or unit in ("あは", "はあ", "ふふふ"):
            return True
    if re.fullmatch(r"(?:あ?は){3,}|(?:あ?は){2,}は?|(?:ふ){3,}|(?:えへ){2,}へ?|(?:うふ){2,}", s):
        return True
    # A long single-kana ASR loop that overwhelms a short prefix/suffix.
    m = re.search(r"([ぁ-ゖー])\1{7,}", s)
    if m and len(m.group(0)) >= 0.8 * len(s):
        return True
    return False


def distance(s, e, c):
    return max(0.0, c["start"] - e, s - c["end"])


def overlap(s, e, c):
    return max(0.0, min(e, c["end"]) - max(s, c["start"]))


def similar(text, other, overlapping=False):
    a, b = collapse(text), collapse(other)
    if not a or not b:
        return False
    if a == b:
        return True
    # A fragment already contained in the adjacent cue. Very short fragments need
    # actual overlap, otherwise a separate short reply could be lost.
    if a in b:
        return len(a) >= 3
    # Candidate repeats the whole adjacent cue with only a tiny ASR addition.
    if b in a and len(b) >= 4 and len(a) - len(b) <= 1:
        return True
    if min(len(a), len(b)) >= 5 and abs(len(a) - len(b)) <= max(1, int(0.15 * max(len(a), len(b)))):
        return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.88
    return False


class Energy:
    def __init__(self, sh, threshold=-50.0):
        self.sh = sh
        self.threshold = threshold
        self.intervals = []
        self.noise_db = -30.0
        self.audio = None
        self.kind = None
        p = sh.silence
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            self.noise_db = float(d.get("noise_db", -30))
            for x in d.get("intervals", d.get("silence", [])):
                if isinstance(x, dict):
                    self.intervals.append((float(x["start"]), float(x["end"])))
                else:
                    self.intervals.append((float(x[0]), float(x[1])))
            self.intervals.sort()
        if sh.audio.exists():
            try:
                import soundfile
                self.audio = soundfile.SoundFile(str(sh.audio))
                self.kind = "sf"
            except Exception:
                try:
                    w = wave.open(str(sh.audio), "rb")
                    if w.getsampwidth() == 2:
                        self.audio = w
                        self.kind = "wave"
                    else:
                        w.close()
                except Exception:
                    self.audio = None

    def close(self):
        if self.audio is not None:
            self.audio.close()
            self.audio = None

    def _frames(self, s, e):
        if self.audio is None or e <= s:
            return None
        try:
            if self.kind == "sf":
                import numpy as np
                sr = self.audio.samplerate
                i0 = max(0, int(s * sr))
                i1 = min(len(self.audio), int(e * sr))
                if i1 <= i0:
                    return None
                self.audio.seek(i0)
                data = self.audio.read(i1 - i0, dtype="float32", always_2d=True)
                if data.shape[1] > 1:
                    data = data.mean(axis=1)
                else:
                    data = data[:, 0]
                step = max(1, int(sr * 0.1))
                return [20 * math.log10(float(np.sqrt(np.mean(data[k:k + step] ** 2))) + 1e-12)
                        for k in range(0, len(data), step)]
            sr = self.audio.getframerate()
            ch = self.audio.getnchannels()
            i0 = max(0, int(s * sr))
            i1 = min(self.audio.getnframes(), int(e * sr))
            if i1 <= i0:
                return None
            self.audio.setpos(i0)
            a = array.array("h", self.audio.readframes(i1 - i0))
            if sys.byteorder != "little":
                a.byteswap()
            step = max(1, int(sr * 0.1)) * ch
            return [20 * math.log10(math.sqrt(sum(x * x for x in a[k:k + step]) / len(a[k:k + step])) / 32768 + 1e-12)
                    for k in range(0, len(a), step)]
        except (OSError, RuntimeError, ValueError, wave.Error):
            return None

    def silent(self, s, e):
        if e <= s:
            return False
        covered = 0.0
        last = s
        for a, b in self.intervals:
            if b <= s:
                continue
            if a >= e:
                break
            x, y = max(a, s, last), min(b, e)
            if y > x:
                covered += y - x
                last = y
        frames = self._frames(s, e)
        if frames is not None:
            # Every 100 ms frame must be ultra-low: preserve a short quiet reply.
            if max(frames) < self.threshold:
                return True
            # The existing silence map uses -30 dB. Trust it only when the audio is
            # also well below that level, so quiet speech is not discarded.
            if covered >= (e - s) - 0.02 and max(frames) < min(self.noise_db - 10, -40.0):
                return True
            return False
        return covered >= (e - s) - 0.02


def adjacent(cs, s, e, proximity):
    """Overlapping cues plus the immediately preceding and following cues."""
    near = [c for c in cs if distance(s, e, c) <= proximity]
    result = [c for c in near if overlap(s, e, c) > 0]
    prev = [c for c in near if c["end"] <= s]
    nxt = [c for c in near if c["start"] >= e]
    if prev:
        result.append(max(prev, key=lambda c: c["end"]))
    if nxt:
        result.append(min(nxt, key=lambda c: c["start"]))
    # Zero-length candidates: include exact-time cues.
    for c in near:
        if c not in result and c["start"] <= s and c["end"] >= e:
            result.append(c)
    return result


def filter_candidates(sh, cand, cues, threshold=-50.0, proximity=0.8):
    """cand rows: (start, end, text, coverage, flag, why). Returns kept rows and stats."""
    cs = sorted([c for c in cues if c.get("seg") != "encore_movie_caption"], key=lambda c: (c["start"], c["end"]))
    energy = Energy(sh, threshold)
    kept, dropped = [], []
    stats = {"silence": 0, "dup": 0, "cheer": 0}
    try:
        for row in cand:
            s, e, t = row[:3]
            reason = ""
            if energy.silent(s, e):
                reason = "silence"
            else:
                near = adjacent(cs, s, e, proximity)
                for c in near:
                    if similar(t, V.ja(c), overlap(s, e, c) > 0):
                        reason = "dup"
                        break
                if not reason:
                    # A candidate spanning the boundary of two consecutive cues.
                    ordered = sorted(near, key=lambda c: c["start"])
                    for x, y in zip(ordered, ordered[1:]):
                        if distance(x["start"], x["end"], y) <= 0.3:
                            a = collapse(t)
                            if len(a) >= 4 and a in collapse(V.ja(x)) + collapse(V.ja(y)) and (
                                overlap(s, e, x) > 0 or overlap(s, e, y) > 0
                            ):
                                reason = "dup"
                                break
                if not reason:
                    # Overlapping rescan windows can produce the same new candidate twice.
                    for prev in kept:
                        ov = max(0.0, min(e, prev[1]) - max(s, prev[0]))
                        shorter = max(0.01, min(e - s, prev[1] - prev[0]))
                        if ov >= 0.5 * shorter and collapse(t) and (
                            collapse(t) == collapse(prev[2]) or
                            (len(collapse(t)) >= 3 and collapse(t) in collapse(prev[2]))
                        ):
                            reason = "dup"
                            break
                if not reason:
                    if pure_cheer(t) or noise_loop(t):
                        reason = "cheer"
                    elif THANKS.fullmatch(nrm(t)):
                        # Only thank-you bleed: keep a standalone missing intro thank-you.
                        for c in near:
                            cj = nrm(V.ja(c))
                            if THANKS.fullmatch(cj):
                                reason = "cheer"
                                break
                            if (V.speaker(c) == "Crowd" or pure_cheer(V.ja(c))) and overlap(s, e, c) >= 0.5 * max(0.01, e - s):
                                reason = "cheer"
                                break
            if reason:
                stats[reason] += 1
                dropped.append((row, reason))
            else:
                kept.append(row)
    finally:
        energy.close()
    return kept, stats, dropped


def summary(kept, total, stats):
    return (f"filtered: kept {kept} / {total} (dropped: {stats['silence']} silence, "
            f"{stats['dup']} dup, {stats['cheer']} cheer)")
