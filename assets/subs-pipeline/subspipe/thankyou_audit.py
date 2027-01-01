"""thankyou-audit: report-only check of the member-intro beat.

Usual beat: catchphrase -> crowd calls member name -> brief applause -> member says
"arigatou gozaimasu" right before starting today's topic.
  CHEER_PINNED  thank-you sits near the cheer/catchphrase, >= --gap s before the next line
  MISSING_TY    intro beat has a gap >= --missing-gap s and no thank-you cue
Prints only a summary and flagged lines. Never writes or changes any file; thankyou-fix is separate.
Default input: <workdir>/cues_ja.json, else segments/intro/cues_ja.json.
"""
from __future__ import annotations
import argparse, re
from .common import fmt
from . import viewdata as V

TY = re.compile(r"^(?:はい|ええ|どうも|本当に|ほんとに|皆さん|みなさん)*(?:ありがとう|有難う|有り難う|ありがとー|ありがと)")
EN_TY = re.compile(r"^(?:thank\s+you|thanks)\b", re.I)
CHEER = re.compile(r"^(?:わ+|わあ+|うおお+|お+|いえー*い|いぇー*い|いえい|いぇい|ふー+|ふ+|ふぅ+|きゃ+|やった+|拍手|歓声|ぱちぱち|はーい|せーの)+$")
PLEASE = re.compile(r"^(?:(?:はい)?(?:今日|本日)?(?:は)?(?:も)?(?:一日|1日)?(?:どうぞ)?)?(?:よろしく)?お願いします$|^よろしくお願いします$")
INTRO_CTX = re.compile(r"出身|歳|才|期生|チーム|HKT|高校|中学|研究生|こと|学年")
NOT_NAME = re.compile(r"(?:そう|こう|ああ|いい|好き|嫌い|大丈夫|本当|ほんと|同じ|素敵|最高|初めて|以上|それ|これ|あれ|どれ|なん|の|ん|もの|こと|わけ|はず|みたい|そう|すごい|楽しみ|大変|無理|嘘|うそ|全部|一緒|今日|明日|今|私|僕|自分|です)です(?:よ)?$")


def key(s):
    return V.kana(V.norm(s))


def squeeze(s):
    """Remove elongation for name-call matching."""
    s = key(s).replace("ー", "")
    return re.sub(r"(.)\1+", r"\1", s)


def is_ty(c):
    t = key(V.ja(c))
    if t:
        return bool(TY.match(t))
    return bool(EN_TY.search(re.sub(r"\{[^}]*\}", "", V.en(c)).strip()))


def pure_ty(c):
    if not is_ty(c):
        return False
    t = key(V.ja(c))
    if not t:
        return len(V.en(c)) <= 40
    rest = re.sub(r"はい|どうも|本当に|ほんとに|皆さん|みなさん|ありがとう|有難う|有り難う|ありがとー|ありがと|ございました|ございます|でした|です|ー", "", t)
    return len(rest) <= 2


def is_intro_name(n):
    return bool(re.fullmatch(r"intro(?:[_-]?\d+)?", n or "", re.I))


class Lexicon:
    def __init__(self, sh):
        self.names, self.catches = set(), set()
        p = sh.glossary
        if not p.is_absolute():
            p = sh.w / p
        if not p.exists():
            return
        cast = {x.casefold() for x in V.cast_names(sh)}
        for e in V.glossary_entries(p):
            if e.get("type") in ("member", "nick"):
                member = {str(e.get("en_full") or "").casefold(), str(e.get("en") or "").casefold()}
                if not cast or member & cast:
                    for a in V.aslist(e.get("ja")):
                        if len(key(a)) >= 2:
                            self.names.add(squeeze(a))
            if e.get("type") == "catchphrase":
                for a in V.aslist(e.get("ja")):
                    if len(key(a)) >= 5:
                        self.catches.add(key(a))
            for a in V.aslist(e.get("catch_ja")):
                if len(key(a)) >= 5:
                    self.catches.add(key(a))

    def name_call(self, c):
        t = squeeze(V.ja(c))
        if not t or len(t) > 16:
            return False
        base = re.sub(r"(?:さん|ちゃん|くん|様|さま)$", "", t)
        return t in self.names or base in self.names

    def catch(self, c):
        t = key(V.ja(c))
        return any(a in t for a in self.catches)


def crowd(c, lex):
    if V.speaker(c) == "Crowd" or c.get("speaker") == "Crowd":
        return True
    t = key(V.ja(c))
    return bool(t and CHEER.fullmatch(t))


def self_intro(cs, i, lex):
    c = cs[i]
    if crowd(c, lex) or pure_ty(c):
        return False
    raw = V.ja(c)
    if re.search(r"[?？]\s*$", raw):
        return False
    t = key(raw)
    original = t
    t = re.sub(r"(?:(?:はい)?(?:今日|本日)?(?:は)?(?:も)?(?:一日|1日)?(?:どうぞ)?)?(?:よろしく)?お願いします$", "", t)
    t = re.sub(r"でー+す", "です", t)
    if not re.search(r"(?:です|でございます)(?:よ)?$", t):
        return False
    if NOT_NAME.search(t):
        return False
    # Remove a leading thank-you in a combined cue.
    body = re.sub(r"^(?:はい)?(?:ありがとうございます|ありがとう)", "", t)
    namepart = re.sub(r"(?:です|でございます)(?:よ)?$", "", body)
    sq = squeeze(namepart)
    if any(sq.endswith(n) for n in lex.names):
        return True
    ctx = [raw]
    for j in range(i - 1, max(-1, i - 3), -1):
        if c["start"] - cs[j]["end"] > 3:
            break
        ctx.append(V.ja(cs[j]))
    context = " ".join(ctx)
    # A name + です is short; avoid ordinary descriptive sentences ending in です.
    if len(body) > 45:
        return False
    if re.search(r"出身|期生", body) or re.search(r"こと.+です", body):
        return True
    if re.search(r"(?:チーム|HKT48)", body) and not re.search(r"HKT48(?:チーム\w+)?です$", body):
        return True
    # Previous cue often ends in ...出身、20歳の or ...出身!
    if len(ctx) > 1 and re.search(r"(?:の|出身|歳|才)$", key(ctx[1])) and INTRO_CTX.search(context):
        return len(body) <= 25
    # "<name>です。よろしくお願いします。"
    if original != t and "よろしく" in original and len(body) <= 25:
        return True
    return False


def audit_segment(cs, lex, gap=1.2, missing_gap=1.0):
    blocks, flags = [], []
    used = set()
    covered_ends = set()
    i = 0
    while i < len(cs):
        c = cs[i]
        anchor = self_intro(cs, i, lex) or (not is_ty(c) and lex.catch(c))
        if not anchor and crowd(c, lex):
            # A crowd call followed by thanks, or a crowd name call followed by a gap.
            j = i + 1
            while j < len(cs) and crowd(cs[j], lex):
                j += 1
            if j < len(cs) and is_ty(cs[j]):
                anchor = True
            elif j < len(cs) and (lex.name_call(c) or V.speaker(c) == "Crowd"):
                # Only treat a crowd call as an intro beat when the preceding line looks like one.
                prev = cs[i - 1] if i else None
                if prev and (lex.catch(prev) or self_intro(cs, i - 1, lex) or
                             re.search(r"出身|期生|せーの|自己紹介", V.ja(prev))):
                    anchor = True
        if not anchor and is_ty(c) and i > 0:
            prev = cs[i - 1]
            # Catchphrases are often not in the glossary. A thank-you after a pause,
            # followed by the member's topic, is still an intro beat.
            nxt = cs[i + 1] if i + 1 < len(cs) else None
            topic = key(V.ja(nxt)) if nxt else ""
            if crowd(prev, lex) or lex.name_call(prev):
                anchor_prev = True
            else:
                anchor_prev = bool(
                    c["start"] - prev["end"] >= 0.5
                    and re.match(r"(?:はい)?(?:私|わたし|僕|今日|本日|早速|今回|まずは)", topic)
                    and not is_ty(prev)
                )
            if anchor_prev:
                # Represent the preceding cue as the start of this beat.
                if (i - 1) not in covered_ends:
                    blocks.append((i - 1, i - 1))
                check(cs, i - 1, i - 1, lex, gap, missing_gap, flags, used)
                used.add(i)
                i += 1
                continue
        if not anchor:
            i += 1
            continue

        end = i
        j = i + 1
        while j < len(cs):
            x = cs[j]
            if x["start"] - cs[end]["end"] > 5:
                break
            t = key(V.ja(x))
            if is_ty(x):
                break
            if crowd(x, lex) or PLEASE.fullmatch(t):
                end = j
                j += 1
                continue
            # Untagged short crowd name call right after a self-introduction.
            if lex.name_call(x) and len(t) <= 12:
                end = j
                j += 1
                continue
            # Pre-diarization cues have no Crowd tags: recognize a short call between
            # a self-introduction and the thank-you / topic.
            if j == i + 1 and j + 1 < len(cs) and self_intro(cs, i, lex) and 0 < len(t) <= 8:
                after = cs[j + 1]
                if is_ty(after) or (
                    after["start"] - x["end"] >= missing_gap
                    and re.match(r"(?:はい)?(?:私|わたし|僕|今日|本日|早速|今回)", key(V.ja(after)))
                ):
                    end = j
                    j += 1
                    continue
            break
        blocks.append((i, end))
        covered_ends.add(end)
        check(cs, i, end, lex, gap, missing_gap, flags, used)
        i = end + 1
    return len(blocks), flags


def check(cs, start, end, lex, gap, missing_gap, flags, used):
    a = cs[end]
    j = end + 1
    if j >= len(cs):
        return
    c = cs[j]
    if is_ty(c):
        if j in used:
            return
        used.add(j)
        if not pure_ty(c):
            return  # thank-you and topic share one cue
        k = j + 1
        while k < len(cs) and crowd(cs[k], lex):
            k += 1
        if k >= len(cs):
            return
        n = cs[k]
        before = max(0.0, c["start"] - a["end"])
        after = max(0.0, n["start"] - c["end"])
        if after + 1e-6 >= gap and after + 1e-6 >= before:
            flags.append(dict(start=c["start"], end=c["end"], flag="CHEER_PINNED",
                              before=before, after=after, speaker=V.speaker(c),
                              text=V.ja(c) or V.en(c)))
        return
    g = max(0.0, c["start"] - a["end"])
    if g + 1e-6 >= missing_gap:
        sp = V.speaker(a)
        if sp in ("Crowd", "Member", "Generic"):
            for x in (cs[start], c):
                if V.speaker(x) not in ("Crowd", "Member", "Generic"):
                    sp = V.speaker(x)
                    break
        flags.append(dict(start=a["end"], end=c["start"], flag="MISSING_TY",
                          before=g, after=g, speaker=sp,
                          text=V.clean(V.ja(a) or V.en(a), 28) + " → " + V.clean(V.ja(c) or V.en(c), 28)))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs thankyou-audit", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--ver", help="version whose versions/<ver>_cues.json to audit")
    g.add_argument("--cues", help="explicit cues JSON (segment-relative offsets are applied)")
    ap.add_argument("--seg", action="append", help="audit this segment instead (repeatable; e.g. zenza_intro)")
    ap.add_argument("--gap", type=float, default=1.2, help="CHEER_PINNED minimum gap after the thank-you (s; default 1.2)")
    ap.add_argument("--missing-gap", type=float, default=1.0, help="MISSING_TY minimum gap (s; default 1.0)")
    a = ap.parse_args(argv)
    if a.gap < 0 or a.missing_gap < 0:
        ap.error("gap thresholds must be >= 0")
    sh = V.ReadShow(a.workdir)
    want = (lambda n: n in a.seg) if a.seg else is_intro_name
    cs, src = V.default_cues(sh, a.ver, a.cues, only=want)
    if not src:
        cs, src = V.default_cues(sh, prefer_latest=True)
    if not src:
        raise SystemExit("no intro cues found; use --ver or --cues")
    segs = V.segments(sh)
    groups = {}
    for c in cs:
        n = c.get("seg") or next((s for s, x, y in segs if x <= c["start"] < y), "")
        marked = not a.seg and (c.get("intro") is True or c.get("kind") == "intro")
        if want(n) or marked:
            groups.setdefault(n or "intro", []).append(c)
    lex = Lexicon(sh)
    total, flags = 0, []
    for n, group in groups.items():
        k, f = audit_segment(group, lex, a.gap, a.missing_gap)
        total += k
        flags += f
    flags.sort(key=lambda f: f["start"])
    print(f"thankyou-audit: {total} intro blocks checked, {len(flags)} flagged")
    if flags:
        print("time\tflag\tgap_before\tgap_after\tspeaker\ttext")
        for f in flags:
            print(f"{time_range(f)}\t{f['flag']}\t{f['before']:.2f}\t{f['after']:.2f}\t"
                  f"{V.clean(f['speaker'])}\t{V.clean(f['text'], 70)}")


def time_range(f):
    return f"{fmt(f['start'])}-{fmt(f['end'])}"


if __name__ == "__main__":
    main()
