"""Split ASR segments at long internal word-timestamp gaps before building JA cues."""
from __future__ import annotations
import csv, difflib, json, re, shutil, sys, tempfile
from pathlib import Path
from .common import run, script

STRETCHED_GAP = 2.5
FIELDS = ["seg", "orig_start", "orig_end", "gap_start", "gap_end", "gap_s", "left_text", "right_text", "action"]


def word_text(words):
    return "".join(w.get("word", "") for w in words)


def split_text(text, clusters):
    """Split cleaned text at word-cluster boundaries, preserving glossary replacements."""
    raw = word_text([w for c in clusters for w in c])
    cuts, n = [], 0
    for c in clusters[:-1]:
        n += len(word_text(c))
        cuts.append(n)
    if raw != text:
        ops = difflib.SequenceMatcher(None, raw, text, autojunk=False).get_opcodes()

        def mapped(p):
            for tag, a, b, c, d in ops:
                if a <= p <= b:
                    if tag == "equal":
                        return c + p - a
                    if p == a:
                        return c
                    if p == b:
                        return d
                    return c + round((d - c) * (p - a) / (b - a))
            return len(text)

        cuts = [mapped(p) for p in cuts]
    bounds = [0]
    for p in cuts:
        bounds.append(max(bounds[-1], p))
    bounds.append(len(text))
    return [text[a:b] for a, b in zip(bounds, bounds[1:])]


def split_segment(seg, name, off, threshold=STRETCHED_GAP):
    words = seg.get("words") or []
    text = seg.get("text_ja") or ""
    if len(words) < 2 or not text.strip():
        return [seg], []
    clusters = [[words[0]]]
    for prev, cur in zip(words, words[1:]):
        if round(float(cur["start"]) - float(prev["end"]), 3) >= threshold:
            clusters.append([cur])
        else:
            clusters[-1].append(cur)
    if len(clusters) == 1:
        return [seg], []

    parts = split_text(text, clusters)
    rows, out = [], []
    carry_words, carry_text = [], ""
    for i, (cluster, part) in enumerate(zip(clusters, parts)):
        if carry_words:
            anchor = float(cluster[0]["start"])
            cluster = [dict(w, start=anchor, end=anchor) for w in carry_words] + list(cluster)
            part = carry_text + part
            carry_words, carry_text = [], ""
        if i + 1 < len(clusters):
            left, right = clusters[i], clusters[i + 1]
            gs, ge = float(left[-1]["end"]), float(right[0]["start"])
            # Most short prefixes are the beginning of the following word. Preserve
            # their text at the later timestamp and rescan the vacated early window.
            move = sum(ch.isalnum() for ch in part) <= 2
            rows.append(dict(zip(FIELDS, [
                name, f"{float(seg['start']) + off:.3f}", f"{float(seg['end']) + off:.3f}",
                f"{gs + off:.3f}", f"{ge + off:.3f}", f"{ge - gs:.3f}",
                re.sub(r"[\t\r\n]+", " ", word_text(left).strip()),
                re.sub(r"[\t\r\n]+", " ", word_text(right).strip()),
                "reattach_prefix" if move else "split",
            ])))
            if move:
                carry_words, carry_text = list(cluster), part
                continue
        if part.strip():
            out.append(dict(seg, start=float(cluster[0]["start"]), end=float(cluster[-1]["end"]),
                            text_ja=part.strip(), text_ja_raw=word_text(cluster).strip(), words=cluster))
    # Keep a short fragment that follows punctuation with the next phrase:
    # なっち、か | わいいポーズで -> なっち、 | かわいいポーズで.
    for left, right in zip(out, out[1:]):
        m = re.search(r"[、。！？!?,]\s*([^、。！？!?,]{1,2})$", left["text_ja"])
        if not m:
            continue
        frag = m.group(1)
        lw = left["words"]
        k, acc = len(lw), ""
        while k > 1 and len(acc.strip()) < len(frag):
            k -= 1
            acc = lw[k].get("word", "") + acc
        if k > 0 and acc.strip() == frag and any(c.isalnum() for c in frag):
            anchor = right["start"]
            right["words"] = [dict(w, start=anchor, end=anchor) for w in lw[k:]] + right["words"]
            left["words"] = lw[:k]
            left["end"] = float(left["words"][-1]["end"])
            left["text_ja"] = left["text_ja"][:m.start(1)].strip()
            right["text_ja"] = frag + right["text_ja"]
            for c in (left, right):
                c["text_ja_raw"] = word_text(c["words"]).strip()
    return out, rows


def read_log(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def write_log(path, name, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    kept = [r for r in read_log(path) if r["seg"] != name]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE)
        w.writeheader()
        w.writerows(sorted(kept + rows, key=lambda r: float(r["gap_start"])))


def build_cues(d, name, off, threshold=STRETCHED_GAP):
    data = json.loads((d / "asr.json").read_text(encoding="utf-8"))
    segments, rows = [], []
    for seg in data["segments"]:
        ss, rr = split_segment(seg, name, off, threshold)
        segments.extend(ss)
        rows.extend(rr)
    if not rows:
        run([sys.executable, script("build_cues_from_asr.py"), d])
        return rows
    with tempfile.TemporaryDirectory(prefix="subs-stretched-") as tmp:
        t = Path(tmp) / d.name
        t.mkdir()
        (t / "asr.json").write_text(json.dumps(dict(data, segments=segments), ensure_ascii=False), encoding="utf-8")
        shutil.copyfile(d / "meta.json", t / "meta.json")
        if (d / "original.wav").exists():
            (t / "original.wav").symlink_to((d / "original.wav").resolve())
        run([sys.executable, script("build_cues_from_asr.py"), t])
        shutil.copyfile(t / "cues_ja.json", d / "cues_ja.json")
    return rows


def recovery_windows(sh):
    out, prev = [], None
    for r in read_log(sh.w / "logs" / "stretched_gaps.tsv"):
        a, b = float(r["gap_start"]), float(r["gap_end"])
        if r["action"] in ("reattach_prefix", "drop_prefix"):
            if prev and (prev["seg"], prev["orig_start"], prev["orig_end"]) == (r["seg"], r["orig_start"], r["orig_end"]):
                a = float(prev["gap_end"])
            else:
                a = float(r["orig_start"])
        out.append((a, b))
        prev = r
    return out
