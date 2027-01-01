"""Read-only pre-gate checks: allowed gaps, repeated English, and check_cues."""
from __future__ import annotations
import argparse, ast, contextlib, io, json, os, subprocess, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path
from .common import fmt, script
from . import viewdata as V
from . import allow_gaps
from .review_pack import load_crops, window, noise, chant, n
from .allow_gaps import subtract

# Both the Japanese and the English must express the same short, repeatable phrase.
REPEATS = [
    ("thanks", r"(?:どうも|みなさん|皆さん|はい|ほんとに|本当に|ご来場いただきまして|本日は)*(?:ありがとう|有難う|ありがとー|ありがと)(?:ございます|ございました)?",
     r"(?:(?:thank you|thanks|thankyou)(?: very much| so much)?(?:,? (?:everyone|everybody|all))?.*)"),
    ("support", r"(?:はい|本日も|本日は|今日も|今日は|今日|一日|1日|いっしょに|最後まで|どうぞ)*よろしく(?:お願い(?:します|いたします)|おねがいします|します)?",
     r".*(?:support|care of|after us|nice to meet|pleased to meet|please work with|pleasure).*"),
    ("greeting", r"(?:はい|みなさん|皆さん|皆さんー)*(?:おはようございます|おはよう|こんにちは|こんばんは|さようなら|さよなら|さようならー|またね|バイバイ|お疲れ様でした|お疲れさまでした|おめでとう|おめでとうございます|おめでとうございました)",
     r"(?:(?:hi|hello|hey|everyone|everybody|good morning|good evening|good afternoon|goodbye|bye|see you|good work|great work|congratulations|congrats|happy birthday)[ ,!.]*)"),
    ("agreement", r"(?:はい|はーい|うん|うんうん|ええ|そう|そうですね|そうです|そうなんです|そうなんですよ|そうそう|そうだね|そうだよ|本当|本当に|ほんとに|ホント|確かに|なるほど)+",
     r"(?:yes|yeah|yep|right|that's right|that's true|true|exactly|really|indeed|i see|okay|ok|sure)[.!?]*"),
    ("reaction", r"(?:え+|えー|あれ|えっ|へえ|へー|すごい|すごいね|かわいい|可愛い)",
     r"(?:huh|what|eh|wow|amazing|cute|oh)[.!?]*"),
    ("chant", r"(?:アンコール|あんこーる|エンコール|アンコレ|せーの|いくぞ|いけ|がんばれ|頑張れ|イエーイ|イェーイ|やったー|go|wow|ええい)+",
     r"(?:(?:encore|go|se-no|ready|let's go|lets go|yay|woo|fight|do your best|we did it)[ ,!.—-]*)"),
]


def real_repeat(c, cc):
    import re
    ja = V.norm(cc.cue_ja(c))
    en = cc.norm(cc.cue_en(c)).strip()
    en_plain = en.rstrip(".!?").strip()
    if not ja:
        return False
    for _, jp, ep in REPEATS:
        if re.fullmatch(jp, ja, re.I) and re.fullmatch(ep, en_plain, re.I):
            # Long English sentences are not short ritual replies.
            if len(en.split()) <= 9:
                return True
    return False


def copy_groups(cues, cc):
    groups = []
    i = 0
    while i < len(cues):
        en = cc.cue_en(cues[i])
        j = i + 1
        while j < len(cues) and cc.cue_en(cues[j]) == en and en.strip():
            j += 1
        if j-i >= 3:
            ids = list(range(i, j))
            if not all(cc.is_ritual(en, cc.cue_ja(cues[k]), cues[k]) for k in ids):
                groups.append(("consecutive", ids, en))
        i = j
    by_en = defaultdict(list)
    for i, c in enumerate(cues):
        en = cc.cue_en(c)
        if en.strip():
            by_en[en].append(i)
    for en, ids in by_en.items():
        if len(ids) >= 3 and len({cc.cue_ja(cues[k]) for k in ids}) >= 2:
            if not all(cc.is_ritual(en, cc.cue_ja(cues[k]), cues[k]) for k in ids):
                # Avoid printing the same consecutive group twice.
                if not any(g[1] == ids for g in groups):
                    groups.append(("repeat", ids, en))
    return groups


def select(sh, ver, explicit=None):
    W = sh.w
    if explicit:
        p = V.resolve(sh, explicit)
        if not p.exists():
            raise SystemExit(f"pregate: cues not found: {p}")
        return p
    candidates = [W / f"stitched_{ver}.json", W / "versions" / f"{ver}_cues.json"]
    for p in candidates:
        if p.exists():
            return p
    p = W / "versions" / f"{ver}_translated_cues.json"
    if p.exists():
        return p
    raise SystemExit(f"pregate: no cues for {ver}; pass --cues FILE")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs pregate", description=__doc__)
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--ver", required=True, help="version, e.g. v01 or v01_translated")
    ap.add_argument("--cues", help="explicit cue JSON (default: stitched_<ver>.json, then versions/<ver>_cues.json)")
    ap.add_argument("--ass", help="explicit ASS file to check")
    ap.add_argument("--max-dur", type=float)
    ap.add_argument("--limit", type=int, default=40, help="maximum issue lines printed; 0 = all")
    a = ap.parse_args(argv)
    sh = V.ReadShow(a.workdir)
    W = sh.w
    cp = select(sh, a.ver, a.cues)
    data = json.loads(cp.read_text(encoding="utf-8-sig"))
    cues = data if isinstance(data, list) else data.get("cues", [])
    off = float(data.get("offset_sec", 0) or 0) if isinstance(data, dict) else 0

    checker = script("check_cues.py")
    sys.path.insert(0, str(checker.parent))
    import check_cues as cc

    gap_path = allow_gaps.default_path(sh, a.ver)
    with contextlib.redirect_stdout(io.StringIO()):
        # The gate leaves a manual-only allow-gaps file unchanged.
        if gap_path.exists() and not any(g.get("auto") == allow_gaps.AUTO for g in allow_gaps.read_list(gap_path)):
            gaps = allow_gaps.read_list(gap_path)
        else:
            gaps = allow_gaps.initialize(sh, gap_path, a.ver, dry_run=True)

    issues = []
    holes = []
    if sh.silence.exists():
        with contextlib.redirect_stdout(io.StringIO()):
            holes = allow_gaps.check(sh, cp, gaps, limit=1)
    else:
        issues.append(f"CHECK  silence map missing: {sh.silence}")

    ass = V.resolve(sh, a.ass) if a.ass else None
    if not ass and not a.cues and cp.name != f"{a.ver}_translated_cues.json" :
        for p in (W / "versions" / f"{a.ver}_pre_onset.ass", W / "versions" / f"{a.ver}.ass"):
            if p.exists():
                ass = p
                break
    if ass and not ass.exists():
        raise SystemExit(f"pregate: ASS not found: {ass}")

    with tempfile.TemporaryDirectory(prefix="subs-pregate-") as tmp:
        gp = Path(tmp) / "allow_gaps.json"
        gp.write_text(json.dumps(gaps, ensure_ascii=False), encoding="utf-8")
        cmd = [sys.executable, str(checker), str(cp), "--dur", str(sh.dur),
               "--silence", str(sh.silence), "--allow-gaps", str(gp)]
        if sh.glossary.exists():
            cmd += ["--glossary", str(sh.glossary)]
        if ass:
            cmd += ["--ass", str(ass)]
        md = a.max_dur or sh.get("max_dur")
        if md:
            cmd += ["--max-dur", str(md)]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        run = subprocess.run(cmd, cwd=W, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    groups = copy_groups(cues, cc)
    real = copied = 0
    for kind, ids, en in groups:
        locations = ", ".join(str(i) for i in ids[:12]) + (" …" if len(ids) > 12 else "")
        if all(cues[i].get("ritual_ok") or real_repeat(cues[i], cc) for i in ids):
            real += 1
            issues.append(f'REAL-REPEAT  {en!r}  cues [{locations}] -> set "ritual_ok": true on these cues')
        else:
            copied += 1
            detail = " | ".join(f'{i} {fmt(float(cues[i]["start"])+off)}: {V.clean(cc.cue_ja(cues[i]), 28)}'
                                for i in ids[:6])
            issues.append(f"COPY-FORWARD  {en!r} -> check/retranslate: {detail}")

    crops = []
    seen = set()
    for name, cache in load_crops(W).items():
        for k, result in cache.items():
            wa, wb = window(k)
            crops.append((wa, wb, result))

    listed = 0
    speech_holes = 0
    for s, e, kind, inside in holes:
        parts = [(name, x, y) for name, x, y in inside if y > x]
        if not parts:
            continue
        texts, speech = [], []
        uncovered = []
        for name, x, y in parts:
            uncovered += [(name, p, q) for p, q in subtract(x, y, [(wa, wb) for wa, wb, _ in crops])
                          if q-p >= .5]
            for wa, wb, result in crops:
                if wb <= x or wa >= y:
                    continue
                for T in ("T0.0", "T0.4"):
                    for seg in result.get(T, []) or []:
                        sa, sb = float(seg["s"]), float(seg["e"])
                        mid = (sa+sb)/2
                        t = str(seg.get("t") or "").strip()
                        if not t or not (x <= mid <= y) or sb <= x or sa >= y:
                            continue
                        if n(t) not in {n(v) for v in texts}:
                            texts.append(t)
                        if not noise(t) and not chant(t, name) and t not in speech:
                            speech.append(t)
        # A hole fully checked by crops and containing only discarded non-speech still needs approval
        # in the actual gate. Keep it visible, but mark it as ready for a quick approval.
        talk = ", ".join(f"{name} {fmt(x)}-{fmt(y)}" for name, x, y in parts)
        crop = V.clean(" / ".join(texts), 120)
        if speech:
            speech_holes += 1
            label = "HOLE-SPEECH"
            advice = f'check crop: {V.clean(" / ".join(speech), 120)}'
        elif uncovered:
            label = "HOLE"
            advice = "crop missing/incomplete" + (f"; crop text: {crop}" if crop else "; no crop text")
        else:
            label = "HOLE"
            advice = "crops contain no clear speech" + (f"; crop text: {crop}" if crop else "")
        listed += 1
        issues.append(f"{label}  {fmt(s)}-{fmt(e)}  [{talk}]  {advice}")

    other = 0
    hard = {"EMPTY_EN", "OVER", "OVERLAP", "ASS_EMPTY", "PLACEHOLDER", "REJECT", "MARKUP"}
    for line in run.stdout.splitlines():
        tag = line.strip().split(" ", 1)[0]
        if tag in hard:
            other += 1
            detail = line.strip()
            try:
                val = ast.literal_eval(line.strip()[len(tag):].strip())
                idx = val[0] if isinstance(val, tuple) and tag not in ("ASS_EMPTY", "PLACEHOLDER") else None
                if isinstance(idx, int) and 0 <= idx < len(cues):
                    detail += f"  at {fmt(float(cues[idx]['start'])+off)}"
            except (ValueError, SyntaxError):
                pass
            issues.append("CHECK  " + V.clean(detail, 220))

    stats = {}
    for line in run.stdout.splitlines():
        if line.startswith(("empty_en=", "copyforward_groups=", "speech_holes=")):
            for token in line.split():
                if "=" in token:
                    k, value = token.split("=", 1)
                    if value.isdigit():
                        stats[k] = int(value)
    if run.returncode and "FAIL" not in run.stdout.splitlines():
        issues.append("CHECK  check_cues error: " + V.clean(run.stdout[-500:], 500))
    if ass:
        count = sum(1 for line in ass.read_text(encoding="utf-8-sig").splitlines() if line.startswith("Dialogue:"))
        if count != len(cues):
            issues.append(f"CHECK  {ass.name} has {count} dialogue lines; cue file has {len(cues)}")

    try:
        shown_path = cp.relative_to(W)
    except ValueError:
        shown_path = cp
    status = "ISSUES" if issues or holes or run.returncode else "PASS"
    print(f"PREGATE {status} {a.ver} ({len(cues)} cues, {shown_path}; dry run, nothing promoted)")
    print(f"repeats: {real} likely real, {copied} possible copy-forward | "
          f"holes: {len(holes)} unresolved, {listed} in talk ({speech_holes} with possible speech) | "
          f"check_cues: {'PASS' if run.returncode == 0 else 'FAIL'}"
          f" (empty={stats.get('empty_en', '?')}, overlap={stats.get('overlap_flags', '?')},"
          f" long={stats.get('over_max_dur', '?')}, glossary={stats.get('glossary_rejects', '?')})")
    if real:
        mirrors = [p for p in (W / f"stitched_{a.ver}.json", W / "versions" / f"{a.ver}_cues.json") if p.exists()]
        targets = ", ".join(str(p.relative_to(W)) for p in dict.fromkeys([cp] + mirrors)) if not a.cues else str(shown_path)
        print(f"real repeats: mark verified cues in {targets}; gate reads stitched_<ver>.json")
    if listed:
        print("holes without clear speech: approve only after verification with subs init-allow-gaps --approve FILE")
    limit = len(issues) if a.limit == 0 else max(0, a.limit)
    for line in issues[:limit]:
        print(line)
    if len(issues) > limit:
        print(f"... {len(issues)-limit} more; use --limit 0")
    sys.exit(0 if status == "PASS" else 1)
