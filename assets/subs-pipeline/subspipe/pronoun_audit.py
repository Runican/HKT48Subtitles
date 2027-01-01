"""Compact pronoun/POV audit for cues whose speaker changed."""
from __future__ import annotations
import re
from . import viewdata as V

JA_PRON = re.compile(
    r"私たち|私達|私|わたくし|わたし|あたし|僕|ぼく|俺|おれ(?=[はがのもにを]|$)|自分|"
    r"うち(?=[はがのもにら]|$)|あなた|あんた|君|きみ(?=[はがのもにをたち])|お前|おまえ|"
    r"みんな|彼女|彼ら|彼|あの人|この人|その人|あの子|この子|その子|こいつ|そいつ|あいつ"
)

_TRIVIAL = [
    "よろしくお願いします", "よろしくおねがいします", "お願いします", "ありがとうございました",
    "ありがとうございます", "ありがとう", "有難うございます", "こんにちは", "こんばんは", "おはようございます",
    "おはよう", "さようなら", "バイバイ", "お疲れ様でした", "お疲れ様です", "お疲れさまでした",
    "メリークリスマス", "おめでとうございます", "おめでとう", "せーの", "はい", "はーい", "うん",
    "ええ", "えー", "えっと", "あの", "あー", "あ", "え", "お", "ん", "うーん", "まあ",
    "イェーイ", "イエーイ", "わー", "わあ", "ふー", "おー", "やった", "そう", "そうです",
    "そうですね", "そうなんです", "なるほど", "へえ", "へー", "どうも", "じゃあ", "では",
    "拍手", "歓声", "あはは", "はは", "ふふ", "えっ", "あっ",
    "今日も一日", "今日は一日", "今日一日", "本日も", "今日も",
]
_TRIVIAL_RE = re.compile("(?:" + "|".join(map(re.escape, sorted(set(_TRIVIAL), key=len, reverse=True))) + ")+")
_EN_TRIVIAL = re.compile(
    r"^(?:(?:thank you(?: very much| so much)?|thanks(?: everyone)?|yes|yeah|okay|ok|hello|hi|"
    r"good evening|good morning|yay|wow|please support me|please support us|please|"
    r"ready,? go|bye(?:-bye)?|congratulations|right|haha+|ha)[.!?,\\s]*)+$", re.I)

# Giving/receiving, reported speech and feelings: the omitted person can flip the POV.
INTERACTION = re.compile(
    r"くれ|もら|貰|あげ[たてる]|言われ|言った|言って|言う|聞かれ|聞いた|らしい|"
    r"好き|嫌い|会[いたっ]|一緒"
)
SHORT_POV = re.compile(
    r"たい|たく|欲し|ほし|思う|思っ|した|して|する|やる|やっ|食べ|持っ|書い|買っ|"
    r"行[くきたいっ]|来[たてる]|見[たてる]|知って|知ら|ですか|だよね|でしょ|じゃん|かな|"
    r"[?？]|だな|てね|ました|でした|たよ|るよ"
)
EN_THIRD = re.compile(r"\b(she|she's|her|hers|he|he's|him|his|they|their|them)\b", re.I)
EN_YOU = re.compile(r"\b(you|your|you're)\b", re.I)
EN_ANY = re.compile(r"\b(I|I'm|I've|I'd|I'll|me|my|mine|myself|she|she's|her|hers|he|he's|him|his|you|your|you're|we|our|us|they|their|them)\b", re.I)


def trivial(c):
    j = V.norm(V.ja(c))
    e = V.en(c).strip()
    if j:
        if _TRIVIAL_RE.fullmatch(j):
            return True
        k = V.kana(j)
        return bool(re.fullmatch(r"(?:あ?は)+は?|(?:ふ){2,}|(?:えへ)+|(?:[あいうえおんわー])+|(?:うん)+|(?:はい)+", k))
    return not e or bool(_EN_TRIVIAL.fullmatch(e))


def risk(c):
    """Return a short reason, or '' when the changed-speaker line needs no pronoun review."""
    if trivial(c):
        return ""
    j, e = V.ja(c), V.en(c)
    if not j:
        return "en-pronoun" if EN_ANY.search(e) else ""
    m = JA_PRON.findall(j)
    if m:
        return "pronoun:" + ",".join(dict.fromkeys(m))
    n = V.norm(j)
    # For translated cues, dropped-subject review follows the existing English pronoun pass.
    if e and not EN_ANY.search(e):
        return ""
    # Routine self-introduction ending in the speaker's name.
    if re.search(r"(?:です|でございます)(?:よ)?(?:よろしくお願いします)?$", n) and re.search(r"出身|期生|こと", n) and not INTERACTION.search(j):
        return ""
    if INTERACTION.search(j):
        return "dropped-subject:interaction"
    if e and EN_THIRD.search(e):
        return "dropped-subject:third-person"
    if len(n) <= 15 and (SHORT_POV.search(j) or (e and EN_YOU.search(e))):
        return "dropped-subject:short"
    if e and EN_YOU.search(e) and re.search(r"[?？]|でしょ|じゃん|よね|だな", j):
        return "dropped-subject:address"
    return ""


def select(cues):
    out = []
    for c in cues:
        if not c.get("speaker_changed_from"):
            continue
        r = risk(c)
        if r:
            out.append((c, r))
    return out
