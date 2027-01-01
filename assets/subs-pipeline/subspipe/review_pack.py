"""Compact, batched review of recovery candidates before the Diarizer handoff.

  subs review-pack  --workdir DIR [--ver v01_raw] [--batch 40]
  subs review-apply --workdir DIR [--ver v01_raw] [--decisions FILE ...]

Fill decisions with keep, drop, replace-text or retime.
  keep          insert the candidate; for an audit/stretched item, leave the existing cue unchanged
  drop          discard the candidate; use target=c0012 to drop an existing cue instead
  replace-text  insert/replace with text (Japanese); target selects an existing cue
  retime        insert/retime with start and/or end; target selects an existing cue
Add a row with id c0012 to edit another existing cue directly, or new1 with keep, text, start and end
to insert a line from a follow-up crop. Times are seconds or H:MM:SS.cc.
"""
from __future__ import annotations
import argparse, csv, difflib, hashlib, json, re
from collections import Counter
from pathlib import Path
from .common import fmt
from .checkpoint import atomic_json
from . import viewdata as V
from .rescan_filter import pure_cheer

TEMPS = ("T0.0", "T0.4")
STOCK = re.compile(
    r"(?:ご視聴|ご清聴|ご覧いただき|最後までご視聴いただき)(?:いただき)?(?:ありがとう|有難う)(?:ございました|ございます)"
    r"|チャンネル登録(?:と高評価)?(?:を)?(?:よろしく)?(?:お願いします|お願いしますね)?"
    r"|字幕(?:制作|作成).*|次回予告|音楽|bgm|music"
)
REPLY = re.compile(
    r"はい+|うん+|ええ|いいえ|いや|そう|ありがとう|ありがと|どうぞ|ごめん|え|えっ|"
    r"なに|なんで|ほんと|そうです|おいで|ラスト|それ|これ|あの|おはよう|こんばんは|"
    r"みんな|みなさん|せーの|いくぞ|オッケー|ok|yes|no"
)


def n(s):
    t = V.kana(V.norm(s))
    return t.replace("皆さん", "みなさん").replace("有難う", "ありがとう")


def ratio(a, b):
    a, b = n(a), n(b)
    if not a or not b:
        return float(a == b)
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def ov(a, b, c, d):
    if b <= a:
        return 0.01 if c <= a < d else 0.0
    if d <= c:
        return 0.01 if a <= c < b else 0.0
    return max(0.0, min(b, d) - max(a, c))


def window(k):
    try:
        a, b = str(k).split("-")
        return float(a), float(b)
    except (ValueError, TypeError):
        return None


def load_crops(root):
    """Read crop caches and their journals without changing either."""
    result = {}
    d = Path(root) / "crops"
    names = {p.name[:-6] for p in d.glob("*.jsonl")} if d.exists() else set()
    names |= {p.stem for p in d.glob("*.json")} if d.exists() else set()
    for name in sorted(names):
        p = d / (name + ".json")
        try:
            data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        except json.JSONDecodeError as e:
            raise SystemExit(f"invalid crop file {p}: {e}")
        if not isinstance(data, dict):
            continue
        data = dict(data)
        j = d / (name + ".jsonl")
        if j.exists():
            lines = j.read_text(encoding="utf-8").splitlines(keepends=True)
            for i, line in enumerate(lines):
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    if i == len(lines)-1 and not line.endswith("\n"):
                        break
                    raise SystemExit(f"invalid crop journal {j}:{i+1}")
                if isinstance(rec, dict) and "window" in rec and "result" in rec:
                    data[rec["window"]] = rec["result"]
        result[name] = {k: v for k, v in data.items() if window(k) and isinstance(v, dict)}
    return result


def tsv(path):
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def write_tsv(path, fields, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        w.writerow(fields)
        for r in rows:
            w.writerow([' '.join(str(r.get(k, '') if r.get(k) is not None else '').splitlines()).replace(chr(9), ' ') for k in fields])
    tmp.replace(path)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def current_cues(sh, ver, path=None):
    from .recover import collect_cues
    if path:
        cs = V.load(V.resolve(sh, path))
    elif sh.ver_in(ver, "_cues.json").exists():
        cs = V.load(sh.ver_in(ver, "_cues.json"))
    else:
        cs = collect_cues(sh, ver)
        # Preserve the segment indices used by later ja-cues/build edits.
        from .jacues import load_edits
        edits = load_edits(sh.w)
        used = set()
        for c in cs:
            seg = c.get("seg")
            if c.get("source") == "insert" or "src_idx" in c:
                continue
            p = sh.w / "segments" / str(seg) / "cues_ja.json"
            off = next((a for name, a, _ in sh.segments if name == seg), 0)
            if p.exists():
                for i, raw in enumerate(json.loads(p.read_text(encoding="utf-8"))["cues"]):
                    e = edits.get(f"{seg}:{i}", {})
                    key = (seg, i)
                    if key not in used and not e.get("drop") and abs(float(e.get("start", raw["start"]+off))-c["start"]) < .002 and abs(float(e.get("end", raw["end"]+off))-c["end"]) < .002 and e.get("ja", raw.get("text_ja") or "") == V.ja(c):
                        c["src_idx"] = i
                        c.setdefault("source", "edit" if e else "asr")
                        used.add(key)
                        break
    return sorted(cs, key=lambda c: (float(c["start"]), float(c["end"])))


def location(sh, s, e):
    mid = (s + e) / 2
    return next((name for name, a, b in sh.segments if a <= mid < b), "")


def aligned(result, temp, s, e):
    """Return whole alternate-decode segments overlapping this candidate."""
    choices = []
    for seg in result.get(temp, []) or []:
        a, b = float(seg["s"]), float(seg["e"])
        x = ov(s, e, a, b)
        if x <= 0:
            continue
        da, ds = max(.01, b-a), max(.01, e-s)
        if x / da >= .5 or x / ds >= .5:
            choices.append((x / max(da, ds), seg))
    if not choices:
        return ""
    # A long alternate segment may span several shorter candidates; retain its full text.
    if len(choices) > 1:
        contained = [(score, seg) for score, seg in choices
                     if s-.15 <= (float(seg["s"])+float(seg["e"]))/2 <= e+.15]
        if contained:
            choices = contained
        else:
            choices = [max(choices, key=lambda z: z[0])]
    return " / ".join(str(seg["t"]).strip() for _, seg in choices if str(seg["t"]).strip())


def collect(sh, ver, crops):
    L = sh.w / "logs"
    combined = L / f"recover_{ver}_candidates.tsv"
    rows = tsv(combined)
    extra = []
    for r in tsv(L / f"rescan_{ver}_candidates.tsv"):
        extra.append(dict(r, source="rescan"))
    ep = L / "endscan_candidates.json"
    endscan = json.loads(ep.read_text(encoding="utf-8")) if ep.exists() else []
    extra += [dict(r, source="endscan") for r in endscan]

    files = {
        "dropout": [f"recover_{ver}_dropouts"],
        "dropout_vad": [f"recover_{ver}_dropouts_vad"],
        "rescan": [f"rescan_{ver}_confirm", f"rescan_{ver}"],
        "endscan": ["endscan"],
    }
    if not combined.exists():
        for source in ("dropout", "dropout_vad"):
            for name in files[source]:
                for k, res in crops.get(name, {}).items():
                    for T in TEMPS:
                        for seg in res.get(T, []) or []:
                            extra.append(dict(source=source, start=seg["s"], end=seg["e"],
                                              **{"T0.0": seg["t"] if T == "T0.0" else aligned(res, "T0.0", seg["s"], seg["e"]),
                                                 "T0.4_confirm": seg["t"] if T == "T0.4" else aligned(res, "T0.4", seg["s"], seg["e"]),
                                                 "window_why": k}))
    seen = set()
    out = []
    for r in rows + extra:
        s = float(r.get("start_sec", V.seconds(r["start"])))
        e = float(r.get("end_sec", V.seconds(r["end"])))
        a, b = str(r.get("T0.0") or "").strip(), str(r.get("T0.4_confirm") or "").strip()
        key = (round(s, 2), round(e, 2), a, b)
        if key in seen:
            continue
        seen.add(key)
        source = r.get("source", "rescan")
        item = dict(source=source, start=s, end=e, texts=[a, b], original=[a, b],
                    primary=a or b, nsp=None, why=str(r.get("window_why") or ""),
                    greeting_only=bool(r.get("greeting_only")), kind="candidate")
        matches = []
        for name in files.get(source, []):
            for k, res in crops.get(name, {}).items():
                wa, wb = window(k)
                if wb < s-.5 or wa > e+.5:
                    continue
                for ti, T in enumerate(TEMPS):
                    for seg in res.get(T, []) or []:
                        if abs(float(seg["s"])-s) <= .02 and abs(float(seg["e"])-e) <= .02 and n(seg["t"]) == n(item["texts"][ti]):
                            matches.append((0 if wa >= s-1 and wb <= e+1 else 1, name, res, ti, seg))
        if matches:
            _, name, res, ti, seg = min(matches, key=lambda m: m[0])
            other = 1-ti
            item["primary"] = str(seg["t"]).strip()
            item["nsp"] = seg.get("nsp")
            chosen = [a, b]
            chosen[ti] = item["primary"]
            if TEMPS[other] in res:
                narrowed = aligned(res, TEMPS[other], s, e)
                # Preserve the original alternate when word alignment yields nothing.
                if narrowed or not chosen[other]:
                    chosen[other] = narrowed
            item["texts"] = chosen
            if source == "rescan":
                screen = []
                for k, rr in crops.get(f"rescan_{ver}", {}).items():
                    wa, wb = window(k)
                    if wa <= s+.02 and wb >= e-.02:
                        screen += [x["t"] for x in rr.get("T0.0", []) if abs(x["s"]-s) <= .02 and abs(x["e"]-e) <= .02]
                if screen and not chosen[0]:
                    chosen[0] = screen[0]
        out.append(item)
    return sorted(out, key=lambda x: (x["start"], x["end"]))


def noise(text):
    t = n(text)
    if not t:
        return "EMPTY"
    parts = [n(p) for p in str(text).split(" / ") if n(p)]
    if len(parts) > 1:
        reasons = [noise(p) for p in parts]
        return next((r for r in reasons if r), None) if all(reasons) else None
    if STOCK.fullmatch(t):
        return "STOCK_HALLUCINATION"
    # Only repeated nonsense syllables; repeated real replies such as はいはい must survive.
    loop_units = {"あ", "え", "お", "う", "わ", "は", "ふ", "あは", "ふふ", "うれ", "いえ", "め", "me", "もらって"}
    m = re.fullmatch(r"(.{1,4}?)\1{3,}", t)
    if m and m.group(1) in loop_units:
        return "LOOPING_SYLLABLES"
    if len(t) >= 10:
        for unit in ("うれ", "あは", "ふふ", "もらって", "いえ"):
            if len(t) >= 4 * len(unit):
                body = unit * (len(t) // len(unit) + 1)
                if body.startswith(t):
                    return "LOOPING_SYLLABLES"
        m = re.search(r"(.{1,3}?)\1{4,}", t)
        if m and m.group(1) in {"あ", "わ", "は", "ふ", "うれ", "もらって"} and len(m.group(0)) >= .9*len(t):
            return "LOOPING_SYLLABLES"
    return None


def chant(text, seg):
    t = n(text)
    if not t:
        return False
    encore = "encore" in seg.lower() or seg.lower() in ("crowd", "chants")
    if not encore:
        return False
    parts = [p for p in str(text).split(" / ") if n(p)]
    if len(parts) > 1:
        return all(chant(p, seg) for p in parts)
    return bool(re.fullmatch(r"(?:あんこーる|あんこれ|アンコール|encore)+", t)
                or re.fullmatch(r"(?:go|ごー){2,}", t)
                or pure_cheer(text))


def duplicate_text(text, existing):
    a, b = n(text), n(existing)
    if not a or not b:
        return None
    if a == b:
        return "DUPLICATE_EXACT"
    if len(a) >= 3 and a in b:
        return "DUPLICATE_NEAR"
    if min(len(a), len(b)) >= 5 and abs(len(a)-len(b)) <= max(1, int(.15*max(len(a), len(b)))):
        if difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= .88:
            # Do not collapse a negation or a changed number into a near duplicate.
            if ("ない" in a) != ("ない" in b) or re.findall(r"\d+", a) != re.findall(r"\d+", b):
                return None
            return "DUPLICATE_NEAR"
    if len(a) >= 6:
        # Approximate substring match for ASR spelling differences within an existing utterance.
        blocks = [m for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if m.size]
        if blocks:
            matched = sum(m.size for m in blocks)
            span = b[blocks[0].b:blocks[-1].b + blocks[-1].size]
            if matched >= .85 * len(a) and len(span) <= len(a) + max(2, int(.2 * len(a))):
                if re.findall(r"[0-9]+", a) == re.findall(r"[0-9]+", span) and ("ない" in a) == ("ない" in span):
                    return "DUPLICATE_NEAR"
    # Long-vowel elongation is common in otherwise identical ASR text.
    if len(a) >= 4 and a.replace("ー", "") == b.replace("ー", ""):
        return "DUPLICATE_NEAR"
    return None


def existing_duplicate(text, s, e, cues):
    if not n(text):
        return None
    near = []
    parts = [p for p in str(text).split(" / ") if n(p)]
    if len(parts) > 1:
        ds = [existing_duplicate(p, s, e, cues) for p in parts if not noise(p)]
        if ds and all(ds):
            return "DUPLICATE_NEAR", ",".join(dict.fromkeys(d[1] for d in ds))
    for i, c in enumerate(cues):
        a, b = float(c["start"]), float(c["end"])
        overlap = ov(s, e, a, b)
        if overlap <= 0:
            continue
        # A short reply immediately before/after an existing line can be a real repetition.
        if overlap < .5 * max(.01, e-s) and not (a <= s and e <= b):
            continue
        near.append((i, c))
        reason = duplicate_text(text, V.ja(c))
        if reason:
            return reason, f"c{i+1:04d}"
    # Include adjacent pieces when a candidate spans several existing cues.
    spanning = [(i, c) for i, c in enumerate(cues) if ov(s, e, float(c["start"]), float(c["end"])) > 0]
    covered_time = sum(ov(s, e, float(c["start"]), float(c["end"])) for _, c in spanning)
    if 1 < len(spanning) <= 4 and covered_time >= .5 * max(.01, e-s):
        near = spanning
    if 1 < len(near) <= 4:
        reason = duplicate_text(text, "".join(V.ja(c) for _, c in near))
        if reason:
            return reason, ",".join(f"c{i+1:04d}" for i, _ in near)
    return None


def classify(item, sh, cues, songs):
    s, e = item["start"], item["end"]
    texts = [t for t in item["texts"] if n(t)]
    seg = item["seg"]
    if not texts:
        return "EMPTY", ""
    reasons = [noise(t) for t in texts]
    if all(reasons):
        return next((r for r in reasons if r != "EMPTY"), "EMPTY"), ""

    for song in songs:
        a, b = float(song["start"]), float(song["end"])
        inside = a <= s < b and e <= b + .001
        talk = any(ov(s, e, x, y) > 0 for _, x, y in sh.segments)
        if inside and not talk and item["source"] != "endscan":
            return "SONG_SEGMENT", str(song.get("slug") or song.get("name") or "song")

    dups = []
    chants = []
    for t in texts:
        d = existing_duplicate(t, s, e, cues)
        dups.append(d)
        chants.append(chant(t, seg))
    if all(d or z or noise(t) for t, d, z in zip(texts, dups, chants)):
        if any(dups):
            ds = [d for d in dups if d]
            return ("DUPLICATE_EXACT" if all(d[0] == "DUPLICATE_EXACT" for d in ds) else "DUPLICATE_NEAR",
                    ",".join(dict.fromkeys(d[1] for d in ds)))
        if any(chants):
            return "PURE_CHANT", ""

    a, b = [n(t) for t in item["texts"]]
    if a and b and len(a) <= 4 and len(b) <= 4 and e-s <= 1.5 \
            and not (set(a) & set(b)) and (item.get("nsp") or 0) >= .4:
        protected = any(REPLY.fullmatch(t) or "ありがとう" in t or t.endswith(("ちゃん", "さん", "くん"))
                        for t in (a, b))
        # Different scripts can represent the same spoken name or reply.
        protected = protected or any(re.search(r"[一-龯]", t) for t in (a, b))
        fragment = False
        for c in cues:
            if max(0, float(c["start"])-e, s-float(c["end"])) <= 1.0:
                ct = n(V.ja(c))
                if a in ct or b in ct:
                    fragment = True
        if not protected and not fragment:
            return "TINY_DISAGREEMENT", ""
    return None, ""


def same_candidate(a, b):
    """Merge only reciprocal/repeated decodes of the same utterance."""
    s, e = a["start"], a["end"]
    x, y = b["start"], b["end"]
    overlap = ov(s, e, x, y)
    if overlap <= 0 or overlap < .6 * max(e-s, y-x, .01):
        if not (abs(s-x) <= .1 and abs(e-y) <= .1 and n(a["primary"]) == n(b["primary"])):
            return False
    p, q = n(a["primary"]), n(b["primary"])
    if p == q:
        return True
    if min(len(p), len(q)) >= 4 and ratio(p, q) >= .65:
        return True
    # Reciprocal rows can have substantially different decodes but closely matching boundaries.
    if abs(s-x) <= .12 and abs(e-y) <= .12 and min(len(p), len(q)) > 3:
        if any(n(t) == q for t in a["texts"]) or any(n(t) == p for t in b["texts"]):
            return True
    return False


def covered_by_candidates(item, group, cues):
    """Whether all speech in item is represented by another unresolved candidate or existing cue."""
    for text in item["texts"]:
        for part in str(text).split(" / "):
            t = n(part)
            if not t or noise(part) or chant(part, item.get("seg", "")):
                continue
            if existing_duplicate(part, item["start"], item["end"], cues):
                continue
            found = False
            for g in group:
                for other in g["texts"]:
                    for q0 in str(other).split(" / "):
                        q = n(q0)
                        if t == q or (len(t) >= 2 and t in q) or (
                            min(len(t), len(q)) >= 4 and ratio(t, q) >= .8
                        ):
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if not found:
                return False
    return True


def suggested(item, cues):
    if item["kind"] == "thankyou":
        return "check-timing"
    if item["kind"] == "stretched":
        return "check-stretched"
    a, b = item["texts"]
    good = [t for t in (item["primary"], a, b) if n(t) and not noise(t)]
    item["text"] = good[0] if good else item["primary"]
    hits = [(i, c) for i, c in enumerate(cues) if ov(item["start"], item["end"], c["start"], c["end"]) > 0]
    if a and b and n(a) == n(b):
        action = "keep"
    elif a and b and ratio(a, b) >= .65:
        action = "keep"
    else:
        action = "check"
    if hits:
        i, c = max(hits, key=lambda z: ov(item["start"], item["end"], z[1]["start"], z[1]["end"]))
        return f"check c{i+1:04d}"
    return action


def find_cue(cues, s, e=None, text=None):
    best = None
    for i, c in enumerate(cues):
        a, b = float(c["start"]), float(c["end"])
        if text is not None:
            if abs(a-s) < .03:
                return f"c{i+1:04d}"
        elif abs(a-s) < .03 and (e is None or abs(b-e) < .03):
            return f"c{i+1:04d}"
        if e is not None and ov(s, e, a, b) > 0:
            score = ov(s, e, a, b)
            if best is None or score > best[0]:
                best = (score, f"c{i+1:04d}")
    return best[1] if best else ""


def auxiliaries(sh, ver, crops, cues, items):
    from . import stretched
    aux, resolved = [], []
    L = sh.w / "logs"
    tp = L / f"recover_{ver}_thankyou_audit.txt"
    if tp.exists():
        for line in tp.read_text(encoding="utf-8").splitlines():
            p = line.split("\t")
            if len(p) < 6 or not re.match(r"\d+:\d+:", p[0]):
                continue
            a, b = p[0].split("-", 1)
            s, e = V.seconds(a), V.seconds(b)
            flag, text = p[1], p[5]
            target = ""
            if flag != "MISSING_TY":
                exact = [i for i, c in enumerate(cues) if abs(c["start"]-s) <= .1]
                if exact:
                    target = f"c{exact[0]+1:04d}"
            evidence = [[], []]
            for name, data in crops.items():
                for k, res in data.items():
                    wa, wb = window(k)
                    if wb <= s or wa >= e:
                        continue
                    for ti, T in enumerate(TEMPS):
                        for seg in res.get(T, []) or []:
                            t = str(seg["t"]).strip()
                            mid = (float(seg["s"])+float(seg["e"]))/2
                            if s <= mid <= e and "ありがとう" in t and not noise(t) and t not in evidence[ti]:
                                evidence[ti].append(t)
            item = dict(source="thankyou", kind="thankyou", start=s, end=e,
                        texts=[" / ".join(evidence[0]) or text, " / ".join(evidence[1])],
                        primary=text, target=target, why=flag, nsp=None)
            if flag == "MISSING_TY" and any(
                ov(s, e, c["start"], c["end"]) > 0 and "ありがとう" in V.ja(c) for c in cues
            ):
                resolved.append((item, "THANKYOU_PRESENT", ""))
            else:
                aux.append(item)

    windows = stretched.read_log(L / "stretched_gaps.tsv")
    for r in windows:
        s, e = float(r["gap_start"]), float(r["gap_end"])
        left, right = r["left_text"], r["right_text"]
        item = dict(source="stretched", kind="stretched", start=s, end=e, texts=[left, right],
                    primary=left + right, target=find_cue(cues, float(r["orig_start"]), None, text=left),
                    why=r["action"], nsp=None)
        linked = [x for x in items if ov(s, e, x["start"], x["end"]) > 0]
        for x in linked:
            x["stretched"] = True
        if r["action"] != "split":
            resolved.append((item, "STRETCHED_ALREADY_REPAIRED", r["action"]))
        elif linked:
            resolved.append((item, "STRETCHED_IN_CANDIDATES", "see overlapping recovery candidates"))
        else:
            aux.append(item)
    return aux, resolved


def pack(argv=None):
    ap = argparse.ArgumentParser(prog="subs review-pack", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--ver", default="v01_raw")
    ap.add_argument("--batch", type=int, default=40, help="items per batch (default 40)")
    ap.add_argument("--cues", help="explicit current absolute-time cue JSON")
    ap.add_argument("--force", action="store_true", help="replace existing filled decision files")
    a = ap.parse_args(argv)
    if a.batch < 1:
        ap.error("--batch must be positive")
    sh = V.ReadShow(a.workdir)
    v, W = a.ver, sh.w
    R = W / "review"
    if not any((W / p).exists() for p in (
        f"logs/recover_{v}_candidates.tsv", f"logs/rescan_{v}_candidates.tsv",
        f"crops/recover_{v}_dropouts.json", "logs/endscan_candidates.json")):
        raise SystemExit(f"review-pack: no recovery outputs for {v}; run subs recover first")
    old = list(R.glob(f"decisions_{v}_*.tsv"))
    if not a.force and any(r.get("action", "").strip() for p in old for r in tsv(p)):
        raise SystemExit("review-pack: decisions already contain work; use --force only to replace them")

    cues = current_cues(sh, v, a.cues)
    allcrops = load_crops(W)
    names = {f"recover_{v}_dropouts", f"recover_{v}_dropouts_vad", f"rescan_{v}",
             f"rescan_{v}_confirm", "endscan"}
    crops = {k: d for k, d in allcrops.items() if k in names}
    items = collect(sh, v, crops)
    from .endscan import finder_segments
    songs = [s for s in finder_segments(W) if str(s.get("type", "")).lower() in ("song", "music")]
    logs, pending = [], []

    def log(item, reason, detail="", index=None):
        logs.append(dict(index=index if index is not None else "", time=f"{fmt(item['start'])}-{fmt(item['end'])}",
                         segment=item.get("seg") or location(sh, item["start"], item["end"]),
                         source=item["source"], reason=reason, detail=detail,
                         text0=V.clean(item["texts"][0], 160), text4=V.clean(item["texts"][1], 160)))

    # Combine reciprocal or repeated decodes of the same utterance.
    for index, item in enumerate(items, 1):
        item["index"] = index
        item["seg"] = location(sh, item["start"], item["end"])
        reason, detail = classify(item, sh, cues, songs)
        if reason:
            log(item, reason, detail, index)
            continue
        group = next((g for g in reversed(pending) if item["start"]-e_limit(g) <= 0 and same_candidate(g, item)), None)
        if group is None:
            item["members"] = [index]
            pending.append(item)
        else:
            group["members"].append(index)
            for ti in range(2):
                if not n(group["texts"][ti]) and n(item["texts"][ti]):
                    group["texts"][ti] = item["texts"][ti]
            log(item, "MERGED_CANDIDATE", "", index)
            logs[-1]["_group"] = group

    # Remove redundant broad or fragmentary candidates only when other review rows retain all their speech.
    for item in sorted(list(pending), key=lambda x: x["end"]-x["start"], reverse=True):
        if item not in pending:
            continue
        s, e = item["start"], item["end"]
        smaller = [g for g in pending if g is not item and g["start"] >= s-.2 and g["end"] <= e+.2
                   and (g["end"]-g["start"]) < (e-s)-.1]
        target = None
        if len(smaller) >= 2 and covered_by_candidates(item, smaller, cues):
            target = smaller[0]
        else:
            larger = [g for g in pending if g is not item
                      and ov(s, e, g["start"], g["end"]) >= .75*max(.01, e-s)
                      and ov(s, e, g["start"], g["end"]) > 0
                      and g["end"]-g["start"] <= max(3.0, 3*(e-s))]
            for g in larger:
                if covered_by_candidates(item, [g], cues):
                    target = g
                    break
        if target is not None:
            pending.remove(item)
            target["members"] += item["members"]
            log(item, "MERGED_CANDIDATE", "", item["index"])
            logs[-1]["_group"] = target
            for row in logs:
                if row.get("_group") is item:
                    row["_group"] = target

    for name, cache in crops.items():
        for k, result in cache.items():
            if any(result.get(T) for T in TEMPS):
                continue
            s0, e0 = window(k)
            empty = dict(start=s0, end=e0, source=name, texts=["", ""])
            log(empty, "EMPTY_CROP", "crop window returned no text")

    aux, resolved = auxiliaries(sh, v, crops, cues, items)
    for item, reason, detail in resolved:
        log(item, reason, detail)
    pending += aux
    pending.sort(key=lambda x: (x["start"], x["end"]))

    rows = []
    for i, item in enumerate(pending, 1):
        item["id"] = f"r{i:03d}"
        s, e = item["start"], item["end"]
        item["seg"] = item.get("seg") or location(sh, s, e)
        before_i = next((j for j in range(len(cues)-1, -1, -1) if cues[j]["start"] < s), None)
        after_i = next((j for j, c in enumerate(cues) if c["start"] >= s), None)
        def neighbor(j, previous=False):
            if j is None:
                return ""
            text = V.clean(V.ja(cues[j]), 1000)
            if len(text) > 12:
                text = "…" + text[-11:] if previous else text[:11] + "…"
            return f"c{j+1:04d}:{text}"
        action = suggested(item, cues)
        if item["kind"] != "candidate":
            action += (f" {item['target']}" if item.get("target") else "") + f" [{item['why']}]"
        elif item.get("stretched"):
            action += " [stretched]"
        item["suggestion"] = action
        t0, t4 = item["texts"]
        rows.append(dict(id=item["id"], time=f"{fmt(s)}-{short_end(s, e)}", segment=item["seg"] or "-",
                         **{"T0.0": V.clean(t0, 80), "T0.4": "=" if n(t4) and n(t4) == n(t0) else V.clean(t4, 80)},
                         before=neighbor(before_i, True), after=neighbor(after_i), suggest=action))
    for row in logs:
        if "_group" in row:
            row["detail"] = row.pop("_group")["id"]

    fields = ["id", "time", "segment", "T0.0", "T0.4", "before", "after", "suggest"]
    dfields = ["id", "action", "text", "start", "end", "target"]
    R.mkdir(parents=True, exist_ok=True)
    for p in list(R.glob(f"pack_{v}_*.tsv")) + old:
        if re.fullmatch(rf"(?:pack|decisions)_{re.escape(v)}_\d+\.tsv", p.name):
            p.unlink()
    write_tsv(R / f"pack_{v}.tsv", fields, rows)
    write_tsv(R / f"auto_{v}.tsv", ["index", "time", "segment", "source", "reason", "detail", "text0", "text4"], logs)
    batches = [rows[i:i+a.batch] for i in range(0, len(rows), a.batch)] or [[]]
    for i, batch in enumerate(batches, 1):
        write_tsv(R / f"pack_{v}_{i:02d}.tsv", fields, batch)
        write_tsv(R / f"decisions_{v}_{i:02d}.tsv", dfields, [{"id": r["id"]} for r in batch])
    state = dict(version=v, cues=cues, cues_path=a.cues, cue_digest=digest(cues), items=pending, batches=len(batches))
    atomic_json(R / f"state_{v}.json", state)
    counts = Counter(r["reason"] for r in logs)
    print(f"review-pack {v}: {len(items)} candidates; "
          f"{sum(counts[k] for k in counts if k in DROP_REASONS)} auto-dropped, "
          f"{counts['MERGED_CANDIDATE']} merged; {len(pending)} review items "
          f"({sum(x['kind'] != 'candidate' for x in pending)} audit/stretched)")
    print("reasons: " + ", ".join(f"{k}={val}" for k, val in sorted(counts.items())))
    print(f"{R / f'pack_{v}.tsv'} ({(R / f'pack_{v}.tsv').stat().st_size/1000:.1f} KB); "
          f"{len(batches)} batch(es); fill review/decisions_{v}_NN.tsv "
          "(keep / drop / replace-text / retime); '=' means same as T0.0")


DROP_REASONS = {"EMPTY", "STOCK_HALLUCINATION", "LOOPING_SYLLABLES", "SONG_SEGMENT",
                "DUPLICATE_EXACT", "DUPLICATE_NEAR", "PURE_CHANT", "TINY_DISAGREEMENT"}


def short_end(s, e):
    a, b = fmt(s), fmt(e)
    ap, bp = a.split(":"), b.split(":")
    if ap[:2] == bp[:2]:
        return bp[2]
    return b


def e_limit(g):
    return g["end"] + .12


main = pack
