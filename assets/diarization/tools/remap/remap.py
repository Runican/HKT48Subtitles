#!/usr/bin/env python3
"""Fixed HKT speaker-hint remap: carry Pass D / vN speaker hints onto a newer subtitle version.

  remap.py --show <workdir> --to v02 [--from v01|passd] [--out <dir>] [--audio auto|<wav>]
           [--audio-dir <dir>] [--dry-run] [--force] [--overlap-rescore auto|never]

Read-only on the show folder (except the default output dir), the voice bank and the repo.
See README.md for the rules.
"""
import argparse, json, os, re, subprocess, sys, time
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from remap_lib import (BANK, HINT_HDR_10, HINT_HDR_11, NONPERSON, OSD_PY, OV_HDR,  # noqa: E402
                       REPO, RemapError, align, blocked_label, clean, clean_en, cue_en, cue_speaker,
                       fmt, is_pure_cheer, load_centroids, load_cues, nz, parse_ass, rd,
                       sha256, t2s, tsv_text, verify_centroids, DIAR_COMMON_PATH)
from audio_sources import AudioSource  # noqa: E402

TOOL_VERSION = "1.0"


AUDIO_VERDICT = "NEEDS AUDIO: ask Stage Manager for the ranges above, then rerun with --audio-dir"


def verdict(reasons):
    flat = [" ".join(str(r).split()) for r in reasons]
    return "NEEDS DIARIZER: yes: " + ", ".join(flat) if flat else "NEEDS DIARIZER: no"


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def alignment_ambiguities(old, new, mapping):
    """Clusters where cues were both added and removed close together (within 10 s)."""
    events = []
    for ps, ns in mapping:
        for i in (ps if not ns else []):
            events.append((old[i]["start"], old[i]["end"], "removed"))
        for j in (ns if not ps else []):
            events.append((new[j]["start"], new[j]["end"], "added"))
    fixed = [(new[ns[0]]["start"], new[ns[0]]["end"]) for ps, ns in mapping
             if events and len(ps) == 1 and len(ns) == 1
             and (old[ps[0]]["start"], old[ps[0]]["end"], old[ps[0]]["text_ja"])
             == (new[ns[0]]["start"], new[ns[0]]["end"], new[ns[0]]["text_ja"])]
    clusters = []
    for e in sorted(events):
        # do not join clusters across an exactly preserved cue
        if clusters:
            c = clusters[-1]
            end = c["end_s"]
            separated = e[0] - end > 10 or any(
                end <= t0 and t1 <= e[0] for t0, t1 in fixed)
            if not separated:
                c["events"].append(e)
                c["end_s"] = max(end, e[1])
                continue
        clusters.append(dict(events=[e], end_s=e[1]))
    out = []
    for c in clusters:
        ev = c["events"]
        na = sum(e[2] == "added" for e in ev)
        nr = sum(e[2] == "removed" for e in ev)
        if na and nr:
            out.append(f"{fmt(ev[0][0])}-{fmt(c['end_s'])}: {na} added and {nr} removed cues close together")
    return out


def guest_related(d, guests, gw):
    prev = d.get("previous")
    if d["segment"] in gw or d["current_tag"] in guests or d["pool_changed"]:
        return True
    return any(x["tag"] in guests for x in (prev or []))


def guest_change_list(d, H0):
    prev = [H0[i + 1] for i in d["old_idx"]]
    ch = []
    if d["kind"] == "added":
        ch.append("added")
    if d["action"] == "reembedded":
        ch.append("re-embedded")
    if any(p[3] != d["current_tag"] for p in prev) and (
            len(prev) == 1 or all(p[3] != d["current_tag"] for p in prev)):
        ch.append("retagged")
    if d["ja_changed"]:
        ch.append("text changed")
    if prev and "hint" in d and any((p[5], p[6]) != (d["hint"], d["confidence"]) for p in prev) and (
            len(prev) == 1 or all((p[5], p[6]) != (d["hint"], d["confidence"]) for p in prev)):
        ch.append("hint changed")
    return ch


def agrees_with_top(tag, top):
    return bool(top and str(top).strip() and tag == top)


def guest_agrees(d, H0, guests, top, hint, confidence):
    """True for a carried tag/text-only change whose tag is the unchanged top candidate."""
    if d["kind"] != "unchanged" or d["action"] != "carried" or len(d["old_idx"]) != 1:
        return False
    p = H0[d["old_idx"][0] + 1]
    ch = guest_change_list(d, H0)
    if not ch or not set(ch) <= {"retagged", "text changed"}:
        return False
    if (p[0], p[1]) != (d["start"], d["end"]) or d["seg_changed"] or d["pool_changed"]:
        return False
    if (p[5], p[6]) != (hint, confidence):
        return False
    if p[3] in guests and d["current_tag"] not in guests:
        return False
    if len(p) > 10 and p[10] != top:
        return False
    return agrees_with_top(d["current_tag"], top)


def vnum(v):
    m = re.fullmatch(r"v(\d+)", v or "")
    return int(m[1]) if m else None


def git_state():
    try:
        def run(*a):
            return subprocess.check_output(["git", "--no-optional-locks", "-C", str(REPO), *a], text=True,
                                           stderr=subprocess.DEVNULL)
        return (run("rev-parse", "HEAD") + run("status", "--porcelain=v1")).strip()
    except Exception as e:
        return f"unavailable: {e}"


def manifest(paths):
    out = {}
    for p in paths:
        p = Path(p)
        if p.exists() and p.is_file():
            out[str(p)] = sha256(p)
    return out


def pick_base(D, to, frm):
    tn = vnum(to)
    if frm in (None, "auto"):
        cands = []
        for p in D.glob("speaker_hints_v*.tsv"):
            n = vnum(p.stem.replace("speaker_hints_", ""))
            if n is not None and n < tn:
                cands.append((n, p))
        frm = f"v{max(cands)[0]:02d}" if cands else "passd"
    if frm == "passd":
        return "passd", D / "speaker_hints.tsv", D / "possible_overlaps.tsv"
    if vnum(frm) is None or vnum(frm) >= tn:
        raise RemapError(f"--from {frm} must be passd or a version before {to}")
    return frm, D / f"speaker_hints_{frm}.tsv", D / f"possible_overlaps_{frm}.tsv"


def check_version_files(S, v):
    cues_p, ass_p = S / "versions" / f"{v}_cues.json", S / "versions" / f"{v}.ass"
    for p in (cues_p, ass_p):
        if not p.exists():
            raise RemapError(f"missing {p}")
    cues, ass = load_cues(cues_p), parse_ass(ass_p)
    if len(cues) != len(ass):
        raise RemapError(f"{v}: {cues_p.name} has {len(cues)} cues but {ass_p.name} has {len(ass)} Dialogue lines")
    bad = []
    for j, (c, a) in enumerate(zip(cues, ass)):
        if (fmt(c["start"]), fmt(c["end"]), cue_speaker(c)) != (a["start"], a["end"], a["name"]):
            bad.append((j, fmt(c["start"]), a["start"], cue_speaker(c), a["name"]))
        elif clean_en(cue_en(c)) != clean_en(a["text"]):
            bad.append((j, fmt(c["start"]), "text", cue_en(c), a["text"]))
    if bad:
        raise RemapError(f"{v}: cues.json and .ass disagree on {len(bad)} cue(s), first: {bad[:3]}")
    return cues, ass


def base_rows_to_cues(H):
    return [dict(start=t2s(r[0]), end=t2s(r[1]), text_ja=r[4], seg=r[2], tag=r[3]) for r in H[1:]]


def merge_ranges(ws, pad=1.0):
    out = []
    for x, y in sorted(ws):
        x, y = max(0.0, x - pad), y + pad
        if out and x <= out[-1][1] + 0.01:
            out[-1][1] = max(out[-1][1], y)
        else:
            out.append([x, y])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", required=True, help="show workdir, e.g. /workspace/work/hkt48_20261228_kiv4_kokoten")
    ap.add_argument("--to", required=True, help="target version, e.g. v02")
    ap.add_argument("--from", dest="frm", default="auto",
                    help="base: passd, v01, ... (default: latest earlier signed-off hints)")
    ap.add_argument("--out", default=None, help="output dir (default <show>/diarization)")
    ap.add_argument("--audio", default="auto",
                    help="auto (original.wav, else segments/*/original.wav) or a 16 kHz whole-show WAV")
    ap.add_argument("--audio-dir", default=None, help="folder of slice WAVs with offsets")
    ap.add_argument("--dry-run", action="store_true", help="plan only: diff, actions, audio needs; write nothing")
    ap.add_argument("--force", action="store_true", help="overwrite existing outputs")
    ap.add_argument("--overlap-rescore", default="auto", choices=["auto", "never"],
                    help="rescore E17 rank of retimed overlap flags (needs .venv_osd + pyannote)")
    ap.add_argument("--replay-embeddings", default=None,
                    help="regression only: JSON {start|end: embedding} used instead of audio")
    def arg_error(message):
        ap.print_usage(sys.stderr)
        stop("invalid arguments: " + message)
        ap.exit(2)

    ap.error = arg_error
    a = ap.parse_args(argv)
    t_start = time.time()
    try:
        os.nice(10)
    except Exception:
        pass
    try:
        return run(a, t_start)
    except RemapError as e:
        stop(e.msg)
        return e.code or 2
    except Exception as e:
        import traceback
        traceback.print_exc()
        stop(f"unexpected {type(e).__name__}: {e}")
        return 1


def stop(msg):
    print("STOP: " + msg)
    print(verdict([msg]))


def run(a, t_start):
    S = Path(a.show).resolve()
    D = S / "diarization"
    to = a.to
    if vnum(to) is None:
        raise RemapError("--to must look like v02")
    base_label, base_hints_p, base_ov_p = pick_base(D, to, a.frm)
    out_dir = Path(a.out).resolve() if a.out else D
    work = out_dir / f"remap_{to}_work"
    outputs = dict(hints=out_dir / f"speaker_hints_{to}.tsv",
                   full=out_dir / f"speaker_hints_review_fullname_{to}.tsv",
                   overlaps=out_dir / f"possible_overlaps_{to}.tsv",
                   notes=out_dir / f"speaker_notes_{to}.md")
    log = []

    # ---------- inputs ----------
    for p in (base_hints_p, D / "make_hints_config.json", S / "segments_def.json"):
        if not p.exists():
            raise RemapError(f"missing {p}")
    new_cues, new_ass = check_version_files(S, to)
    cfg = json.loads((D / "make_hints_config.json").read_text(encoding="utf-8"))
    CAST = list(cfg["cast"])
    GUESTS = list(cfg.get("bank_guest_candidates") or [])
    GW = set(cfg.get("guest_windows") or [])

    def guest_seg(seg):
        return seg in GW

    H0 = rd(base_hints_p)
    base_hdr = H0[0]
    if base_hdr not in (HINT_HDR_10, HINT_HDR_11):
        raise RemapError(f"unexpected header in {base_hints_p}: {base_hdr}")
    base_has_top = base_hdr == HINT_HDR_11
    old = base_rows_to_cues(H0)
    base_warn = []
    base_structural_warn = False
    base_tag_changes = []
    if base_label != "passd":
        bc = S / "versions" / f"{base_label}_cues.json"
        if bc.exists():
            bcl = load_cues(bc)
            if len(bcl) != len(old):
                base_structural_warn = True
                base_warn.append(f"{bc.name} has {len(bcl)} cues, base hints have {len(old)}")
            else:
                mism = [i for i, (c, o) in enumerate(zip(bcl, old))
                        if (fmt(c["start"]), fmt(c["end"])) != (fmt(o["start"]), fmt(o["end"]))]
                tagm = [i for i, (c, o) in enumerate(zip(bcl, old)) if cue_speaker(c) != o["tag"]]
                if mism:
                    base_structural_warn = True
                    base_warn.append(f"{bc.name} timing differs from base hints on {len(mism)} cue(s)")
                if tagm:
                    base_tag_changes = [(i, cue_speaker(bcl[i])) for i in tagm]
                    base_warn.append(f"{bc.name} differs from the signed-off base hints (tags) on "
                                     + ", ".join(H0[i + 1][0] for i in tagm[:5]) + (" ..." if len(tagm) > 5 else "")
                                     + "; the base hints are authoritative")

    # ---------- hashes at start ----------
    passd_files = [D / n for n in ("speaker_hints.tsv", "speaker_hints.json", "possible_overlaps.tsv",
                                   "overlap_flags.tsv", "make_hints_config.json", "centroids.npz", "centroids.json",
                                   "seed_cues.tsv", "cache/show_emb.json")]
    inputs = [S / "versions" / f"{to}.ass", S / "versions" / f"{to}_cues.json", S / "segments_def.json",
              base_hints_p, base_ov_p, S / "subs.json", S / "versions" / "v01_pre_diar_cues.json"]
    if base_label != "passd":
        inputs += [S / "versions" / f"{base_label}.ass", S / "versions" / f"{base_label}_cues.json"]
    bank_files = sorted(p for p in BANK.rglob("*") if p.is_file())
    H_start = dict(inputs=manifest(inputs), passd=manifest(passd_files), bank=manifest(bank_files),
                   tool=manifest([DIAR_COMMON_PATH]))
    G_start = git_state()

    # ---------- alignment ----------
    new = [dict(start=c["start"], end=c["end"], text_ja=c["text_ja"], seg=c["seg"]) for c in new_cues]
    mapping = align(old, new)
    recs, removed = [], []
    for ps, ns in mapping:
        if not ns:
            removed.extend(ps)
            continue
        for j in ns:
            recs.append(dict(j=j, ps=list(ps), split=len(ns) > 1))
    recs.sort(key=lambda r: r["j"])
    if [r["j"] for r in recs] != list(range(len(new))):
        raise RemapError("alignment did not cover every new cue exactly once")

    top_src, top_note = {}, None
    P0 = None
    pj = D / "speaker_hints.json"
    if pj.exists():
        P0 = json.loads(pj.read_text(encoding="utf-8"))
    if not base_has_top:
        if base_label == "passd" and P0 is not None and len(P0) == len(old):
            for i, p in enumerate(P0):
                top_src[i] = p.get("top_candidate", "")
            top_note = "base file has 10 columns; top_candidate taken from Pass D speaker_hints.json"
        else:
            # older vN base with 10 columns: recover top_candidate for carried cues from stored data,
            # keyed by the base cue window: Pass D speaker_hints.json (cue unchanged since Pass D), then
            # earlier remap detail files (cue re-embedded by that remap). Otherwise the medium hint, else blank.
            base_win = {(h[0], h[1]) for h in H0[1:]}
            found = {}
            if P0 is not None:
                for q in P0:
                    w = (q.get("start"), q.get("end"))
                    if w in base_win and q.get("top_candidate"):
                        found[w] = q["top_candidate"]
            for dp in sorted(D.glob("remap_v*_work/*detail*.json")) + sorted(D.glob("remap_v*_reembed_detail.json")):
                if dp.parent.name.startswith("remap_v") and dp.parent.name > "remap_" + base_label + "_work":
                    continue
                try:
                    dd = json.loads(dp.read_text(encoding="utf-8"))
                except Exception:
                    continue
                items = dd if isinstance(dd, list) else (dd.get("details") if isinstance(dd, dict) else None)
                if not isinstance(items, list):
                    continue
                for q in items:
                    if not isinstance(q, dict):
                        continue
                    w = (q.get("start"), q.get("end"))
                    t = q.get("top_candidate") or q.get("top")
                    if w in base_win and isinstance(t, str) and t and w not in found:
                        found[w] = t
            for i, h in enumerate(H0[1:]):
                if (h[0], h[1]) in found:
                    top_src[i] = found[(h[0], h[1])]
            top_note = ("base file has 10 columns; top_candidate recovered from stored Pass D / earlier remap "
                        "scores for %d of %d base cues, else the carried medium hint, the re-embedded top, or blank"
                        % (len(top_src), len(H0) - 1))

    def base_top(i):
        h = H0[i + 1]
        if base_has_top:
            return h[10]
        return top_src.get(i, "") or (h[5] if h[6] == "medium" else "")

    # Count and timing mismatches still always need Diarizer.
    base_needs = base_structural_warn or any(
        not agrees_with_top(tag, base_top(i)) for i, tag in base_tag_changes)

    # ---------- decide actions ----------
    details = []
    for r in recs:
        j, ps = r["j"], r["ps"]
        c, aa = new_cues[j], new_ass[j]
        row = [aa["start"], aa["end"], c["seg"], aa["name"], clean(c["text_ja"])] + [""] * 6
        prev = H0[ps[0] + 1] if ps else None
        p = old[ps[0]] if ps else None
        one = bool(ps) and not r["split"] and len(ps) == 1
        if not ps:
            kind = "added"
        elif r["split"]:
            kind = "resplit"
        elif len(ps) > 1:
            kind = "merged"
        elif aa["start"] != prev[0]:
            kind = "start_shifted"
        elif aa["end"] != prev[1]:
            kind = "end_extended" if c["end"] > p["end"] else "end_shortened"
        else:
            kind = "unchanged"
        ja_changed = one and clean(p["text_ja"]) != row[4]
        tag_changed = one and prev[3] != row[3]
        seg_changed = bool(ps) and any(H0[i + 1][2] != row[2] for i in ps)
        if kind in ("added", "merged", "resplit"):
            diff = kind
        elif kind != "unchanged" and ja_changed:
            diff = "both"
        elif kind != "unchanged":
            diff = "timing"
        elif ja_changed:
            diff = "text"
        elif tag_changed:
            diff = "tag"
        else:
            diff = "same"
        prev_medium = bool(prev is not None and prev[6] == "medium")
        pool_changed = bool(ps) and any(guest_seg(H0[i + 1][2]) != guest_seg(row[2]) for i in ps)
        block = blocked_label(row[3], row[4])
        # Unchanged window: carry (medium or unsure). Reading-time end extension: carry only if
        # previously medium; a previously unsure end-extended cue is re-embedded (promotion gate),
        # as in the 261227/261228 remaps.
        if not pool_changed and (kind == "unchanged" or (kind == "end_extended" and prev_medium)):
            action, gate = "carried", "carried"
        else:
            action = "reembedded"
            if prev_medium and kind in ("start_shifted", "end_shortened", "resplit"):
                gate = "pass_d"
            elif kind == "merged":
                comp = [H0[i + 1] for i in ps]
                gate = "pass_d" if all(h[6] == "medium" for h in comp) and len({h[5] for h in comp}) == 1 else "promotion"
            elif pool_changed and kind in ("unchanged", "end_extended") and prev_medium:
                gate = "pass_d"
            else:
                gate = "promotion"
        details.append(dict(idx=j, old_idx=ps, kind=kind, diff=diff, action=action, gate=gate, row=row,
                            ja_changed=ja_changed, tag_changed=tag_changed, seg_changed=seg_changed,
                            pool_changed=pool_changed, prev_medium=prev_medium, blocked=block,
                            start=row[0], end=row[1], segment=row[2], current_tag=row[3], ja_text=row[4]))
    need = [d for d in details if d["action"] == "reembedded"]

    alignment_warn = alignment_ambiguities(old, new, mapping)

    # ---------- audio planning ----------
    replay = json.loads(Path(a.replay_embeddings).read_text()) if a.replay_embeddings else None
    audio = None
    missing = []
    if replay is None and (need or not a.dry_run):
        audio = AudioSource(S, a.audio, a.audio_dir)
    if need and replay is None:
        missing = audio.missing([(t2s(d["start"]), t2s(d["end"])) for d in need])

    diffcounts = Counter(d["diff"] for d in details)
    diff_report = dict(timing_only=diffcounts["timing"], japanese_only=diffcounts["text"], both=diffcounts["both"],
                       tag_only=diffcounts["tag"], added=diffcounts["added"], removed=len(removed),
                       merged=diffcounts["merged"], resplit=diffcounts["resplit"], unchanged=diffcounts["same"])
    acts = Counter(d["action"] for d in details)

    if a.dry_run or missing:
        # Preliminary verdict: only what is known before scoring.
        early = []
        kept_dis = [d for d in details if d["action"] == "carried" and not d["blocked"]
                    and H0[d["old_idx"][0] + 1][6] == "medium"
                    and H0[d["old_idx"][0] + 1][5] != d["current_tag"]]
        if kept_dis:
            early.append(plural(len(kept_dis), "medium disagreement"))
        dem = [d for d in details if d["action"] == "carried" and d["blocked"] and d["prev_medium"]]
        if dem:
            early.append(plural(len(dem), "demotion"))
        if base_ov_p.exists():
            try:
                bo = rd(base_ov_p)
            except Exception:
                bo = []
            by_old = {}
            for d in details:
                for i in d["old_idx"]:
                    by_old.setdefault(i, []).append(d)
            idx_old = {}
            for i, h in enumerate(H0[1:]):
                idx_old.setdefault((h[0], h[1]), i)
            nret, ndrop = 0, 0
            for r in bo[1:]:
                i = idx_old.get((r[0], r[1]))
                ds = by_old.get(i, []) if i is not None else []
                if not ds:
                    ndrop += 1
                elif any((d["start"], d["end"]) != (r[0], r[1]) or d["kind"] in ("merged", "resplit") for d in ds):
                    nret += 1
            if nret:
                early.append(plural(nret, "retimed overlap flag"))
            if ndrop:
                early.append(plural(ndrop, "dropped overlap flag"))
        else:
            early.append("missing base overlap file")
        ng = 0
        for d in details:
            if not ((d["segment"] in GW or d["current_tag"] in GUESTS or d["pool_changed"]
                     or any(H0[i + 1][3] in GUESTS for i in d["old_idx"])) and guest_change_list(d, H0)):
                continue
            if d["action"] == "carried" and len(d["old_idx"]) == 1:
                i = d["old_idx"][0]
                p = H0[i + 1]
                hint, conf = ("unsure", "unsure") if d["blocked"] and p[6] != "unsure" else (p[5], p[6])
                if guest_agrees(d, H0, GUESTS, base_top(i), hint, conf):
                    continue
            ng += 1
        if ng:
            early.append(plural(ng, "changed guest cue"))
        if base_needs:
            early.append("base cues warning")
        if alignment_warn:
            early.append("alignment ambiguity")
    if a.dry_run or missing:
        L = [f"remap {S.name}: {base_label} -> {to} ({len(old)} -> {len(new)} cues)" + (" [dry-run]" if a.dry_run else "")]
        L.append("diff: " + ", ".join(f"{k} {v}" for k, v in diff_report.items()))
        L.append(f"actions: carried {acts['carried']}, re-embed {acts['reembedded']}")
        kinds = Counter(d["kind"] + ("/pool_changed" if d["pool_changed"] else "") for d in need)
        L.append("re-embed by kind: " + (", ".join(f"{k} {v}" for k, v in kinds.items()) or "none"))
        for w in base_warn:
            L.append("note: " + w)
        if audio is not None:
            L.append(f"audio: {audio.describe()}")
        if missing:
            L.append(f"MISSING AUDIO for {len(missing)} window(s); request these show-time ranges from Stage Manager:")
            for x, y in merge_ranges(missing):
                L.append(f"  {fmt(x)} - {fmt(y)}  (start {x:.2f}s, duration {y - x:.2f}s)")
        elif need and replay is None:
            L.append("audio covers every window that needs re-embedding")
        else:
            L.append("no audio needed" if not need else "replay embeddings supplied")
        print("\n".join(L[:30]))
        if len(L) > 30:
            print(f"... {len(L) - 30} more lines not shown")
        if missing:
            print(AUDIO_VERDICT)
            if early:
                print(verdict(early))
            return 3
        print(verdict(early))
        return 0

    # ---------- overwrite guard ----------
    if not a.force:
        ex = [str(p) for p in list(outputs.values()) + [work] if p.exists()]
        if ex:
            raise RemapError("outputs already exist (use --force to overwrite): " + ", ".join(ex))
    out_dir.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    (work / "hashes_start.json").write_text(json.dumps(dict(H_start, git=G_start), indent=1), encoding="utf-8")

    # ---------- centroids ----------
    CENT, cent_src = load_centroids(D, cfg)
    if not set(CAST + GUESTS) <= set(CENT):
        raise RemapError(f"centroids missing for {sorted(set(CAST + GUESTS) - set(CENT))}")
    cok, cn = verify_centroids(CENT, D, cfg, pj)

    def rank(e, seg):
        cands = GUESTS if guest_seg(seg) else CAST
        return sorted(((n, float(e @ CENT[n])) for n in cands), key=lambda x: -x[1])

    # ---------- audio verification for segment/slice sources ----------
    audio_check = None
    cache_p = D / "cache/show_emb.json"
    if need and audio is not None and audio.kind != "original.wav" and cache_p.exists():
        mc = json.loads(cache_p.read_text())
        pre_p = S / "versions" / "v01_pre_diar_cues.json"
        cand = []
        src_cues = old if base_label == "passd" else (load_cues(pre_p) if pre_p.exists() else [])
        for c in src_cues:
            k = fmt(c["start"]) + "|" + fmt(c["end"])
            if c["end"] - c["start"] >= 1.0 and mc.get(k) is not None:
                cand.append(c)
        step = max(1, len(cand) // 12)
        checks = []
        for o in cand[::step][:12]:
            pc = audio.piece_for(o["start"], o["end"])
            if pc is None:
                continue
            e = audio.embed(o["start"], o["end"])
            if e is None:
                continue
            k = fmt(o["start"]) + "|" + fmt(o["end"])
            cos = float(nz(e) @ nz(np.asarray(mc[k], dtype=np.float32)))
            checks.append(dict(window=k, piece=pc["name"], cos=round(cos, 6)))
        if checks:
            audio_check = dict(n=len(checks), min_cos=min(c["cos"] for c in checks), checks=checks)
            if audio_check["min_cos"] < 0.999:
                raise RemapError(f"audio offset check failed: a re-embedded Pass D cue differs from its Pass D "
                                 f"embedding (min cos {audio_check['min_cos']}); details {checks}")
        else:
            audio_check = dict(n=0, note="no Pass D cue available inside the audio pieces to verify offsets")

    # ---------- score ----------
    EMB = {}
    for d in details:
        row = d["row"]
        ps = d["old_idx"]
        prev = H0[ps[0] + 1] if ps else None
        dur = round(t2s(row[1]) - t2s(row[0]), 2)
        d["dur"] = dur
        second = None
        if d["action"] == "carried":
            row[5:10] = prev[5:10]
            if base_has_top:
                row[10] = prev[10]
            else:
                row[10] = top_src.get(ps[0], "") or (prev[5] if prev[6] == "medium" else "")
        else:
            min_cos, min_margin = (.40, .05) if d["gate"] == "pass_d" else (.50, .10)
            if guest_seg(row[2]):
                min_cos = max(min_cos, .60)
            key = row[0] + "|" + row[1]
            if replay is not None:
                if key not in replay:
                    raise RemapError(f"replay embeddings lack {key}")
                e = None if replay[key] is None else np.asarray(replay[key], dtype=np.float32)
            else:
                e = audio.embed(t2s(row[0]), t2s(row[1]))
            EMB[key] = None if e is None else [float(v) for v in e]
            if e is None:
                row[5:11] = ["unsure", "unsure", "", "", "", ""]
            else:
                sc = rank(nz(e), row[2])
                (top, s), (ru, second) = sc[0], sc[1]
                mg = s - second
                ok = s >= min_cos and mg >= min_margin and dur >= .7 and not d["blocked"]
                row[5:11] = [top if ok else "unsure", "medium" if ok else "unsure",
                             str(round(s, 3)), str(round(mg, 3)), ru, top]
            if not base_has_top and not row[10]:
                pass
        d["cleaned"] = None
        if d["blocked"] and row[6] != "unsure":
            d["cleaned"] = dict(was_hint=row[5], reason=d["blocked"])
            row[5:7] = ["unsure", "unsure"]
        elif d["blocked"] and d["action"] == "reembedded":
            mids = [H0[i + 1][5] for i in ps if H0[i + 1][6] == "medium"]
            if mids:
                d["cleaned"] = dict(was_hint=" / ".join(mids), reason=d["blocked"])
        d["runner_cos"] = "" if second is None else str(round(second, 3))
        comps = [dict(idx=i, start=H0[i + 1][0], end=H0[i + 1][1], segment=H0[i + 1][2], tag=H0[i + 1][3],
                      hint=H0[i + 1][5], confidence=H0[i + 1][6], cos=H0[i + 1][7], margin=H0[i + 1][8],
                      runner_up=H0[i + 1][9], top=(H0[i + 1][10] if base_has_top else top_src.get(i, "")))
                 for i in ps]
        d["previous"] = comps
        if d["kind"] == "merged":
            mediums = [x["hint"] for x in comps if x["confidence"] == "medium"]
            if row[6] == "medium":
                change = "promoted" if not mediums else ("same" if all(m == row[5] for m in mediums) else "flipped")
            else:
                change = "demoted" if mediums else "same"
        elif d["kind"] == "added":
            change = "promoted" if row[6] == "medium" else "added_unsure"
        elif d["prev_medium"] and row[6] == "unsure":
            change = "demoted"
        elif not d["prev_medium"] and row[6] == "medium":
            change = "promoted"
        elif d["prev_medium"] and prev[5] != row[5]:
            change = "flipped"
        else:
            change = "same"
        d["change"] = change
        d.update(hint=row[5], confidence=row[6], cos=row[7], margin=row[8], runner_up=row[9], top_candidate=row[10])

    rows = [d["row"] for d in details]
    out = [list(HINT_HDR_11)] + rows

    # ---------- overlaps ----------
    ov_changes, ov_notes, weak_flags, ov_check = [], [], [], None
    out_o = None
    if base_ov_p.exists():
        O0 = rd(base_ov_p)
        if O0[0] != OV_HDR:
            raise RemapError(f"unexpected overlap header in {base_ov_p}")
        base_index = {}
        for i, h in enumerate(H0[1:]):
            base_index.setdefault((h[0], h[1]), i)
        new_of_old = {}
        for d in details:
            for i in d["old_idx"]:
                new_of_old.setdefault(i, []).append(d["idx"])
        pend = []
        for r in O0[1:]:
            i = base_index.get((r[0], r[1]))
            if i is None or i not in new_of_old:
                ov_notes.append(f"flag {r[0]}-{r[1]} has no cue in {to} (cue removed); flag dropped")
                continue
            js = sorted(set(new_of_old[i]))
            j = js[0]
            if len(js) > 1:
                o = old[i]
                j = max(js, key=lambda jj: min(new[jj]["end"], o["end"]) - max(new[jj]["start"], o["start"]))
                ov_notes.append(f"flag {r[0]}-{r[1]}: cue re-split; attached to {rows[j][0]}-{rows[j][1]}")
            d = details[j]
            h = rows[j]
            aa = new_ass[j]
            n = list(r)
            n[0], n[1], n[2] = h[0], h[1], h[2]
            n[3] = clean_en(aa["text"])
            n[4] = h[4]
            n[5] = aa["name"]
            n[6] = h[6]
            n[7] = "?"
            retimed = (n[0], n[1]) != (r[0], r[1]) or d["kind"] in ("merged", "resplit")
            old_ct_inside = bool(r[10]) and t2s(n[0]) <= t2s(r[10]) < t2s(n[1])
            if not n[10] or not old_ct_inside:
                n[10] = n[0] if (not n[10] or t2s(n[10]) < t2s(n[0])) else fmt(t2s(n[1]) - .01)
            pend.append(dict(n=n, r=r, j=j, i=i, retimed=retimed, kind=d["kind"], old_ct_inside=old_ct_inside))
        targets = [p for p in pend if p["retimed"]]
        if targets and a.overlap_rescore == "auto":
            ov_check = rescore_overlaps(S, D, to, base_label, details, rows, targets, audio, work, log, H0)
        out_o = [list(OV_HDR)]
        for p in pend:
            n = p["n"]
            chk = ov_check["flags"].get(p["r"][0] + "|" + p["r"][1]) if (ov_check and p["retimed"]) else None
            if chk:
                n[11] = str(round(chk["fused_rank_pct"] / 100, 3))
                n[12] = str(chk["ov_int"])
                n[13] = "" if chk["inst"] is None else str(chk["inst"])
                if not p["old_ct_inside"] and chk.get("spans"):
                    s0 = chk["spans"].split(";")[0].split("-")[0]
                    if t2s(n[0]) <= t2s(s0) < t2s(n[1]):
                        n[10] = s0
            if not (n[10] and t2s(n[0]) <= t2s(n[10]) < t2s(n[1])):
                n[10] = n[0]
            assert len(n) == 18 and n[7] == "?", n
            out_o.append(n)
            ch = {OV_HDR[k]: [p["r"][k], n[k]] for k in range(18) if p["r"][k] != n[k]}
            ov_changes.append(dict(old=p["r"][0] + "-" + p["r"][1], new=n[0] + "-" + n[1], kind=p["kind"],
                                   retimed=p["retimed"], main=n[5], conf=n[11], old_conf=p["r"][11],
                                   weak=bool(chk and chk["weak"]), rescored=bool(chk), changes=ch))
            if chk and chk["weak"]:
                weak_flags.append(n[0])
    else:
        ov_notes.append(f"no base overlap file {base_ov_p.name}; possible_overlaps not written")

    # ---------- verification of rows ----------
    for j, (rw, aa, c) in enumerate(zip(rows, new_ass, new_cues)):
        assert len(rw) == 11
        assert rw[:5] == [aa["start"], aa["end"], c["seg"], aa["name"], clean(c["text_ja"])], (j, rw)
        assert rw[6] in ("medium", "unsure"), rw
        if rw[6] == "unsure":
            assert rw[5] == "unsure", rw
        else:
            assert rw[5] == rw[10], rw
        if blocked_label(rw[3], rw[4]):
            assert rw[5:7] == ["unsure", "unsure"], rw

    # ---------- stats ----------
    tiers = Counter(rw[6] for rw in rows)
    agree = [rw for rw in rows if rw[6] == "medium" and rw[5] == rw[3]]
    disagree = [d for d in details if d["confidence"] == "medium" and d["hint"] != d["current_tag"]]
    promotions = [d for d in details if d["change"] == "promoted"]
    demotions = [d for d in details if d["change"] == "demoted"]
    flips = [d for d in details if d["change"] == "flipped"]
    relabels = [d for d in details if d["seg_changed"]]
    guest_checks = [d for d in details if guest_seg(d["segment"]) or d["current_tag"] in GUESTS or d["pool_changed"]]

    # ---------- write ----------
    outputs["hints"].write_text(tsv_text(out), encoding="utf-8")
    outputs["full"].write_bytes(outputs["hints"].read_bytes())
    if out_o is not None:
        outputs["overlaps"].write_text(tsv_text(out_o), encoding="utf-8")

    guest_diag = []
    mc_cache = None
    for d in guest_checks:
        e = None
        if d["action"] == "reembedded":
            e = EMB.get(d["start"] + "|" + d["end"])
        elif d["previous"]:
            # carried cue: use the saved embedding of its (unchanged) window, from the Pass D cache
            # or from an earlier remap's re-embedding file; never load audio or the model for notes
            if mc_cache is None:
                mc_cache = {}
                for rp in sorted(D.glob("remap_v*_work/reembed_v*.json")):
                    try:
                        mc_cache.update(json.loads(rp.read_text()))
                    except Exception:
                        pass
                if cache_p.exists():
                    mc_cache.update(json.loads(cache_p.read_text()))
            pv = d["previous"][0]
            e = mc_cache.get(pv["start"] + "|" + pv["end"])
            if e is None:
                e = mc_cache.get(d["start"] + "|" + d["end"])
        allsc = {}
        if e is not None:
            en = nz(np.asarray(e, dtype=np.float32))
            allsc = {k: round(float(en @ CENT[k]), 3) for k in CAST + GUESTS}
        guest_diag.append(dict(start=d["start"], segment=d["segment"], tag=d["current_tag"], hint=d["hint"],
                               confidence=d["confidence"], pool="guests" if guest_seg(d["segment"]) else "main cast",
                               guest_scores={g: allsc.get(g) for g in GUESTS} if allsc else {},
                               cast_top=sorted(((n, v) for n, v in allsc.items() if n in CAST),
                                               key=lambda x: -x[1])[:2]))

    H_end = dict(inputs=manifest(inputs), passd=manifest(passd_files), bank=manifest(bank_files),
                 tool=manifest([DIAR_COMMON_PATH]))
    G_end = git_state()
    hash_ok = H_end == H_start and sorted(H_end["bank"]) == sorted(str(p) for p in BANK.rglob("*") if p.is_file())
    (work / "hashes_end.json").write_text(json.dumps(dict(H_end, git=G_end), indent=1), encoding="utf-8")

    # ---------- who needs to review ----------
    warnings_now = []
    if base_needs:
        warnings_now.append("base cues warning")
    centroid_warning = cok is None or cok != cn
    if centroid_warning:
        warnings_now.append("centroids not verified against Pass D" if cok is None
                            else f"centroids reproduce only {cok}/{cn} Pass D rows")
    if alignment_warn:
        warnings_now.append("alignment ambiguity")
    skipped_ov = [o for o in ov_changes if o["retimed"] and not o["rescored"]]
    if skipped_ov:
        why = (ov_check or {}).get("skipped", "disabled" if a.overlap_rescore == "never" else "no result for some flags")
        warnings_now.append(f"overlap rescoring skipped for {plural(len(skipped_ov), 'flag')} ({why})")
    dropped_ov = [n for n in ov_notes if "flag dropped" in n]
    if dropped_ov:
        warnings_now.append(plural(len(dropped_ov), "dropped overlap flag"))
    if not base_ov_p.exists():
        warnings_now.append("missing base overlap file")

    guest_changed = []
    guest_total = 0
    guest_starts = {id(d): g for d, g in zip(guest_checks, guest_diag)}
    for d in details:
        if not guest_related(d, GUESTS, GW):
            continue
        guest_total += 1
        ch = guest_change_list(d, H0)
        if ch:
            g = guest_starts.get(id(d)) or dict(start=d["start"], segment=d["segment"], tag=d["current_tag"],
                                                hint=d["hint"], confidence=d["confidence"])
            ok = guest_agrees(d, H0, GUESTS, d["top_candidate"], d["hint"], d["confidence"])
            guest_changed.append(dict(g, previous_tags=[x["tag"] for x in d["previous"]], changes=ch,
                                      agrees=ok, triggers=not ok))
    guest_triggers = [g for g in guest_changed if g["triggers"]]

    reasons = []
    for items, one, many in (
            (disagree, "medium disagreement", "medium disagreements"),
            (promotions, "promotion", "promotions"),
            (demotions, "demotion", "demotions"),
            (flips, "flip", "flips")):
        if items:
            reasons.append(plural(len(items), one, many))
    n_retimed = sum(o["retimed"] for o in ov_changes)
    if n_retimed:
        reasons.append(plural(n_retimed, "retimed overlap flag"))
    if weak_flags:
        reasons.append(plural(len(weak_flags), "weak overlap flag"))
    if guest_triggers:
        reasons.append(plural(len(guest_triggers), "changed guest cue") + " at "
                       + " / ".join(g["start"] for g in guest_triggers[:4])
                       + (f" / {len(guest_triggers) - 4} more" if len(guest_triggers) > 4 else ""))
    reasons.extend(warnings_now)
    if not hash_ok:
        reasons.insert(0, "input, Pass D, bank or diar_common files changed during the run")

    ctx = dict(S=S, D=D, to=to, base_label=base_label, base_hints_p=base_hints_p, old=old, new=new, details=details,
               rows=rows, diff=diff_report, acts=acts, tiers=tiers, agree=agree, disagree=disagree,
               promotions=promotions, demotions=demotions, flips=flips, relabels=relabels, removed=removed,
               ov_changes=ov_changes, ov_notes=ov_notes, weak=weak_flags, ov_check=ov_check, guest_diag=guest_diag,
               GUESTS=GUESTS, GW=GW, cent_src=cent_src, cent_ok=(cok, cn), audio=audio, audio_check=audio_check,
               hash_ok=hash_ok, H_start=H_start, base_warn=base_warn, top_note=top_note, replay=replay is not None,
               base_has_top=base_has_top, base_needs=base_needs)
    outputs["notes"].write_text(write_notes(ctx), encoding="utf-8")
    strip = lambda d: {k: v for k, v in d.items() if k != "row"}
    (work / f"remap_{to}_detail.json").write_text(json.dumps([strip(d) for d in details], ensure_ascii=False, indent=1),
                                                 encoding="utf-8")
    if EMB:
        (work / f"reembed_{to}.json").write_text(json.dumps(EMB), encoding="utf-8")
    out_sha = {p.name: sha256(p) for p in outputs.values() if p.exists()}
    elapsed = round(time.time() - t_start, 1)
    summary = dict(tool=f"remap.py {TOOL_VERSION}", show=str(S), base=base_label, to=to, cues_base=len(old),
                   cues_new=len(new), diff=diff_report, actions=dict(acts),
                   reembedded_by_kind=dict(Counter(d["kind"] for d in need)),
                   tiers=dict(tiers), agree=len(agree), disagree=len(disagree),
                   disagreements=[line(d) for d in disagree], promotions=[line(d) for d in promotions],
                   demotions=[line(d) for d in demotions], flips=[line(d) for d in flips],
                   segment_relabels=[f"{d['start']} {d['previous'][0]['segment']} -> {d['segment']}" for d in relabels],
                   overlaps=ov_changes, overlap_notes=ov_notes, weak_overlaps=weak_flags,
                   overlap_rescore=None if ov_check is None else {k: v for k, v in ov_check.items() if k != "flags"},
                   guest_checks=guest_diag, removed_base_cues=[H0[i + 1][0] for i in removed],
                   centroids=dict(source=cent_src, passd_reproduced=cok, passd_scored=cn),
                   audio=None if audio is None else audio.describe(), audio_check=audio_check,
                   model_loaded=bool(audio is not None and audio.loaded_model),
                   hashes_ok=hash_ok, git_start=G_start, git_end=G_end, base_warnings=base_warn,
                   top_candidate_note=top_note, outputs=out_sha, out_dir=str(out_dir), elapsed_s=elapsed,
                   replay_embeddings=replay is not None, guest_cues_total=guest_total,
                    guest_changed=guest_changed, guest_trigger_count=len(guest_triggers),
                    base_cues_info_only=bool(base_warn and not base_needs),
                    alignment_warnings=alignment_warn, warnings=warnings_now,
                    needs_diarizer=bool(reasons), needs_diarizer_reasons=[" ".join(r.split()) for r in reasons])
    (work / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    (work / f"remap_{to}.log").write_text("\n".join(log + [json.dumps(dict(elapsed_s=elapsed, outputs=out_sha))]) + "\n",
                                         encoding="utf-8")
    print(short_summary(summary))
    if not hash_ok:
        print("STOP: input, Pass D, bank or diar_common files changed during the run; outputs are not trustworthy")
        print(verdict(summary["needs_diarizer_reasons"]))
        return 4
    print(verdict(summary["needs_diarizer_reasons"]))
    return 0


def line(d):
    prev = "; ".join(f"{x['hint']}/{x['confidence']}" for x in d["previous"]) or "-"
    return (f"{d['start']} tag={d['current_tag']} hint={d['hint']}/{d['confidence']} cos={d['cos']} margin={d['margin']} "
            f"top={d['top_candidate']} runner={d['runner_up']} prev={prev} [{d['kind']}] 「{d['ja_text']}」")


def short_summary(s):
    L = [f"remap {Path(s['show']).name}: {s['base']} -> {s['to']} ({s['cues_base']} -> {s['cues_new']} cues)"
         + (" [replayed embeddings]" if s["replay_embeddings"] else "")]
    L.append("diff: " + ", ".join(f"{k} {v}" for k, v in s["diff"].items()))
    L.append(f"actions: carried {s['actions'].get('carried', 0)}, re-embedded {s['actions'].get('reembedded', 0)}"
             + (" (" + ", ".join(f"{k} {v}" for k, v in s["reembedded_by_kind"].items()) + ")"
                if s["reembedded_by_kind"] else ""))
    L.append(f"tiers: medium {s['tiers'].get('medium', 0)}, unsure {s['tiers'].get('unsure', 0)}; "
             f"medium agree {s['agree']}, disagree {s['disagree']}")
    budget = 30 - 12
    for name in ("disagreements", "promotions", "demotions", "flips"):
        items = s[name]
        L.append(f"{name} ({len(items)}):" + (" none" if not items else ""))
        show = items[:3] if len(items) <= 3 else items[:2]
        for x in show:
            L.append("  " + x)
        if len(items) > len(show):
            L.append(f"  ... {len(items) - len(show)} more in remap_{s['to']}_work/summary.json")
    och = [o for o in s["overlaps"] if o["changes"]]
    L.append(f"overlaps: {len(s['overlaps'])} flags, {len(och)} changed, {sum(o['retimed'] for o in s['overlaps'])} "
             f"retimed, weak {len(s['weak_overlaps'])}"
             + (": " + ", ".join(s["weak_overlaps"]) if s["weak_overlaps"] else ""))
    for n in s["overlap_notes"][:2]:
        L.append("  " + n)
    gc = s["guest_changed"]
    n_guest_triggers = sum(g["triggers"] for g in gc)
    # Keep the existing short list, but make sure a triggering cue is not hidden behind agreeing ones.
    shown = gc[:4]
    hidden_triggers = [g for g in gc[4:] if g["triggers"]]
    if hidden_triggers and not any(g["triggers"] for g in shown):
        shown = gc[:3] + hidden_triggers[:1]
    L.append(f"guest cues: {s['guest_cues_total']} total, {len(gc)} changed, {n_guest_triggers} triggering:"
             + (" " + ", ".join(f"{g['start']} {g['segment']} tag={g['tag']} hint={g['hint']}/{g['confidence']}"
                                + (" (agrees)" if g["agrees"] else "")
                                for g in shown) if gc else " none")
             + (f" ... {len(gc) - 4} more in remap_{s['to']}_work/summary.json" if len(gc) > 4 else ""))
    if s["segment_relabels"]:
        L.append(f"segment relabels: {len(s['segment_relabels'])}: " + ", ".join(s["segment_relabels"][:4])
                 + (" ..." if len(s["segment_relabels"]) > 4 else ""))
    for w in s["base_warnings"]:
        if s.get("base_cues_info_only"):
            L.append("info: " + w + " (changed tags match top_candidate; does not need Diarizer)")
        else:
            L.append("note: " + w)
    for w in s["alignment_warnings"]:
        L.append("note: alignment ambiguity " + w)
    for w in s["warnings"]:
        if w.startswith("overlap rescoring skipped"):
            L.append("note: " + w)
    if s["top_candidate_note"]:
        L.append("note: " + s["top_candidate_note"])
    L.append(f"audio: {s['audio'] or 'not loaded'}; model loaded: {s['model_loaded']}; centroids: "
             f"{s['centroids']['source']} (Pass D reproduced {s['centroids']['passd_reproduced']}/"
             f"{s['centroids']['passd_scored']})")
    L.append(f"hashes start==end: {s['hashes_ok']}; elapsed {s['elapsed_s']} s")
    L.append("outputs: " + ", ".join(f"{k} {v[:12]}" for k, v in s["outputs"].items()) + f" -> {s['out_dir']}")
    if len(L) > 30:
        L = L[:29] + [f"... {len(L) - 29} more lines; see summary.json"]
    return "\n".join(L)


def rescore_overlaps(S, D, to, base_label, details, rows, targets, audio, work, log, H0):
    """Localized E17 rescoring of retimed flags, same method as the 261228/261229 check_overlaps scripts.
    Runs in .venv_osd (pyannote)."""
    flags_p = D / "overlap_flags.tsv"
    if not flags_p.exists() or not OSD_PY.exists():
        log.append("overlap rescore skipped: overlap_flags.tsv or .venv_osd missing")
        return dict(skipped="overlap_flags.tsv or .venv_osd missing", flags={})
    if audio is None or not audio.pieces:
        audio = AudioSource(S, "auto", None)
    if not audio.pieces:
        return dict(skipped="no audio for overlap rescoring", flags={})
    pre_p = S / "versions" / "v01_pre_diar_cues.json"
    if not pre_p.exists():
        return dict(skipped="pre-diar cues not found", flags={})
    job = dict(show=str(S), to=to, base=base_label, work=str(work),
               pieces=[dict(path=str(p["path"]), offset=p["offset"], whole=(audio.kind in ("original.wav", "wav")))
                       for p in audio.pieces],
               targets=[dict(key=t["r"][0] + "|" + t["r"][1], j=t["j"], old_idx=t["i"]) for t in targets],
               details=[dict(j=d["idx"], old_idx=d["old_idx"], start=t2s(d["start"]), end=t2s(d["end"]))
                        for d in details],
               base_rows=[[t2s(h[0]), t2s(h[1])] for h in H0[1:]],
               pre_cues=str(pre_p), flags=str(flags_p))
    jp = work / f"overlap_job_{to}.json"
    jp.write_text(json.dumps(job), encoding="utf-8")
    try:
        r = subprocess.run([str(OSD_PY), str(HERE / "overlap_rescore.py"), str(jp)], capture_output=True, text=True,
                           timeout=1800)
    except Exception as e:
        return dict(skipped=f"overlap rescore failed: {e}", flags={})
    (work / f"overlap_rescore_{to}.log").write_text(r.stdout + "\n" + r.stderr, encoding="utf-8")
    outp = work / f"overlap_check_{to}.json"
    if r.returncode != 0 or not outp.exists():
        log.append("overlap rescore failed: " + r.stderr[-500:])
        return dict(skipped="overlap rescore failed; see log", flags={})
    return json.loads(outp.read_text())


# ---------------------------------------------------------------- notes
def write_notes(c):
    to, base = c["to"], c["base_label"]
    rows, details = c["rows"], c["details"]
    B = chr(96)

    def f(x):
        return "" if x in ("", None) else f"{float(x):.3f}"

    def table(headers, data):
        if not data:
            return ["None.", ""]
        return ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|",
                *["| " + " | ".join(str(v).replace("|", "/").replace("\n", " ") for v in row) + " |" for row in data],
                ""]

    def prevstr(d):
        return "; ".join(f'{x["hint"]} ({f(x["cos"])} / {f(x["margin"])})' for x in d["previous"]) or "—"

    L = []
    p = lambda s="": L.append(s)
    p(f"# Speaker notes — {c['S'].name}, remap {base} → {to}")
    p()
    p(f"Generated by the fixed remap command (remap.py {TOOL_VERSION}). Base: {B}{c['base_hints_p'].name}{B}; target: "
      f"{B}versions/{to}.ass{B} and {B}versions/{to}_cues.json{B} ({len(rows)} cues). These are voice scores only; "
      "nobody has checked them by ear. No voice-bank changes and no commits.")
    p()
    p(f"{B}speaker_hints_{to}.tsv{B} and {B}speaker_hints_review_fullname_{to}.tsv{B} are byte-identical, 11 columns "
      f"with {B}top_candidate{B} last. {B}current_tag{B} is the {to} tag; {B}hint_name{B} comes only from the voice.")
    if c["top_note"]:
        p(f"Note: {c['top_note']}.")
    for w in c["base_warn"]:
        if c.get("base_needs", True):
            p(f"Note: {w}.")
        else:
            p(f"Info: {w}. Changed tags match top_candidate; does not need Diarizer.")
    p()
    t = c["tiers"]
    dis = c["disagree"]
    p(f"**{len(rows)} cues: {t.get('medium', 0)} medium, {t.get('unsure', 0)} unsure, 0 high.** Of the medium hints, "
      f"{len(c['agree'])} agree with {to} tags and {len(dis)} disagree "
      f"({sum(d['current_tag'] == 'Member' for d in dis)} tagged Member, "
      f"{sum(d['current_tag'] != 'Member' for d in dis)} tagged as another speaker).")
    p()
    d = c["diff"]
    p("## Cue differences")
    p()
    p(f"Matched by time and Japanese text against {B}{c['base_hints_p'].name}{B}: {d['timing_only']} timing only, "
      f"{d['japanese_only']} Japanese text only, {d['both']} timing and Japanese text, {d['tag_only']} tag only, "
      f"{d['added']} added, {d['removed']} removed, {d['merged']} merged, {d['resplit']} re-split. "
      f"The other {d['unchanged']} cues have the same time, Japanese text and tag.")
    p(f"Segment labels changed on {len(c['relabels'])} cue(s): "
      + (", ".join(f"{x['start']} {x['previous'][0]['segment']} → {x['segment']}" for x in c["relabels"]) or "none")
      + ".")
    p()
    p("## Method")
    p()
    cok, cn = c["cent_ok"]
    p(f"- Centroids: {c['cent_src']}" + (f"; they reproduce {cok} of {cn} scored Pass D rows." if cn else "."))
    gws = ", ".join(sorted(c["GW"])) or "none"
    p(f"- Guest segments (config guest_windows): {gws}. Guests {', '.join(c['GUESTS']) or 'none'} are candidates only "
      "there; elsewhere guest scores are diagnostic only.")
    acts = c["acts"]
    carried_unsure = sum(1 for x in details if x["action"] == "carried" and not x["prev_medium"] and x["previous"])
    p(f"- Carried {acts.get('carried', 0)} cues whose audio window did not change (unchanged, text-only, tag-only, "
      f"segment relabel within the same candidate pool, or reading-time end extension), including {carried_unsure} "
      "previously unsure cues. Carried rows keep their hint, confidence and scores.")
    src = "replayed saved embeddings" if c["replay"] else (c["audio"].describe() if c["audio"] else "no audio needed")
    p(f"- Re-embedded {acts.get('reembedded', 0)} cues from raw audio ({src}) with WeSpeaker ResNet293-LM: "
      "start-shifted, end-shortened, re-split, merged, added, and cues whose candidate pool changed. Previously "
      "unsure cues are re-embedded only when their window changed. No denoised audio was used.")
    if c["audio_check"] and c["audio_check"].get("n"):
        p(f"- Audio offsets checked by re-embedding {c['audio_check']['n']} Pass D cue(s): minimum cosine to the "
          f"Pass D embedding {c['audio_check']['min_cos']}.")
    p("- Previously medium cues whose start shifted or whose end was shortened keep the Pass D gate: cos ≥ 0.40, "
      "margin ≥ 0.05, duration ≥ 0.7 s. Previously unsure and added cues, and merged cues whose parts were not all "
      "medium for the same speaker, become medium only at cos ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s. "
      "In guest segments medium also needs cos ≥ 0.60.")
    p("- Crowd, Fan, All, Multiple and pure JA cheers remain unsure.")
    p()
    p("## Promotions, demotions and flips")
    p()
    CH = [f"{to} time", "Type", f"{to} tag", f"{base} hint (cos / margin)", f"{to} hint", "Cos", "Margin", "Runner-up",
          "JA"]
    for k, ttl in [("promoted", "Promotions"), ("demoted", "Demotions"), ("flipped", "Flips between medium speakers")]:
        p(f"### {ttl}")
        p()
        L.extend(table(CH, [[x["start"] + "–" + x["end"], x["kind"], x["current_tag"], prevstr(x), x["hint"],
                             f(x["cos"]), f(x["margin"]), x["runner_up"], "「" + x["ja_text"] + "」"]
                            for x in details if x["change"] == k]))
    p("### Non-person and pure-cheer cleanup")
    p()
    L.extend(table([f"{to} time", f"{to} tag", "Previous hint", "Reason"],
                   [[x["start"], x["current_tag"], x["cleaned"]["was_hint"], x["cleaned"]["reason"]]
                    for x in details if x["cleaned"]]))
    p(f"All {sum(r[3] in NONPERSON for r in rows)} cues tagged Crowd, Fan, All or Multiple and all "
      f"{sum(is_pure_cheer(r[4]) for r in rows)} pure JA cheer cues are unsure.")
    p()
    VH = [f"{to} time", f"{to} tag", "Hint", "Confidence", "Top candidate", "Cos", "Margin", "Runner-up", "JA"]

    def view(x):
        return [x["start"] + "–" + x["end"], x["current_tag"], x["hint"], x["confidence"], x["top_candidate"],
                f(x["cos"]), f(x["margin"]), x["runner_up"], "「" + x["ja_text"] + "」"]

    p(f"## Medium disagreements with {to}")
    p()
    L.extend(table(VH, [view(x) for x in dis]))
    p("## Text, tag and timing changes")
    p()
    L.extend(table(["Type", f"{base} time", f"{to} time", f"{to} tag", f"{base} hint (cos / margin)", f"{to} hint",
                    "Top candidate", "Cos", "Margin", "Gate", "Change"],
                   [[x["kind"] if x["kind"] != "unchanged" else ("text" if x["ja_changed"] else "tag"),
                     "; ".join(y["start"] + "–" + y["end"] for y in x["previous"]) or "—",
                     x["start"] + "–" + x["end"], x["current_tag"], prevstr(x), x["hint"], x["top_candidate"],
                     f(x["cos"]), f(x["margin"]), x["gate"], x["change"]]
                    for x in details if x["kind"] != "unchanged" or x["ja_changed"] or x["tag_changed"]]))
    if c["guest_diag"]:
        p("## Guest-segment and guest-tag cues")
        p()
        L.extend(table(["Time", "Segment", "Tag", "Hint", "Confidence", "Pool", "Guest scores", "Main-cast top"],
                       [[g["start"], g["segment"], g["tag"], g["hint"], g["confidence"], g["pool"],
                         "; ".join(f"{k} {f(v)}" for k, v in g["guest_scores"].items()) or "n/a",
                         "; ".join(f"{n} {f(v)}" for n, v in g["cast_top"]) or "n/a"] for g in c["guest_diag"]]))
    p("## Overlaps")
    p()
    och = [o for o in c["ov_changes"] if o["changes"]]
    p(f"{B}possible_overlaps_{to}.tsv{B} keeps the existing flags in the 18-column layout; no flags were reselected. "
      f"main_speaker is the {to} tag and main_confidence is the voice-hint confidence. second_voice is ? on every "
      "row, and every change_time lies inside its cue.")
    p()
    for n in c["ov_notes"]:
        p("- " + n)
    if c["ov_notes"]:
        p()
    L.extend(table([f"{base} cue", f"{to} cue", "Type", "Main speaker", "Rank conf before → after", "Changed columns"],
                   [[o["old"], o["new"], o["kind"], o["main"], f"{o['old_conf']} → {o['conf']}", ", ".join(o["changes"])]
                    for o in och]))
    retimed = [o for o in c["ov_changes"] if o["retimed"]]
    if retimed:
        if c["ov_check"] and c["ov_check"].get("flags"):
            p(f"E17 was recomputed on the changed windows of {len(c['ov_check']['flags'])} flagged cue(s) and ranked "
              "against the saved scores. " + ("Weak flags: " + ", ".join(c["weak"]) + ". Weak flags are kept because "
                                              "the remap updates existing flags rather than reselecting them."
                                              if c["weak"] else "No changed overlap flag fell out of the top ranks."))
            for k, chk in c["ov_check"]["flags"].items():
                p(f"- {k} → {chk['start']}–{chk['end']}: recomputed E17 rank {chk['fused_rank_pct']:.1f}% (position "
                  f"{chk['position']} of {chk['n']}), overlap integral {chk['ov_int']:.3f} s.")
        else:
            why = (c["ov_check"] or {}).get("skipped", "disabled")
            p(f"{len(retimed)} overlap flag(s) changed their audio window, but overlap scores were not recomputed "
              f"({why}).")
    else:
        p("No overlap flag changed its audio window.")
    p()
    p("## By segment")
    p()
    L.extend(table(["Segment", "Cues", "Medium", "Unsure"],
                   [[s, sum(r[2] == s for r in rows), sum(r[2] == s and r[6] == "medium" for r in rows),
                     sum(r[2] == s and r[6] == "unsure" for r in rows)] for s in dict.fromkeys(r[2] for r in rows)]))
    p("## Input integrity")
    p()
    hs = c["H_start"]
    p(f"Start and end SHA-256 values {'match' if c['hash_ok'] else 'DO NOT MATCH'} for {len(hs['inputs'])} input "
      f"files, {len(hs['passd'])} Pass D files and {len(hs['bank'])} voice-bank files. Manifests are in "
      f"{B}remap_{to}_work/{B}.")
    p()
    p(B * 3)
    for k, v in hs["inputs"].items():
        p(f"{v}  {k}")
    p(B * 3)
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
