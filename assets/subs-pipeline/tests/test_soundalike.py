#!/usr/bin/env python3
"""Tests for subs soundalike. Synthetic show only.

  python3 tests/test_soundalike.py
"""
import contextlib, csv, io, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from subspipe import soundalike as S

fails = 0
def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1

entries = [
    dict(id="tanaka-iori", type="member", ja=["田中伊桜莉", "いおり"], en="Iori", en_full="Tanaka Iori",
         team="H", reject=["田中慶豊", "無縁坂"]),
    dict(id="ishikawa-amiyu", type="member", ja=["石川歩実優", "あみゆん"], en="Amiyun",
         en_full="Ishikawa Amiyu", team="H"),
    dict(id="ikuno-rina", type="member", ja=["生野莉奈", "生野", "いくの"], en="Ikuno",
         en_full="Ikuno Rina", team="H"),
    dict(id="isuda", type="member", ja=["石松結菜", "石松"], en="Yui", en_full="Ishimatsu Yuina", team="H"),
    dict(id="center", type="term", ja=["センター"], en="center"),
]
cast = ["Tanaka Iori", "Ishikawa Amiyu", "Ikuno Rina"]

def cue(text, i=0):
    return dict(start=float(i + 1), end=float(i + 2), cue_id=f"mc:{i}", text_ja=text)

def scan(text, who=cast):
    return S.analyse([cue(text)], entries, who)[0]

def score(a, b):
    pa = S.phones([m for m, _ in S.morae(a)])
    pb = S.phones([m for m, _ in S.morae(b)])
    return S.pdist(pa, pb)

check("romaji name becomes kana", S.romaji_kana("Tanaka") == "たなか" and S.romaji_kana("Ryuto") == "りゅと")
targets, _, _, _, overrides = S.build_targets(entries, cast)
check("member reading comes from en_full", S.read_text("田中伊桜莉", overrides)[0] == "たなかいおり")
check("glossary kana nick is a target", any(t.reading == "あみゆん" and t.tier == 0 for t in targets))
check("morae keep small kana together", [m for m, _ in S.morae("きょー")] == ["きょ", "ー"])

check("identical readings have zero distance", score("あみゆん", "あみゆん") == 0)
check("voiced and unvoiced pairs are cheap", 0 < score("かきく", "がきく") < score("かきく", "なきく"))
check("ひ/し confusion is cheap", 0 < score("ひろこ", "しろこ") < score("ひろこ", "むろこ"))
check("long vowels are cheaper than full morae", 0 < score("あいち", "あいちー") < score("あいち", "あいちま"))
check("small tsu is cheaper than a full mora", 0 < score("なち", "なっち") < score("なち", "なりち"))
check("ん is cheaper than a full mora", 0 < score("あみゆ", "あみゆん") < score("あみゆ", "あみゆき"))

r = scan("田中優里です")
check("kanji mishearing of a full name is flagged", any(x["eid"] == "tanaka-iori" for x in r))
check("cast priority appears in reason", any(x["reason"].startswith("cast ") for x in r))
r = scan("アミューは元気")
check("katakana mishearing of a nickname is flagged", any(x["eid"] == "ishikawa-amiyu" for x in r))
r = scan("アミューサンタ")
check("mishearing inside a katakana run is flagged", any(x["eid"] == "ishikawa-amiyu" for x in r))
r = scan("無縁坂へ行く")
check("known reject spelling is flagged", any("known ASR trap" in x["reason"] for x in r))
check("correct spellings are not flagged", not scan("田中伊桜莉") and not scan("あみゆん") and not scan("アミユン"))
stops = S.load_stop()
check("stoplist loads", isinstance(stops, dict) and {"reading", "surface", "pairs", "plain_words"} <= set(stops))
check("stoplisted common word is not flagged", not scan("します"))

texts = ["田中優里です", "アミューは元気", "幾野"]
cues = [cue(texts[i % len(texts)], i) for i in range(45)]
original = json.dumps(cues, ensure_ascii=False)
rows, _ = S.analyse(cues, entries, cast)
check("analysis does not edit cues", json.dumps(cues, ensure_ascii=False) == original)
check("rows are sorted by score", [x["score"] for x in rows] == sorted([x["score"] for x in rows], reverse=True)
      or all(round(a["score"], 3) >= round(b["score"], 3) for a, b in zip(rows, rows[1:])))

with tempfile.TemporaryDirectory() as td:
    w = Path(td)
    def dump(p, d):
        p = w / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    dump("glossary.json", dict(entries=entries))
    dump("subs.json", dict(cast=cast, glossary=str(w / "glossary.json"), segments=[["mc", 10, 100]]))
    dump("versions/v01_cues.json", cues)
    before = (w / "versions/v01_cues.json").read_bytes()

    def run(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            S.main(["--workdir", str(w), *args])
        return out.getvalue()

    out = run("--ver", "v01")
    log = w / "logs/soundalike_v01.tsv"
    body = log.read_text(encoding="utf-8")
    data = list(csv.DictReader(io.StringIO(body), delimiter="\t"))
    check("TSV columns", body.splitlines()[0] == "time\tkey\tja_snippet\theard_reading\tcandidate\tscore\treason")
    check("default output is capped at 40", len(data) == 40 and len(rows) > 40)
    check("stdout contains the TSV", body in out)
    run("--ver", "v01", "--all")
    check("--all writes every flag", len(log.read_text(encoding="utf-8").splitlines()) - 1 == len(rows))
    saved = log.read_bytes()
    run("--ver", "v01", "--limit", "2", "--no-write")
    check("--no-write leaves the log alone", log.read_bytes() == saved)
    check("CLI leaves cues unchanged", (w / "versions/v01_cues.json").read_bytes() == before)

    dump("segments/mc/asr.json", dict(segments=[dict(start=1, end=2, text_ja_raw="アミューは元気", text_ja="あみゆんは元気")]))
    run("--raw")
    raw = (w / "logs/soundalike_raw.tsv").read_text(encoding="utf-8")
    check("--raw scans pre-cleanup ASR with segment offset", "アミュー" in raw and "0:00:11" in raw)

    (w / "versions/v01_cues.json").unlink()
    dump("cues_ja.json", [cue("田中優里です")])
    run()
    check("falls back to cues_ja before a version exists",
          "田中伊桜莉" in (w / "logs/soundalike_cues.tsv").read_text(encoding="utf-8"))

if fails:
    print(f"{fails} FAILED")
    sys.exit(1)
print("ALL PASS")
