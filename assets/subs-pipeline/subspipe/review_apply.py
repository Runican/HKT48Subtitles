"""Apply review-pack decisions to a Japanese cue file for Diarizer."""
from __future__ import annotations
import argparse, copy, json, math, re
from pathlib import Path
from .common import fmt
from .checkpoint import atomic_json
from . import viewdata as V
from .review_pack import tsv, current_cues, digest, location

ACTIONS = {"keep", "drop", "replace-text", "retime"}


def time_value(value, label):
    try:
        t = V.seconds(str(value).strip())
    except (ValueError, TypeError):
        raise SystemExit(f"{label}: invalid time {value!r}")
    if not math.isfinite(t) or t < 0:
        raise SystemExit(f"{label}: invalid time {value!r}")
    return round(t, 3)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="subs review-apply",
        description="Apply review-pack decisions. Actions: keep, drop, replace-text, retime. "
                    "Set target to c0001 (shown beside neighbouring cues) to edit an existing cue.")
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--ver", default="v01_raw")
    ap.add_argument("--decisions", nargs="+", help="decision TSV(s); default: all review/decisions_<ver>_NN.tsv")
    ap.add_argument("--out-ver", help="output version (default: v01_raw -> v01_pre_diar)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing output version")
    a = ap.parse_args(argv)
    sh = V.ReadShow(a.workdir)
    W, v = sh.w, a.ver
    sp = W / "review" / f"state_{v}.json"
    if not sp.exists():
        raise SystemExit(f"review-apply: missing {sp}; run subs review-pack first")
    state = json.loads(sp.read_text(encoding="utf-8"))
    base = state["cues"]
    current = current_cues(sh, v, state.get("cues_path"))
    if digest(current) != state["cue_digest"]:
        raise SystemExit("review-apply: current cues changed since review-pack; regenerate the pack")
    outver = a.out_ver or ((v[:-4] if v.endswith("_raw") else v) + "_pre_diar")
    dest = W / "versions" / f"{outver}_cues.json"
    if outver == v or dest.resolve() in {
        Path(V.resolve(sh, state["cues_path"])).resolve() if state.get("cues_path") else W / "versions" / f"{v}_cues.json"
    }:
        raise SystemExit("review-apply: output must differ from the input cue version")
    if dest.exists() and not a.force:
        raise SystemExit(f"review-apply: {dest} already exists; use --force to overwrite")

    paths = [V.resolve(sh, p) for p in a.decisions] if a.decisions else [
        W / "review" / f"decisions_{v}_{i:02d}.tsv" for i in range(1, state["batches"]+1)]
    items = {x["id"]: x for x in state["items"]}
    existing = {f"c{i+1:04d}": dict(copy.deepcopy(c), _new=False, _order=i+1) for i, c in enumerate(base)}
    decisions = {}
    for p in paths:
        if not p.exists():
            raise SystemExit(f"review-apply: missing decisions file {p}")
        for r in tsv(p):
            ident = (r.get("id") or "").strip()
            if not ident:
                continue
            if ident not in items and ident not in existing:
                if re.fullmatch(r"new[0-9]+", ident):
                    if not all((r.get(k) or "").strip() for k in ("text", "start", "end")):
                        raise SystemExit(f"{p}: {ident}: new cue needs text, start and end")
                    items[ident] = dict(kind="candidate", start=time_value(r["start"], ident),
                                        end=time_value(r["end"], ident), primary=r["text"].strip(), seg="")
                else:
                    raise SystemExit(f"{p}: unknown id {ident}")
            if ident in decisions:
                raise SystemExit(f"{p}: duplicate decision for {ident}")
            action = (r.get("action") or "").strip().lower()
            if action not in ACTIONS:
                raise SystemExit(f"{p}: {ident}: action must be keep, drop, replace-text or retime (got {action!r})")
            decisions[ident] = {k: (r.get(k) or "").strip() for k in ("action", "text", "start", "end", "target")}
            decisions[ident]["action"] = action
    missing = [i for i in items if i not in decisions]
    if missing:
        raise SystemExit(f"review-apply: {len(missing)} missing decisions: {', '.join(missing[:15])}")

    edited = set()
    inserts = []
    for ident, d in decisions.items():
        action = d["action"]
        item = items.get(ident)
        target = d["target"] or (ident if ident in existing else "")
        if not target and item and item["kind"] != "candidate":
            if action == "keep":
                continue
            if action == "drop":
                continue  # dismiss an audit flag; deleting an existing cue requires an explicit target
            target = item.get("target") or ""
            if not target and action == "retime":
                raise SystemExit(f"{ident}: retime needs a target existing cue")
        if target and target not in existing:
            raise SystemExit(f"{ident}: unknown target {target}")
        if target:
            if target in edited:
                raise SystemExit(f"{ident}: {target} is edited more than once")
            edited.add(target)
            c = existing[target]
            if action == "drop":
                del existing[target]
                continue
            if action in ("replace-text", "retime"):
                c["source"] = "edit"
        else:
            if action == "drop":
                continue
            c = dict(start=float(item["start"]), end=float(item["end"]),
                     text_ja=item.get("text") or item["primary"], text="", en="", text_en="",
                     name="Member", speaker="Member", source="insert", seg=item.get("seg", ""),
                     _new=True, _order=len(base)+len(inserts)+1)
            inserts.append(c)

        if action == "replace-text":
            if not d["text"]:
                raise SystemExit(f"{ident}: replace-text needs text")
            c["text_ja"] = d["text"]
        elif d["text"] and action not in ("keep", "retime"):
            raise SystemExit(f"{ident}: unexpected text")
        elif d["text"]:
            c["text_ja"] = d["text"]
        if action == "retime" and not (d["start"] or d["end"]):
            raise SystemExit(f"{ident}: retime needs start and/or end")
        if d["start"]:
            c["start"] = time_value(d["start"], ident)
        if d["end"]:
            c["end"] = time_value(d["end"], ident)
        if d["start"] or d["end"]:
            if float(c["end"]) <= float(c["start"]):
                raise SystemExit(f"{ident}: end must be after start")
        c["review_id"] = ident
        if c.get("_new"):
            c["seg"] = location(sh, float(c["start"]), float(c["end"])) or c.get("seg") or "insert"

    cues = list(existing.values()) + inserts
    removed_empty = 0
    clean = []
    for c in cues:
        ja = V.ja(c).strip()
        if not ja:
            if c.get("_new") or c.get("review_id"):
                raise SystemExit(f"{c.get('review_id')}: empty Japanese text")
            removed_empty += 1
            continue
        c["text_ja"] = ja
        c["start"], c["end"] = round(float(c["start"]), 3), round(float(c["end"]), 3)
        if c["end"] <= c["start"] and not c.get("_new"):
            raise SystemExit(f"{c.get('review_id') or 'cue'}: invalid interval {fmt(c['start'])}-{fmt(c['end'])}; use retime")
        clean.append(c)

    # Fit new lines into gaps between existing cues. Refuse any collision that would erase a line.
    fixed = sorted([c for c in clean if not c["_new"]], key=lambda c: (c["start"], c["end"]))
    trimmed = 0
    for i in range(1, len(fixed)):
        p, c = fixed[i-1], fixed[i]
        if c["start"] < p["end"]:
            mid = round((c["start"] + min(p["end"], c["end"])) / 2, 3)
            if mid <= p["start"] or mid >= c["end"] or c["end"] <= p["end"]:
                raise SystemExit(f"overlapping existing cues at {fmt(p['start'])} and {fmt(c['start'])}; retime or drop one")
            p["end"] = c["start"] = mid
            trimmed += 1

    result = fixed
    new = sorted([c for c in clean if c["_new"]], key=lambda c: (c["start"], c["end"]))
    for c in new:
        ident = c["review_id"]
        s, e = c["start"], max(c["end"], c["start"] + .4)
        # Find the free gap containing the midpoint, or the free gap with the largest intersection.
        gaps = []
        cursor = 0.0
        for prev in result:
            if prev["start"] > cursor:
                gaps.append((cursor, prev["start"]))
            cursor = max(cursor, prev["end"])
        gaps.append((cursor, float("inf")))
        candidates = [(min(e, b)-max(s, a), a, b) for a, b in gaps if min(e, b) > max(s, a)]
        if not candidates:
            raise SystemExit(f"{ident}: overlaps existing speech at {fmt(s)}-{fmt(e)}; retime, replace-text with a target, or drop")
        _, a0, b0 = max(candidates)
        ns, ne = round(max(s, a0), 3), round(min(e, b0), 3)
        if ne-ns < min(.15, e-s):
            raise SystemExit(f"{ident}: too little free time at {fmt(s)}-{fmt(e)}; retime or drop")
        if (ns, ne) != (c["start"], c["end"]):
            trimmed += 1
        c["start"], c["end"] = ns, ne
        result.append(c)
        result.sort(key=lambda x: (x["start"], x["end"]))

    result.sort(key=lambda c: (c["start"], c["end"]))
    for i, c in enumerate(result):
        c.pop("_new", None)
        c.pop("_order", None)
        c.pop("review_id", None)
        c.pop("overlap_ok", None)
        name = (c.get("name") or c.get("speaker") or "").strip()
        name = "Member" if name in ("", "Generic") else name
        speaker = (c.get("speaker") or name).strip()
        speaker = "Member" if speaker in ("", "Generic") else speaker
        c["name"], c["speaker"] = name, speaker
        for k in ("text", "en", "text_en"):
            c.setdefault(k, "")
        c["idx"], c["cue_id"] = i, str(i)
    for p, c in zip(result, result[1:]):
        assert c["start"] >= p["end"]
    output = dict(title=sh.title, offset_sec=0, dur=sh.dur, version=outver, cues=result)
    atomic_json(dest, output, indent=1)
    atomic_json(W / f"stitched_{outver}.json", output, indent=1)
    print(f"review-apply: {len(result)} cues ({len(inserts)} inserted) -> {dest}; "
          f"timing adjustments={trimmed}, empty existing cues removed={removed_empty}")
