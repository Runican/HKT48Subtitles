"""init-allow-gaps: document non-talk gaps between talk segments before the first gate.

Generates the complement of the talk map, including the opening and the tail.
Existing manual entries are preserved. Generated entries are refreshed when the talk map changes.
No gap inside a talk segment is automatically allowed.

  subs init-allow-gaps --workdir DIR
  subs init-allow-gaps --workdir DIR --check --ver v01
  subs init-allow-gaps --workdir DIR --approve verified_gaps.tsv

--check lists the speech holes that check_cues would reject, before running the gate.
--approve adds a batch of explicitly verified non-speech gaps (TSV: start, end, reason; or JSON list).
"""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path
from .common import fmt, script
from .checkpoint import atomic_json
from .viewdata import ReadShow, resolve, seconds

AUTO = "inter-segment"


def talk_segments(sh, segments=None):
    s = segments if segments is not None else sh.cfg.get("segments")
    if s is None:
        for name in ("segments_def.json", "segments.json"):
            if (sh.w / name).exists():
                s = name
                break
    if s is None:
        raise SystemExit("init-allow-gaps: no talk segments found")
    if isinstance(s, str):
        p = Path(s)
        if not p.is_absolute():
            p = sh.w / p
        if segments is not None and not p.exists():
            p = Path(s)
        s = json.loads(p.read_text(encoding="utf-8-sig"))
    if isinstance(s, dict):
        s = s.get("segments")
    if not isinstance(s, list) or not s:
        raise SystemExit("init-allow-gaps: talk segment list is empty or invalid; refusing to allow the whole show")
    out = []
    for x in s:
        if isinstance(x, dict):
            n, a, b = x.get("name", x.get("slug", "talk")), x["start"], x["end"]
        else:
            n, a, b = x
        a, b = seconds(a), seconds(b)
        if not (math.isfinite(a) and math.isfinite(b)) or a < 0 or b <= a:
            raise SystemExit(f"init-allow-gaps: invalid talk segment {x!r}")
        out.append((str(n), a, b))
    return sorted(out, key=lambda x: (x[1], x[2]))


def generate(sh, segments=None):
    talk = talk_segments(sh, segments)
    dur = float(sh.cfg.get("dur") or 0)
    if not math.isfinite(dur) or dur <= 0:
        raise SystemExit("init-allow-gaps: subs.json dur must be positive")
    from .endscan import finder_segments
    finder = finder_segments(sh.w)
    gaps = []

    def add(a, b, left, right):
        if b <= a:
            return
        labels = []
        for f in finder:
            if f.get("translate") is False and f["start"] < b and f["end"] > a:
                label = str(f.get("type") or f.get("slug") or f.get("name") or "")
                if label and label not in labels:
                    labels.append(label)
        reason = f"Non-talk interval between {left} and {right} (songs, overture, encore chants or end greetings)"
        if labels:
            reason += "; finder: " + ", ".join(labels)
        gaps.append({"start": a, "end": b, "reason": reason, "auto": AUTO})

    cursor, left = 0.0, "show start"
    for n, a, b in talk:
        if a >= dur:
            break
        if a > cursor:
            add(cursor, a, left, n)
        if b > cursor:
            cursor, left = min(b, dur), n
    if cursor < dur:
        add(cursor, dur, left, "show end")
    return gaps


def read_list(p):
    d = json.loads(Path(p).read_text(encoding="utf-8-sig"))
    if not isinstance(d, list) or any(not isinstance(g, dict) or "start" not in g or "end" not in g for g in d):
        raise SystemExit(f"{p}: expected a JSON list of {{start,end,reason}}")
    return d


def default_path(sh, ver=None):
    if ver and (sh.w / f"allow_gaps_{ver}.json").exists():
        return sh.w / f"allow_gaps_{ver}.json"
    return sh.w / sh.cfg.get("allow_gaps", "allow_gaps.json")


def subtract(a, b, intervals):
    parts = [(a, b)]
    for x, y in intervals:
        nxt = []
        for s, e in parts:
            if y <= s or x >= e:
                nxt.append((s, e))
            else:
                if s < x:
                    nxt.append((s, x))
                if y < e:
                    nxt.append((y, e))
        parts = nxt
    return parts


def merged(sh, existing, segments=None):
    gen = generate(sh, segments)
    talk = [(a, b) for _, a, b in talk_segments(sh, segments)]
    manual = [g for g in existing if g.get("auto") != AUTO]
    # Do not duplicate a generated interval already fully covered by a manual entry.
    extra = [g for g in gen if not any(float(m["start"]) <= g["start"] and g["end"] <= float(m["end"]) for m in manual)]
    result = manual + extra
    # Preserve existing order when nothing changed.
    if len(result) == len(existing) and all(x in existing for x in result):
        return existing
    result = sorted(result, key=lambda g: (float(g["start"]), float(g["end"])))
    for g in extra:
        assert not any(max(g["start"], a) < min(g["end"], b) for a, b in talk)
    return result


def approvals(path):
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    if text.lstrip().startswith("["):
        rows = read_list(p)
    else:
        rows = []
        for i, line in enumerate(text.splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t", 2)
            if parts[0].strip() == "start":
                continue
            if len(parts) != 3:
                raise SystemExit(f"{p}:{i}: expected start<TAB>end<TAB>reason")
            rows.append({"start": parts[0], "end": parts[1], "reason": parts[2]})
    out = []
    for g in rows:
        a, b = seconds(g["start"]), seconds(g["end"])
        reason = str(g.get("reason") or "").strip()
        if not (math.isfinite(a) and math.isfinite(b)) or a < 0 or b <= a or not reason:
            raise SystemExit(f"{p}: invalid approval {g!r}; a positive interval and verification reason are required")
        out.append({"start": a, "end": b, "reason": reason})
    return out


def initialize(sh, dest=None, ver=None, segments=None, approve=None, dry_run=False):
    source = default_path(sh, ver)
    dest = Path(dest) if dest else source
    if dest.exists():
        existing = read_list(dest)
    elif source.exists():
        existing = read_list(source)
    else:
        existing = []
    result = merged(sh, existing, segments)
    if approve:
        result = list(result)
        for g in approvals(approve):
            if g["end"] > sh.dur + 0.5:
                raise SystemExit(f"approval extends beyond show duration: {g}")
            if g not in result:
                result.append(g)
        result.sort(key=lambda g: (float(g["start"]), float(g["end"])))
    changed = not dest.exists() or result != existing
    if dry_run:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    elif changed:
        atomic_json(dest, result, indent=1)
    if not dry_run:
        n = sum(g.get("auto") == AUTO for g in result)
        print(f"init-allow-gaps: {len(result)} entries ({n} generated inter-segment, {len(result)-n} manual) -> {dest}"
              + ("" if changed else " (unchanged)"))
    return result


def check(sh, cues_path, gaps, segments=None, limit=30):
    sys.path.insert(0, str(script("check_cues.py").parent))
    from check_cues import load_silence_intervals, silence_coverage
    data = json.loads(Path(cues_path).read_text(encoding="utf-8-sig"))
    cues = data if isinstance(data, list) else data.get("cues", [])
    off = float(data.get("offset_sec", 0) or 0) if isinstance(data, dict) else 0.0
    if not sh.silence.exists():
        raise SystemExit(f"init-allow-gaps --check: silence map missing: {sh.silence}")
    bands = load_silence_intervals(sh.silence)
    edges = []
    if cues:
        edges.append((0.0, float(cues[0]["start"])))
        edges += [(float(p["end"]), float(q["start"])) for p, q in zip(cues, cues[1:])]
        edges.append((float(cues[-1]["end"]), sh.dur))
    talk = talk_segments(sh, segments)
    holes = []
    for a, b in edges:
        if b - a < 8.0 or silence_coverage(a, b, bands) >= 0.55:
            continue
        a, b = a + off, b + off
        if any(float(g["start"]) - 0.5 <= a and b <= float(g["end"]) + 0.5 for g in gaps):
            continue
        inside = [(n, max(a, s), min(b, e)) for n, s, e in talk if max(a, s) < min(b, e)]
        outside = subtract(a, b, [(s, e) for _, s, e in talk])
        kind = "BOUNDARY" if outside else "INTRA-TALK"
        holes.append((a, b, kind, inside))
    print(f"init-allow-gaps check: {len(holes)} unresolved speech holes in {cues_path}")
    shown = holes if limit == 0 else holes[:limit]
    evidence = []
    if shown:
        from .crops import load_cache
        paths = set((sh.w / "crops").glob("*.json"))
        for cp in sorted(paths):
            try:
                data = load_cache(cp)
            except (ValueError, OSError):
                continue
            if not isinstance(data, dict):
                continue
            for k, result in data.items():
                if isinstance(result, dict):
                    for T in ("T0.0", "T0.4"):
                        for seg in result.get(T, []) or []:
                            if isinstance(seg, dict) and "s" in seg and "e" in seg:
                                evidence.append((float(seg["s"]), float(seg["e"]), str(seg.get("t", ""))))
        print("start\tend\ttime\tkind\ttalk_portions\tcrop_evidence")
    for a, b, kind, inside in shown:
        parts = ", ".join(f"{n} {s:.2f}-{e:.2f}" for n, s, e in inside)
        texts = []
        for s, e, t in evidence:
            mid = (s + e) / 2
            if a <= mid <= b and t and t not in texts:
                texts.append(t)
        ev = " / ".join(texts).replace("\t", " ").replace("\n", " ")
        if len(ev) > 180:
            ev = ev[:177] + "..."
        print(f"{a:.2f}\t{b:.2f}\t{fmt(a)}-{fmt(b)}\t{kind}\t{parts}\t{ev}")
    if len(shown) < len(holes):
        print(f"... {len(holes)-len(shown)} more; use --limit 0")
    return holes


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs init-allow-gaps", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--ver", help="use allow_gaps_<ver>.json if present; also selects cues for --check")
    ap.add_argument("-o", "--output", help="write this JSON file instead (for tests or a separate copy)")
    ap.add_argument("--segments", help="override the talk map (default: subs.json segments)")
    ap.add_argument("--dry-run", action="store_true", help="print the resulting JSON; write nothing")
    ap.add_argument("--approve", help="TSV (start, end, reason) or JSON list of verified non-speech gaps to add")
    ap.add_argument("--check", action="store_true", help="also report unresolved speech holes before gating")
    ap.add_argument("--cues", help="cue JSON for --check (default versions/<ver>_cues.json or stitched_<ver>.json)")
    ap.add_argument("--limit", type=int, default=30, help="maximum holes printed by --check; 0 = all")
    a = ap.parse_args(argv)
    sh = ReadShow(a.workdir)
    dest = Path(a.output).resolve() if a.output else default_path(sh, a.ver)
    cue = None
    if a.check:
        if a.cues:
            cue = resolve(sh, a.cues)
        elif a.ver:
            for p in (sh.w / f"stitched_{a.ver}.json", sh.w / "versions" / f"{a.ver}_cues.json"):
                if p.exists():
                    cue = p
                    break
        if cue is None or not cue.exists():
            ap.error("--check needs --cues FILE or --ver V with an existing cue file")
    approve = resolve(sh, a.approve) if a.approve else None
    result = initialize(sh, dest, a.ver, a.segments, approve, a.dry_run)
    if a.check:
        check(sh, cue, result, a.segments, a.limit)
