"""Transcript-cue refinement for subs find-segments.

Reads transcript text the finder already produced (whole-show base scan on the quiet fallback,
sparse base probes otherwise) and uses a generic JA idol-MC cue lexicon (templates/finder_cues.json):
  - song lead-in cues (e.g. 聞いてください, 続いては..., a following どうぞ) close a talk segment;
  - song spans (long scan segments, or segments starting right after a lead-in) split over-wide talk blocks;
  - setlist order: titles/lyric fingerprints matched in order label which song follows a talk block.
No extra ASR is run.
"""
from __future__ import annotations
import json, re
from pathlib import Path

def hms(t):
    t = int(round(t))
    return f"{t//3600}:{t%3600//60:02d}:{t%60:02d}"


CUES_PATH = Path(__file__).resolve().parent.parent / "templates" / "finder_cues.json"


def load_cues(path=None):
    return json.loads(Path(path or CUES_PATH).read_text(encoding="utf-8"))


def norm(s):
    return re.sub(r"[\s\u3000、。，．,.!！?？…・~〜\-]", "", s or "")


def transcript_items(scan, probes):
    """Uniform [{s,e,t,src}] from a base scan and/or the probe cache."""
    out = []
    for x in scan or []:
        s = x.get("s", x.get("start"))
        e = x.get("e", x.get("end"))
        t = x.get("t", x.get("text", ""))
        if s is None or e is None:
            continue
        out.append(dict(s=float(s), e=float(e), t=t or "", src="scan"))
    for v in (probes or {}).values():
        for x in v or []:
            out.append(dict(s=float(x["s"]), e=float(x["e"]), t=x.get("t", ""), src="probe"))
    out.sort(key=lambda x: (x["s"], x["e"]))
    return out


def lead_in_cues(items, cues):
    lead = [re.compile(p) for p in cues["lead_in"]]
    excl = [re.compile(p) for p in cues.get("lead_in_exclude", [])]
    out = []
    for i, it in enumerate(items):
        t = norm(it["t"])
        if not t or any(p.search(t) for p in excl):
            continue
        if any(p.search(t) for p in lead):
            end = it["e"]
            for nx in items[i + 1:i + 3]:
                if nx["s"] - end <= 3 and norm(nx["t"]).startswith("どうぞ") and nx["e"] - nx["s"] <= 4:
                    end = nx["e"]
                    break
            out.append(dict(s=it["s"], e=end, t=it["t"], src=it["src"]))
    ded = []
    for c in out:
        if ded and c["s"] - ded[-1]["e"] < 2:
            ded[-1]["e"] = max(ded[-1]["e"], c["e"])
            continue
        ded.append(c)
    return ded


def song_spans(items, cues, leads):
    """Song spans from a whole-show scan: long segments, or segments starting right after a lead-in cue."""
    spans = []
    for it in items:
        if it["src"] != "scan":
            continue
        L = it["e"] - it["s"]
        after_lead = any(-1 <= it["s"] - c["e"] <= 8 or c["s"] <= it["s"] <= c["e"] for c in leads)
        if L >= cues.get("song_min_s", 60) or (after_lead and L >= 20):
            spans.append([it["s"], it["e"]])
    # whole-show scans also leave long stretches with no transcribed segment at all (sung passages
    # the VAD dropped); a gap >= gap_song_s between scan segments counts as a song span
    sc = sorted((it for it in items if it["src"] == "scan"), key=lambda x: x["s"])
    reach = None
    for it in sc:
        if reach is not None and it["s"] - reach >= cues.get("gap_song_s", 60):
            spans.append([reach, it["s"]])
        reach = it["e"] if reach is None else max(reach, it["e"])
    spans.sort()
    merged = []
    for a, b in spans:
        if merged and a - merged[-1][1] <= 15:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def setlist_anchors(items, tpl, match_song):
    """Ordered title/fingerprint matches [(time, song_index, label)], kept in setlist order."""
    songs = (tpl or {}).get("songs") or []
    hits = []
    for it in items:
        res = match_song(it["t"], songs)
        ratio, s = res[0], res[1]
        if s is not None and ratio >= 0.75:
            hits.append((it["s"], songs.index(s), s.get("romaji") or s.get("ja")))
    ordered, last = [], -1
    for t, idx, lab in sorted(hits):
        if idx >= last:
            ordered.append((t, idx, lab))
            last = idx
    return ordered

def refine(segs, items, tpl, cues=None, match_song=None, log=print):
    """Apply transcript-cue refinement in place-safe way; returns (new_segs, changes)."""
    cues = cues or load_cues()
    changes = []
    if not items:
        return segs, changes
    leads = lead_in_cues(items, cues)
    spans = song_spans(items, cues, leads)
    has_scan = any(it["src"] == "scan" for it in items)
    win = cues.get("snap_window_s", 25)
    mx = cues.get("max_snap_s", 20)
    anchors = setlist_anchors(items, tpl, match_song) if (tpl and match_song) else []

    def song_label(t):
        prev = [a for a in anchors if a[0] <= t + 5]
        return prev[-1][2] if prev else None

    out = []
    for s in segs:
        s = dict(s)
        if not s.get("translate") or s["type"] in ("end_greetings", "encore_call", "kage_ana"):
            out.append(s)
            continue
        a, b = s["start"], s["end"]
        # 1) split over-wide talk blocks around an interior song span (whole-show scan only)
        pieces = [(a, b)]
        if has_scan:
            for sa, sb in spans:
                new = []
                for pa, pb in pieces:
                    if sa > pa + 20 and sb < pb - 15 and sb - sa >= 20:
                        # lead-in just before the song closes the left talk
                        left_end = sa
                        for c in leads:
                            if sa - 15 <= c["s"] <= sa + 2:
                                left_end = min(left_end, c["e"]) if c["e"] <= sa + 3 else left_end
                        new.append((pa, left_end))
                        new.append((sb, pb))
                        changes.append(f"split {s['name']} {hms(pa)}-{hms(pb)} around song {hms(sa)}-{hms(sb)}")
                    else:
                        new.append((pa, pb))
                pieces = new
        # 1b) a song span that starts at/before the talk start and ends inside it: the head is song, trim start
        if has_scan and len(pieces) == 1:
            pa, pb = pieces[0]
            for sa, sb in spans:
                if sa <= pa + 20 and pa + 20 < sb < pb - 15:
                    nxt = [it for it in items if sb - 1 <= it["s"] <= sb + 8 and it["e"] - it["s"] < 20]
                    if nxt:
                        changes.append(f"trim start {s['name']} {hms(pa)} -> {hms(sb)} (song span {hms(sa)}-{hms(sb)} covers the head)")
                        pieces = [(sb, pb)]
                    break
        for k, (pa, pb) in enumerate(pieces):
            q = dict(s)
            if len(pieces) > 1:
                q["name"] = s["name"] if k == 0 else f"{s['name']}_b{k}"
                q["note"] = (s.get("note") or "") + "; split by transcript song span"
            # 2) pull a talk end back only when it clearly runs past a lead-in cue into the song
            #    (never extend an end, never move it by a few seconds: grade ends include the title call)
            best = None
            for c in leads:
                if c["s"] > pa + 5 and pb - c["e"] >= cues.get("overrun_min_s", 20) and pb - c["e"] <= cues.get("overrun_max_s", 90):
                    if best is None or c["e"] > best["e"]:
                        best = c
            if best is not None:
                changes.append(f"pull end {q['name']} {hms(pb)} -> {hms(best['e'])} (lead-in '{best['t'][:20]}')")
                pb = best["e"]
                q["note"] = (q.get("note") or "") + f"; end pulled back to lead-in cue '{best['t'][:20]}'"
            # 3) snap start: talk resumes right after a song span (scan) if start is inside/near it
            if has_scan:
                for sa, sb in spans:
                    if sb <= pa + win and sb >= pa - win and abs(sb - pa) <= mx and sb < pb - 10 and pa - sb >= 1.0:
                        # only if talk text follows the song end
                        nxt = [it for it in items if sb - 1 <= it["s"] <= sb + 8 and it["e"] - it["s"] < 20]
                        if nxt:
                            changes.append(f"snap start {q['name']} {hms(pa)} -> {hms(sb)} (after song span)")
                            q["note"] = (q.get("note") or "") + "; start snapped to end of transcript song span"
                            pa = sb
                        break
            lab = song_label(pb)
            if lab and any(abs(c["e"] - pb) < 3 for c in leads):
                q["note"] = (q.get("note") or "") + f"; next song by setlist order: {lab}"
            q["start"], q["end"] = round(pa, 1), round(pb, 1)
            if q["end"] - q["start"] >= 5:
                out.append(q)
    out.sort(key=lambda s: (s["start"], s["end"]))
    return out, changes
