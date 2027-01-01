"""apply-review: review-app export (review_decisions.jsonl) -> new version, without re-snapping user times.

Stage 1 (generic): apply ops in file order to the base ASS + cues.json:
  set_speaker (name/guest/off_cast), set_text, retime (incl. layer/margin_v), insert, delete,
  merge (absorbed cue dropped), split (parts), note.
  cue_id = 0-based Dialogue index in the base ASS; inserts 'insert:<start>'; split parts '<id>.N'.
Stage 2 (show-specific, optional): --resolve <file.json> fills JA / fixes EN / stacks cues that the
  review left as WIP, timing-only inserts, typos, pronoun-pass changes (see README "resolve file").
Stage 3 (export): auto-stack any remaining overlap between user-timed cues (layer 1, MarginV 105),
  mark overlap_ok partners, ritual_ok stock phrases, write <out>/stitched_<ver>.json and
  <out>/versions/<ver>_pre_onset.ass (base header kept). Then run `subs gate <ver>`.
User edits are authoritative; nothing here re-times or rewrites a user line except via --resolve.
"""
from __future__ import annotations
import argparse, copy, hashlib, json
from collections import Counter
from pathlib import Path
from .common import Show, tm, STACK, import_write_ass


def norm_speaker(n):
    n = (n or "").strip()
    if not n or n == "unsure":
        return "Member"
    return n


def stage1(base_ass: Path, base_cues: Path, review: Path):
    raw = base_ass.read_bytes()
    rows = [json.loads(l) for l in open(review, encoding="utf-8") if l.strip()]
    hdr = rows[0]
    if hdr.get("record") == "header" and hdr.get("ass_sha256"):
        assert hdr["ass_sha256"] == hashlib.sha256(raw).hexdigest(), "review was made against a different ASS (sha mismatch)"
    else:
        rows.insert(0, {})
    dl = [l for l in raw.decode().splitlines() if l.startswith("Dialogue:")]
    base = json.loads(base_cues.read_text())["cues"]
    assert len(dl) == len(base), (len(dl), len(base))
    cues = {}
    for i, (L, c) in enumerate(zip(dl, base)):
        p = L.split(",", 9)
        assert abs(tm(p[1]) - c["start"]) < 0.02, (i, p[1], c["start"])
        cues[str(i)] = dict(cue_id=str(i), start=tm(p[1]), end=tm(p[2]), name=p[4], text=p[9],
                            layer=int(p[0].split(":")[1]), margin_v=int(p[7] or 60),
                            text_ja=c.get("text_ja", ""), seg=c.get("seg", ""), orig_idx=i,
                            overlap_ok=bool(c.get("overlap_ok")), ritual_ok=bool(c.get("ritual_ok")),
                            touched=set(), notes=[])
    log, cnt, problems = [], Counter(), []
    deleted = {}  # cue_id -> deleted cue snapshot (+ notes, incl. notes added after the delete)
    for n, x in enumerate(rows[1:], 2):
        op, cid = x["op"], str(x["cue_id"])
        c = cues.get(cid)
        if c is None and cid in deleted and op == "note":
            deleted[cid]["notes"].append(x["comment"]); cnt["note"] += 1; cnt["note_on_deleted"] += 1
            log.append({"line": n, "op": op, "cue_id": cid, "deleted": True}); continue
        if c is None and op != "insert" and x.get("start"):
            st = tm(x.get("old_start") or x["start"])
            cand = [k for k, v in cues.items() if abs(v["start"] - st) < 0.03]
            if len(cand) == 1:
                c = cues[cand[0]]; cid = cand[0]; cnt["start_fallback"] += 1
        if op != "insert" and c is None:
            problems.append((n, op, cid, "cue missing")); cnt["missing"] += 1; continue
        if op == "set_speaker":
            c["name"] = norm_speaker(x["name"]); c["touched"].add("speaker")
            if x.get("guest"): c["guest"] = True
            if x.get("off_cast"): c["off_cast"] = True
            c["user_name_raw"] = x["name"]
        elif op == "set_text":
            c["text"] = x["text"]; c["touched"].add("text")
        elif op == "retime":
            c["start"], c["end"] = tm(x["new_start"]), tm(x["new_end"]); c["touched"].add("time")
            if "layer" in x: c["layer"] = int(x["layer"])
            if x.get("margin_v"): c["margin_v"] = int(x["margin_v"])
        elif op == "insert":
            if cid in cues: problems.append((n, op, cid, "dup insert id"))
            cues[cid] = dict(cue_id=cid, start=tm(x["start"]), end=tm(x["new_end"]), name=norm_speaker(x.get("name")),
                             text=x.get("text", ""), layer=int(x.get("layer") or 0), margin_v=int(x.get("margin_v") or 60),
                             text_ja="", seg="review_insert", overlap_ok=False, touched={"insert", "text", "time", "speaker"},
                             notes=[], user_name_raw=x.get("name"))
        elif op == "delete":
            d = cues.pop(cid)
            deleted[cid] = dict(cue_id=cid, start=d["start"], end=d["end"], name=d["name"], text=d["text"],
                                text_ja=d.get("text_ja", ""), notes=list(d["notes"]))
        elif op == "merge":
            o = cues.get(str(x["with_cue_id"]))
            if o is None:
                problems.append((n, op, cid, "with cue missing")); continue
            c["start"], c["end"] = tm(x["new_start"]), tm(x["new_end"])
            c["text"] = x["text"]
            c["text_ja"] = (c["text_ja"] + " " + o.get("text_ja", "")).strip()
            c["notes"] += o["notes"]; c["touched"] |= {"merge", "time", "text"}
            if x.get("absorbed_action") not in ("drop", None):
                problems.append((n, op, cid, f"absorbed_action {x.get('absorbed_action')} treated as drop"))
            del cues[str(x["with_cue_id"])]
        elif op == "split":
            for p in x["parts"]:
                q = copy.deepcopy(c) if p["cue_id"] != cid else c
                q["cue_id"] = p["cue_id"]; q["start"], q["end"] = tm(p["start"]), tm(p["end"])
                q["name"] = norm_speaker(p.get("name")); q["text"] = p.get("text", "")
                q["touched"] = set(c["touched"]) | {"split", "time", "text", "speaker"}
                if p["cue_id"] != cid: q["notes"] = []; q["text_ja_parent"] = c["text_ja"]
                cues[p["cue_id"]] = q
        elif op == "note":
            c["notes"].append(x["comment"])
        else:
            problems.append((n, op, cid, "unknown op")); continue
        cnt[op] += 1
        log.append({"line": n, "op": op, "cue_id": cid})
    out = sorted(cues.values(), key=lambda c: (c["start"], c["layer"], c["end"]))
    for c in out:
        c["touched"] = sorted(c["touched"])
        c["wip"] = (c["text"].strip().upper().startswith("WIP") or not c["text"].strip())
    dl_notes = [d for d in deleted.values() if d["notes"]]
    return out, {"counts": cnt, "problems": problems, "log": log, "deleted": list(deleted.values()),
                 "deleted_with_notes": len(dl_notes)}


def _match(S, r):
    if "at" in r:
        x = tm(r["at"]); c = [k for k in S if abs(k["start"] - x) < 0.015]
    elif "cue_id" in r:
        ids = r["cue_id"] if isinstance(r["cue_id"], list) else [r["cue_id"]]
        c = [k for k in S if k["cue_id"] in ids]
    elif "cue_id_endswith" in r:
        c = [k for k in S if k["cue_id"].endswith(r["cue_id_endswith"])]
    else:
        raise SystemExit(f"resolve entry needs at/cue_id/cue_id_endswith: {r}")
    if not r.get("multi"):
        assert len(c) == 1, (r, len(c))
    return c


def stage2(S, resolve: list):
    """Apply resolve entries in order. Each: matcher + any of text/ja/seg/layer/margin_v/overlap_ok,
    stack:true (= layer 1, MarginV 105, overlap_ok), why (sets 'resolved'), why_append."""
    n = 0
    for r in resolve:
        if r.get("split"):  # split one cue at inner times, outer (user) edges kept: split=[{"text","ja"?,"end"?},...]
            (c,) = _match(S, r); parts = r["split"]; t0, t1 = c["start"], c["end"]
            for k, p in enumerate(parts):
                q = c if k == 0 else copy.deepcopy(c)
                q["start"] = t0 if k == 0 else tm(parts[k - 1]["end"])
                q["end"] = tm(p["end"]) if k < len(parts) - 1 else t1
                q["text"] = p["text"]
                if p.get("ja"): q["text_ja"] = p["ja"]; q["ja_src"] = "crop/user"
                if k: q["cue_id"] = c["cue_id"] + f".r{k}"; S.append(q)
                q["resolved"] = (r.get("why") or "split over max_dur, user outer edges kept")
            S.sort(key=lambda c: (c["start"], c.get("layer", 0), c["end"])); n += 1
            continue
        for c in _match(S, r):
            if r.get("stack"):
                c.update(STACK)
            for k, v in r.items():
                if k in ("at", "cue_id", "cue_id_endswith", "multi", "stack", "why", "why_append"):
                    continue
                if k == "ja":
                    c["text_ja"] = v; c["ja_src"] = "crop/user"
                else:
                    c[k] = v
            if "why" in r:
                c["resolved"] = r["why"]
            if "why_append" in r:
                c["resolved"] = c.get("resolved", "") + r["why_append"]
            n += 1
    for c in S:  # merged cues can carry doubled JA ("X X")
        j = c["text_ja"].split(" ")
        if len(j) == 2 and j[0] == j[1]:
            c["text_ja"] = j[0]
    return n


def auto_stack(S):
    """Layered-overlap rule: where two layer-0 cues overlap and at least one is user-timed,
    put the later one on layer 1 / MarginV 105 so both show at once."""
    base = sorted([c for c in S if not c.get("layer")], key=lambda c: (c["start"], c["end"]))
    n = []
    for i, a in enumerate(base):
        if a.get("layer"):
            continue
        for b in base[i + 1:]:
            if b["start"] >= a["end"]:
                break
            if b.get("layer") or (a.get("overlap_ok") and b.get("overlap_ok")):
                continue
            ut = lambda c: bool(set(c.get("touched") or []) & {"time", "insert", "split"})
            if ut(a) or ut(b):
                b.update(STACK); b["resolved"] = (b.get("resolved", "") + " | auto-stacked over overlapping cue").lstrip(" |")
                n.append(b["start"])
    return n


def export(S, show: Show, base_ass: Path, base_cues: Path, ver: str, stock):
    WA = import_write_ass()
    for c in S:
        if stock.match(c["text"].strip()): c["ritual_ok"] = True
    for c in S:
        if c.get("layer"):
            for d in S:
                if d is not c and not d.get("layer") and d["start"] < c["end"] and c["start"] < d["end"]:
                    d["overlap_ok"] = True
    S.sort(key=lambda c: (c["start"], c.get("layer", 0), c["end"]))
    out = []
    for c in S:
        n = c["name"] or "Member"
        if n in ("Unknown", "unknown", "unsure"): n = "Member"
        o = dict(idx=len(out), start=round(c["start"], 3), end=round(c["end"], 3),
                 text_ja=c.get("text_ja") or c.get("text_ja_parent", ""),
                 text=c["text"].strip(), en=c["text"].strip(), text_en=c["text"].strip(), name=n, speaker=n,
                 seg=c.get("seg", ""), cue_id=c["cue_id"])
        if c.get("layer"): o["layer"] = int(c["layer"])
        if int(c.get("margin_v", 60) or 60) != 60: o["margin_v"] = int(c["margin_v"])
        for k in ("ritual_ok", "overlap_ok"):
            if c.get(k): o[k] = True
        if set(c.get("touched") or []) & {"time", "insert"}: o["user_time"] = True
        if c.get("notes"): o["review_note"] = " | ".join(c["notes"])
        if c.get("resolved"): o["resolved"] = c["resolved"]
        out.append(o)
    meta = {k: v for k, v in json.loads(base_cues.read_text()).items() if k != "cues"}
    meta["version"] = ver
    meta["source"] = "apply-review"
    (show.out / f"stitched_{ver}.json").write_text(json.dumps({**meta, "cues": out}, ensure_ascii=False, indent=1))
    hdr = base_ass.read_text(encoding="utf-8-sig").split("[Events]")[0]
    L = [hdr + "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"]
    for c in out:
        t = WA.cue_en(c).replace("\n", r"\N"); assert t.strip(), c
        L.append(f"Dialogue: {int(c.get('layer', 0))},{WA.ts_ass(c['start'])},{WA.ts_ass(c['end'])},Default,"
                 f"{c['name']},0,0,{int(c.get('margin_v', 60))},,{t}\n")
    p = show.out / "versions" / f"{ver}_pre_onset.ass"
    p.write_text("".join(L), encoding="utf-8")
    return out, p


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs apply-review", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".", help="show workdir (holds subs.json)")
    ap.add_argument("--out", help="write outputs here instead of the workdir (smoke tests)")
    ap.add_argument("--base", required=True, help="base version the review was made on, e.g. v03")
    ap.add_argument("--review", required=True, help="review_decisions.jsonl from the review app")
    ap.add_argument("--resolve", help="show-specific resolve JSON (list of entries), applied after the ops")
    ap.add_argument("--ver", required=True, help="new version name, e.g. v04")
    ap.add_argument("--no-auto-stack", action="store_true", help="do not auto-layer leftover user-timed overlaps")
    ap.add_argument("--allow-wip", action="store_true", help="export even if WIP/empty lines remain (never deliver)")
    a = ap.parse_args(argv)
    show = Show(a.workdir, a.out)
    base_ass, base_cues = show.ver_in(a.base), show.ver_in(a.base, "_cues.json")
    S, log = stage1(base_ass, base_cues, Path(a.review))
    build = show.out / "build" / a.ver; build.mkdir(parents=True, exist_ok=True)
    (build / "stage1_cues.json").write_text(json.dumps(S, ensure_ascii=False, indent=1))
    (build / "apply_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
    print("applied", dict(log["counts"])); print("problems", log["problems"])
    print("deleted", len(log["deleted"]), "| with notes", log["deleted_with_notes"], "(see build/<ver>/apply_log.json 'deleted')")
    for d in log["deleted"]:
        if d["notes"]: print("  deleted-note", d["cue_id"], round(d["start"], 2), d["notes"])
    print("cues", len(S), "wip", sum(c["wip"] for c in S), "with notes", sum(bool(c["notes"]) for c in S))
    if a.resolve:
        print("resolved", stage2(S, json.loads(Path(a.resolve).read_text(encoding="utf-8"))))
    left = [(c["start"], c["text"]) for c in S if c["text"].strip().upper().startswith("WIP") or not c["text"].strip()]
    if left and not a.allow_wip:
        raise SystemExit(f"{len(left)} WIP/empty lines left (fill them in the resolve file): {left[:10]}")
    if not a.no_auto_stack:
        st = auto_stack(S); print("auto-stacked", len(st), [round(x, 2) for x in st][:20])
    (build / "stage2_cues.json").write_text(json.dumps(S, ensure_ascii=False, indent=1))
    out, p = export(S, show, base_ass, base_cues, a.ver, show.stock_re())
    print("wrote", len(out), "->", p, "| next: subs gate", a.ver)


if __name__ == "__main__":
    main()
