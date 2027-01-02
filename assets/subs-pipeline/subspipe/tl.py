"""tl-pack / tl-apply: translation batches in and out (Pass E), replacing per-show phase2 scripts.

  subs tl-pack  --ver v01 [--cues FILE] [--hints FILE] [--seg SEG] [--batch 40] [--force]
  subs tl-apply --ver v01 [--force]

tl-pack reads the pre-translation cues (default: phase2/<ver>_hinted_cues.json, else
versions/<ver>_hinted_cues.json; if neither exists, versions/<ver>_pre_diar_cues.json with the Pass D
Diarizer hints applied by `subs hints` rules into tl/<ver>_hinted_cues.json). It writes story-beat
batches per segment under tl/<ver>/: <seg>_<nn>.tsv with columns
  key  start  speaker  ja  prev_ja  en  note
key = cue_id (else the global index). Fill EN; to change a speaker write the new full name in note as
"speaker=<Full Name>" (validated against the cast). To leave a line unsubtitled on purpose write
"SKIP:<reason>" in EN (chant, greeting, ...). Each batch has a glossary slice <seg>_<nn>_glossary.tsv
(glossary-view selection on the batch text, matched entries only). tl/<ver>/manifest.json records the
source cues and sha256.

tl-apply checks every batch (keys and count match the manifest, no blank EN unless SKIP:<reason>,
no glossary reject/avoid form on EN, JA-anchored like check_cues) and lists locked-term misses as
warnings (spoken name forms and partial catchphrases legitimately differ). It then writes
versions/<ver>_translated_cues.json + stitched_<ver>_translated.json (Phase 2 output; Phase 3 assembles
from it), and en_maps/<seg>.tsv + edits.json when they reproduce those cues exactly (checked by
replaying the build stitch). SKIP rows are dropped and listed in tl/<ver>/skipped.tsv.
"""
from __future__ import annotations
import argparse, csv, hashlib, importlib.util, json, re, sys
from collections import Counter
from pathlib import Path
from .common import Show, fmt, DEFAULT_STOCK, script
from . import viewdata as V
from . import glossary_view as GV
from .build import RIT

SKIP = re.compile(r"^SKIP:(\S.*)$")
NOTE_SPK = re.compile(r"(?:^|;)\s*speaker\s*=\s*([^;]+)")
NOTE_JA = re.compile(r"(?:^|;)\s*ja\s*=\s*([^;]+)")   # corrected Japanese, when the JA itself was fixed while translating
COLS = ["key", "start", "speaker", "ja", "prev_ja", "en", "note"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def key_of(c, i):
    return str(c["cue_id"]) if c.get("cue_id") not in (None, "") else str(i)


def clean(s):
    return re.sub(r"[\t\r\n]+", " ", str(s or "")).strip()


def cast_of(sh):
    return set(V.cast_names(sh)) | {"Member", "Crowd", "Unknown"}


def glossary_path(sh):
    from .common import GLOSSARY
    gp = Path(sh.cfg.get("glossary") or GLOSSARY)
    return gp if gp.is_absolute() or gp.exists() else sh.w / gp


def source_cues(sh, ver, cues=None, hints=None):
    """Return (path, data, description). Applies Pass D hints when only pre-Diarizer cues exist."""
    W = sh.w
    if cues:
        p = V.resolve(sh, cues)
        return p, json.loads(p.read_text(encoding="utf-8-sig")), "explicit"
    for p in (W / "phase2" / f"{ver}_hinted_cues.json", W / "versions" / f"{ver}_hinted_cues.json",
              W / "tl" / f"{ver}_hinted_cues.json"):
        if p.exists():
            return p, json.loads(p.read_text(encoding="utf-8-sig")), "hinted"
    pre = W / "versions" / f"{ver}_pre_diar_cues.json"
    if not pre.exists():
        raise SystemExit(f"no pre-translation cues: {pre} (or a hinted copy) not found")
    hp = Path(hints) if hints else W / "diarization" / "speaker_hints.tsv"
    if not hp.exists():
        return pre, json.loads(pre.read_text(encoding="utf-8-sig")), "pre_diar (no Diarizer hints found; speakers as is)"
    from . import hints as H
    out = W / "tl" / f"{ver}_hinted_cues.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    H.main(["--workdir", str(W), "--cues", str(pre), "--hints", str(hp), "-o", str(out), "--tag", f"{ver}_tl"])
    return out, json.loads(out.read_text(encoding="utf-8-sig")), f"pre_diar + hints {hp.name}"


def batches_of(C, size, only=None):
    """Consecutive runs per segment, split into <= size lines (balanced when a segment is split)."""
    runs, cur = [], None
    for i, c in enumerate(C):
        seg = c.get("seg") or "show"
        if cur is None or cur[0] != seg:
            cur = (seg, []); runs.append(cur)
        cur[1].append(i)
    out = []
    for seg, idx in runs:
        if only and seg not in only:
            continue
        n = max(1, -(-len(idx) // size)); step = -(-len(idx) // n)
        for b in range(n):
            out.append((seg, b + 1, idx[b * step:(b + 1) * step]))
    return out


def pack(argv):
    ap = argparse.ArgumentParser(prog="subs tl-pack", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ver", required=True); ap.add_argument("--workdir", default=".")
    ap.add_argument("--cues", help="pre-translation cues JSON (default: hinted, else pre_diar + hints)")
    ap.add_argument("--hints", help="Diarizer hints TSV when hints must be applied (default diarization/speaker_hints.tsv)")
    ap.add_argument("--seg", action="append", help="only this segment (repeatable)")
    ap.add_argument("--batch", type=int, default=40, help="max lines per batch (default 40)")
    ap.add_argument("--force", action="store_true", help="rewrite existing batches (loses filled EN)")
    a = ap.parse_args(argv)
    sh = V.ReadShow(a.workdir); W = sh.w
    src, S, how = source_cues(sh, a.ver, a.cues, a.hints); C = S["cues"]
    D = W / "tl" / a.ver; man_p = D / "manifest.json"
    if man_p.exists() and not a.force:
        raise SystemExit(f"{man_p} exists; use --force to repack (filled EN would be lost)")
    D.mkdir(parents=True, exist_ok=True)
    entries = V.glossary_entries(glossary_path(sh)); cast = V.cast_names(sh)
    man = dict(ver=a.ver, source=str(src), source_sha256=sha(src), source_kind=how, cues=len(C), batches=[])
    total_g = 0
    for seg, b, idx in batches_of(C, a.batch, set(a.seg) if a.seg else None):
        name = f"{seg}_{b:02d}"
        rows = ["\t".join(COLS)]
        for i in idx:
            c = C[i]
            prev = C[i - 1]["text_ja"] if i else ""
            rows.append("\t".join([key_of(c, i), fmt(c["start"]), clean(c.get("speaker") or c.get("name") or "Member"),
                                   clean(c.get("text_ja")), clean(prev), "", ""]))
        (D / f"{name}.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
        texts = [C[i].get("text_ja") or "" for i in idx]
        sel = [(e, w) for e, w in GV.select(entries, cast, texts) if w != "cast"]
        g = ["id\ttype\tlock\tmatch\tja\ten\tdetails"] + [GV.render(e, w) for e, w in sel]
        (D / f"{name}_glossary.tsv").write_text("\n".join(g) + "\n", encoding="utf-8")
        total_g += len(sel)
        man["batches"].append(dict(file=f"{name}.tsv", seg=seg, keys=[key_of(C[i], i) for i in idx]))
    if a.seg and man_p.exists():
        old = json.loads(man_p.read_text())
        keep = [b for b in old["batches"] if b["seg"] not in set(a.seg)]
        man["batches"] = sorted(keep + man["batches"], key=lambda b: b["file"])
    man_p.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len(b["keys"]) for b in man["batches"])
    print(f"tl-pack {a.ver}: {n} lines from {src.name} ({how}; sha {sha(src)[:12]}) -> {len(man['batches'])} batches in {D}")
    for b in man["batches"]:
        print(f"  {b['file']}: {len(b['keys'])} lines")
    print(f"glossary slices: {total_g} matched entries total | fill EN, then: subs tl-apply --ver {a.ver}")


def read_batch(p):
    rows = []
    with open(p, encoding="utf-8-sig", newline="") as f:
        rd = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        hdr = next(rd, [])
        if hdr[:6] != COLS[:6]:
            raise SystemExit(f"{p}: unexpected header {hdr}")
        for ln in rd:
            if not ln or not any(x.strip() for x in ln):
                continue
            ln += [""] * (len(COLS) - len(ln))
            rows.append(dict(zip(COLS, ln)))
    return rows


def check_cues_mod():
    p = script("check_cues.py")
    spec = importlib.util.spec_from_file_location("check_cues", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def locked_warnings(entries, ja, en):
    out = []
    m = GV.Matcher([ja])
    for e in entries:
        if not e.get("locked") or e.get("type") in ("lookalike-trap", "warning"):
            continue
        terms = [t for t in V.aslist(e.get("ja")) + V.aslist(e.get("catch_ja")) if t]
        if not any(m.has(t) for t in terms):
            continue
        forms = []
        for f in [e.get("en") or "", e.get("en_full") or ""] + V.aslist(e.get("en_alt")) + V.aslist(e.get("catch_en")):
            for p in re.split(r"\s*/\s*|\s+—\s+|\(|\)|,", f):
                p = p.strip(" .!\"'")
                if len(p) >= 2:
                    forms.append(p)
            if e.get("type") == "member" and f:
                forms += [w for w in re.split(r"\s+", f) if len(w) >= 3]   # surname / given name as spoken
        if forms and not any(p.lower() in en.lower() for p in forms):
            out.append(e.get("id"))
    return out



# ---------------------------------------------------------------- key drift
def _nja(s):
    return re.sub(r"[\s、。，．,.!?！？…・「」『』\"'~〜ー\-]+", "", str(s or ""))


def _nsec(s):
    try:
        return V.seconds(str(s).strip())
    except Exception:
        return None


def check_drift(batches, rows_by_file, C, by_key):
    """Detect rows whose key no longer identifies their cue (deleted rows with renumbered keys, shifted keys,
    edited keys). Returns (realign, problems, notes).
    realign: {(file, row_index): true_key} for rows safely re-identified by JA (+ start / key as tie-breakers).
    Rows are never moved by position, so a missing line cannot shift later lines."""
    realign, problems, notes = {}, [], []
    ja_index = {}
    for i, c in enumerate(C):
        ja_index.setdefault(_nja(c.get("text_ja")), []).append(key_of(c, i))
    starts = {key_of(c, i): c["start"] for i, c in enumerate(C)}
    jas = {key_of(c, i): _nja(c.get("text_ja")) for i, c in enumerate(C)}
    for b in batches:
        rows = rows_by_file.get(b["file"])
        if rows is None:
            continue
        bad = []
        for ri, r in enumerate(rows):
            k = r["key"]
            if k in by_key and r.get("ja", "").strip() and _nja(r["ja"]) != jas[k]:
                bad.append(ri)
            elif k in by_key and r.get("start", "").strip() and _nsec(r["start"]) is not None \
                    and abs(_nsec(r["start"]) - starts[k]) > 0.05:
                bad.append(ri)   # same JA as its key but a different start: repeated line, shifted
        if not bad:
            continue
        # rows that still match their key anchor the others
        anchor = {ri: r["key"] for ri, r in enumerate(rows) if ri not in bad and r["key"] in by_key}
        taken = set(anchor.values())
        pending = {}
        for ri in bad:
            r = rows[ri]
            cands = list(ja_index.get(_nja(r["ja"]), []))
            st = _nsec(r.get("start"))
            if len(cands) > 1 and st is not None:
                close = [k for k in cands if abs(starts[k] - st) <= 0.05]
                if close:
                    cands = close
            if len(cands) > 1 and st is None and r["key"] in cands:
                cands = [r["key"]]
            pending[ri] = cands
        # neighbour consistency: prefer candidates that keep file order with anchored rows
        order = [key_of(c, i) for i, c in enumerate(C)]
        pos = {k: i for i, k in enumerate(order)}
        changed = True
        while changed:
            changed = False
            known = dict(anchor); known.update({ri: c[0] for ri, c in pending.items() if len(c) == 1})
            for ri, cands in pending.items():
                if len(cands) <= 1:
                    continue
                prev = [known[j] for j in sorted(known) if j < ri]
                nxt = [known[j] for j in sorted(known) if j > ri]
                lo = pos[prev[-1]] if prev else -1
                hi = pos[nxt[0]] if nxt else len(order)
                f = [k for k in cands if lo < pos[k] < hi]
                if len(f) == 1:
                    pending[ri] = f; changed = True
        moved = []
        for ri, cands in pending.items():
            r = rows[ri]
            if len(cands) == 1:
                realign[(b["file"], ri)] = cands[0]
                if cands[0] != r["key"]:
                    moved.append(f"row {ri + 2} key {r['key']} -> {cands[0]}")
            else:
                problems.append(f"{b['file']}: row {ri + 2} (key {r['key']}, start {r.get('start')}) JA {r['ja'][:30]!r} "
                                + (f"matches several cues {cands[:6]}; cannot realign safely" if cands else
                                   "matches no cue JA (JA edited? put corrections in note ja=)"))
        if moved:
            notes.append(f"{b['file']}: {len(bad)} row(s) carry a key that does not match their JA; "
                         f"realigned by JA: " + "; ".join(moved[:12]) + (" ..." if len(moved) > 12 else ""))
    return realign, problems, notes


def read_draft(p):
    """Draft rows: key, en[, note]  or  key, start, ja, en[, note]  (optional header)."""
    rows = []
    with open(p, encoding="utf-8-sig", newline="") as f:
        for ln in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if not ln or not any(x.strip() for x in ln):
                continue
            if ln[0].strip().lower() == "key":
                continue
            if len(ln) >= 4 and _nsec(ln[1]) is not None:
                rows.append(dict(key=ln[0].strip(), start=ln[1], ja=ln[2], en=ln[3], note=ln[4] if len(ln) > 4 else ""))
            else:
                rows.append(dict(key=ln[0].strip(), start="", ja="", en=ln[1] if len(ln) > 1 else "",
                                 note=ln[2] if len(ln) > 2 else ""))
    return rows


def draft_fill(drafts, batches, D, C, by_key):
    """Map separate translation drafts (key, en) onto the packed batches, in memory.
    Returns (rows_by_file, problems, notes). Missing keys are reported exactly; nothing is shifted."""
    problems, notes = [], []
    rows_by_file = {}
    for b in batches:
        p = D / b["file"]
        rows_by_file[b["file"]] = read_batch(p) if p.exists() else None
    order = [k for b in batches for k in b["keys"]]
    jas = {key_of(c, i): _nja(c.get("text_ja")) for i, c in enumerate(C)}
    where = {k: (b["file"], j) for b in batches for j, k in enumerate(b["keys"])}
    drows = []
    for p in drafts:
        drows += [dict(r, file=Path(p).name) for r in read_draft(p)]
    assigned, unknown, dup = {}, [], []
    has_ja = any(r["ja"].strip() for r in drows)
    if has_ja:
        fake = {"file": "draft", "keys": order}
        rl, probs, nt = check_drift([fake], {"draft": drows}, C, by_key)
        problems += [x.replace("draft:", "draft:", 1) for x in probs]
        for ri, r in enumerate(drows):
            k = rl.get(("draft", ri), r["key"])
            if k not in by_key:
                unknown.append(r["key"]); continue
            if k in assigned:
                dup.append(k); continue
            assigned[k] = r
    else:
        for r in drows:
            k = r["key"]
            if k not in by_key:
                unknown.append(k); continue
            if k in assigned:
                dup.append(k); continue
            assigned[k] = r
        missing = [k for k in order if k not in assigned]
        if missing and not unknown:
            present = [k for k in order if k in assigned]
            numeric = all(k.isdigit() for k in order)
            consecutive = numeric and [int(k) for k in present] == list(range(int(order[0]), int(order[0]) + len(present)))
            if consecutive and len(drows) == len(present):
                # Keys run on without a gap, so the omitted lines were renumbered away: the absent key
                # numbers are only the tail and are NOT the missing lines.
                problems.append(f"draft: {len(present)} rows for {len(order)} keys, and the draft keys run consecutively, "
                                "so lines were omitted and later keys renumbered (shifted). The missing lines cannot be "
                                "identified from keys alone; nothing was applied. Re-export the draft with start and ja "
                                "columns (key, start, ja, en[, note]) so rows are matched by JA, or fill the batch files.")
            else:
                problems.append(f"draft: {len(missing)} key(s) have no draft row: {', '.join(missing)}. "
                                "Translate only these keys and add them with their own key (never renumber).")
    if unknown:
        problems.append(f"draft: unknown keys {', '.join(unknown[:20])}")
    if dup:
        problems.append(f"draft: duplicate keys {', '.join(sorted(set(dup))[:20])}")
    if not problems:
        miss = [k for k in order if k not in assigned]
        if miss:
            problems.append(f"draft: {len(miss)} key(s) have no draft row: {', '.join(miss)}")
    for k, r in assigned.items():
        bf, j = where[k]
        rows = rows_by_file.get(bf)
        if rows is None or j >= len(rows):
            problems.append(f"{bf}: cannot place draft key {k}"); continue
        rows[j]["en"] = r["en"]
        if r.get("note"):
            rows[j]["note"] = r["note"]
    notes.append(f"draft: {len(assigned)} of {len(order)} keys mapped" + (" (by JA where keys drifted)" if has_ja else ""))
    return rows_by_file, problems, notes


def apply(argv):
    ap = argparse.ArgumentParser(prog="subs tl-apply", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ver", required=True); ap.add_argument("--workdir", default=".")
    ap.add_argument("--force", action="store_true", help="overwrite existing translated cues / en_maps / edits.json")
    ap.add_argument("--draft", nargs="+", help="separate translation draft TSV(s): key, en[, note] or key, start, ja, en[, note]; "
                    "mapped onto the packed batches in memory (batches are not rewritten)")
    ap.add_argument("--realign", action="store_true", help="accept rows whose key does not match their JA when the JA "
                    "(+ start) identifies exactly one cue; without it such drift is reported and refused")
    a = ap.parse_args(argv)
    sh = V.ReadShow(a.workdir); W = sh.w
    D = W / "tl" / a.ver; man_p = D / "manifest.json"
    if not man_p.exists():
        raise SystemExit(f"{man_p} not found; run subs tl-pack --ver {a.ver} first")
    man = json.loads(man_p.read_text())
    src = Path(man["source"])
    if sha(src) != man["source_sha256"]:
        raise SystemExit(f"source cues changed since tl-pack: {src}; repack")
    S = json.loads(src.read_text(encoding="utf-8-sig")); C = S["cues"]
    by_key = {key_of(c, i): i for i, c in enumerate(C)}
    errs, filled, ja_fix, cast = [], {}, {}, cast_of(sh)
    drift_notes = []
    rows_by_file = {}
    if a.draft:
        rows_by_file, dp, dn = draft_fill(a.draft, man["batches"], D, C, by_key)
        drift_notes += dn
        if dp:
            print(f"tl-apply {a.ver}: REFUSED, draft key drift, {len(dp)} problem(s)"); [print("  " + e) for e in dp[:40]]
            [print("  " + n) for n in dn]
            sys.exit(1)
    else:
        for b in man["batches"]:
            p = D / b["file"]
            rows_by_file[b["file"]] = read_batch(p) if p.exists() else None
    realign, dprobs, dn = check_drift(man["batches"], rows_by_file, C, by_key)
    drift_notes += dn
    if dprobs or (realign and not a.realign):
        print(f"tl-apply {a.ver}: REFUSED, key drift in {len(realign) + len(dprobs)} row(s)")
        if realign and not dprobs:
            owner = {k for b in man["batches"] for k in b["keys"]}
            have = set()
            for bf, rows in rows_by_file.items():
                for ri, r in enumerate(rows or []):
                    have.add(realign.get((bf, ri), r["key"]))
            lost = [k for b in man["batches"] for k in b["keys"] if k not in have]
            if lost:
                print(f"  keys with no row after realignment ({len(lost)}): {', '.join(lost)}; re-translate only these and add them with their own key")
        [print("  " + n) for n in dn]
        [print("  " + e) for e in dprobs[:40]]
        if realign and not a.realign:
            print("  every drifted row can be matched to exactly one cue by its JA; rerun with --realign to apply that mapping")
        sys.exit(1)
    if realign:
        for (bf, ri), k in realign.items():
            rows_by_file[bf][ri] = dict(rows_by_file[bf][ri], key=k)
        # rows may have slid across batch files: put every row back into the batch that owns its key
        owner = {k: b["file"] for b in man["batches"] for k in b["keys"]}
        pool = [r for b in man["batches"] if rows_by_file.get(b["file"]) is not None for r in rows_by_file[b["file"]]]
        regrouped = {b["file"]: [] for b in man["batches"] if rows_by_file.get(b["file"]) is not None}
        stray = []
        for r in pool:
            bf = owner.get(r["key"])
            if bf in regrouped:
                regrouped[bf].append(r)
            else:
                stray.append(r["key"])
        if stray:
            print(f"tl-apply {a.ver}: REFUSED, rows with unknown keys after realign: {', '.join(stray[:20])}")
            sys.exit(1)
        rank = {k: i for i, k in enumerate(k for b in man["batches"] for k in b["keys"])}
        for bf in regrouped:
            regrouped[bf].sort(key=lambda r: rank[r["key"]])
        rows_by_file.update(regrouped)
        drift_notes.append("realigned rows regrouped into their packed batches (in memory; batch files unchanged)")
    for b in man["batches"]:
        p = D / b["file"]
        rows = rows_by_file.get(b["file"])
        if rows is None:
            errs.append(f"{b['file']}: missing"); continue
        keys = [r["key"] for r in rows]
        if keys != b["keys"]:
            miss = [k for k in b["keys"] if k not in keys]; extra = [k for k in keys if k not in b["keys"]]
            errs.append(f"{b['file']}: keys differ (rows {len(keys)} vs {len(b['keys'])}; missing {len(miss)}: {', '.join(miss) or '-'}; "
                        f"extra {len(extra)}: {', '.join(extra) or '-'}"
                        + ("; order changed" if not miss and not extra else "") + ")"
                        + ("; re-translate only the missing keys and add them with their own key (never renumber)" if miss else ""))
        for r in rows:
            k = r["key"]
            if k not in by_key:
                continue
            if k in filled:
                errs.append(f"{b['file']}: duplicate key {k}"); continue
            en = r["en"].strip()
            if not en:
                errs.append(f"{b['file']}: key {k} ({r['start']}) blank EN"); continue
            spk = None
            mj = NOTE_JA.search(r.get("note") or "")
            if mj and by_key[k] < len(C):
                ja_fix[k] = mj.group(1).strip()
            m = NOTE_SPK.search(r.get("note") or "")
            if m:
                spk = m.group(1).strip()
                if spk not in cast:
                    errs.append(f"{b['file']}: key {k} speaker {spk!r} not in cast (+ Member/Crowd/Unknown)")
            filled[k] = (en, spk, b["file"])
    unbatched = [key_of(c, i) for i, c in enumerate(C) if key_of(c, i) not in {k for b in man["batches"] for k in b["keys"]}]
    if unbatched:
        errs.append(f"{len(unbatched)} cues were not packed (partial --seg pack?): {unbatched[:5]}")
    if errs:
        print(f"tl-apply {a.ver}: REFUSED, {len(errs)} problem(s)"); [print("  " + e) for e in errs[:40]]
        sys.exit(1)

    entries = V.glossary_entries(glossary_path(sh))
    cc = check_cues_mod()
    stock = sh.stock_re(); dstock = re.compile(DEFAULT_STOCK, re.I)
    out, skipped, changed_spk, changed_ja, warns = [], [], [], [], []
    for i, c in enumerate(C):
        k = key_of(c, i); en, spk, bf = filled[k]
        x = dict(c)
        ms = SKIP.match(en)
        if ms:
            skipped.append((k, fmt(c["start"]), ms.group(1).strip(), c.get("text_ja", ""))); continue
        if re.search(r"TODO|\[WIP\]|\bDROP\b", en):
            errs.append(f"{bf}: key {k} placeholder EN {en!r}")
        if spk and spk != (c.get("speaker") or c.get("name")):
            changed_spk.append((fmt(c["start"]), c.get("speaker"), spk))
            x["speaker"] = x["name"] = spk
        if k in ja_fix and ja_fix[k] != c.get("text_ja"):
            changed_ja.append((fmt(c["start"]), c.get("text_ja"), ja_fix[k])); x["text_ja"] = ja_fix[k]
        x["text"] = x["en"] = x["text_en"] = en
        if en.lower() in RIT or stock.match(en) or dstock.match(en):
            x["ritual_ok"] = True
        out.append(x)
    for j in range(1, len(out)):
        norm = lambda s: re.sub(r"[\W_]+", "", s)
        if out[j]["en"].lower() == out[j - 1]["en"].lower() and (
                norm(out[j]["text_ja"]) == norm(out[j - 1]["text_ja"]) or out[j]["en"] in ("Thank you very much!", "Kokoha!")):
            out[j]["ritual_ok"] = out[j - 1]["ritual_ok"] = True
    rej = cc.glossary_reject_hits([dict(x, text_ja=x.get("text_ja", "")) for x in out], entries)
    for x in out:
        for eid in locked_warnings(entries, x.get("text_ja", ""), x["en"]):
            warns.append((fmt(x["start"]), eid, x["en"][:50]))
    if errs:
        print(f"tl-apply {a.ver}: REFUSED, {len(errs)} problem(s)"); [print("  " + e) for e in errs[:40]]
        sys.exit(1)
    if rej:
        print(f"tl-apply {a.ver}: REFUSED, {len(rej)} glossary reject/avoid hit(s) on EN")
        for h in rej[:20]:
            print("  REJECT", h)
        sys.exit(1)

    vt = W / "versions" / f"{a.ver}_translated_cues.json"; st = W / f"stitched_{a.ver}_translated.json"
    if (vt.exists() or st.exists()) and not a.force:
        raise SystemExit(f"{vt.name} exists; use --force to overwrite")
    relabel_segments(sh, out)
    T = dict(S); T["cues"] = out; T["version"] = f"{a.ver}_translated"
    for p in (vt, st):
        p.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    if skipped:
        (D / "skipped.tsv").write_text("key\tstart\treason\tja\n" + "".join("\t".join(map(clean, s)) + "\n" for s in skipped), encoding="utf-8")
    em = write_en_maps(sh, a.ver, S, out, skipped, a.force)
    for n in drift_notes:
        print("  " + n)
    print(f"tl-apply {a.ver}: {len(out)} translated, {len(skipped)} skipped, {len(changed_spk)} speaker changes, "
          f"{len(changed_ja)} JA corrections from notes")
    for s_ in changed_ja:
        print("  ja", *s_)
    for s in changed_spk:
        print("  speaker", *s)
    print(f"  -> {vt} (sha {sha(vt)[:12]}), {st.name}")
    print("  en_maps/edits.json:", em)
    print(f"  locked-term warnings: {len(warns)} (review; spoken forms may legitimately differ)")
    for w in warns[:15]:
        print("   ", *w)
    print(f"  next: assemble from {vt.name} (Phase 3) or subs build {a.ver}")


def relabel_segments(sh, out):
    """A cue whose seg label is not in the current segment map (e.g. 'insert', or a segment renamed
    after review) gets the segment whose window contains its start, as Phase 2 did by hand."""
    try:
        segs = sh.segments
    except Exception:
        return
    names = {n for n, _, _ in segs}
    for x in out:
        if x.get("seg") in names:
            continue
        m = [n for n, a, b in segs if a <= x["start"] < b]
        if len(m) == 1:
            x["seg"] = m[0]


def build_stitch(sh, segs):
    """Replay the subs build stitch (en_maps + edits.json + inserts) without tightening."""
    W = sh.w; edits = json.load(open(W / "edits.json")) if (W / "edits.json").exists() else {}
    allc = []
    for slug, A, B in segs:
        d = json.load(open(W / "segments" / slug / "cues_ja.json")); off = d["offset_sec"]; en = {}
        for ln in open(W / "en_maps" / f"{slug}.tsv", encoding="utf-8"):
            if ln.strip():
                p = ln.rstrip("\n").split("\t"); en[int(p[0])] = (p[1], p[2])
        if len(en) != len(d["cues"]):
            return None
        for i, c in enumerate(d["cues"]):
            name, txt = en[i]; e = edits.get(f"{slug}:{i}", {})
            if txt == "DROP" or e.get("drop"):
                continue
            allc.append(dict(start=round(e.get("start", c["start"] + off), 3), end=round(e.get("end", c["end"] + off), 3),
                             text_ja=e.get("ja", c["text_ja"]), name=name, en=txt))
    for x in edits.get("_insert", []):
        allc.append(dict(start=x["start"], end=x["end"], text_ja=x["text_ja"], name=x.get("name", x.get("speaker")),
                         en=x.get("en", x.get("text"))))
    return sorted(allc, key=lambda c: c["start"])


def write_en_maps(sh, ver, S, out, skipped, force):
    """Write en_maps/<seg>.tsv + edits.json like Phase 2 did, only if replaying the build stitch reproduces the cues."""
    W = sh.w
    try:
        segs = sh.segments
    except Exception:
        return "not written (no segment map)"
    if any(not (W / "segments" / s / "cues_ja.json").exists() for s, _, _ in segs):
        return "not written (segments/<seg>/cues_ja.json missing)"
    if ((W / "edits.json").exists() or any((W / "en_maps").glob("*.tsv"))) and not force:
        return "kept existing en_maps/edits.json (use --force to regenerate)"
    orig = [dict(x) for x in S["cues"]]
    relabel_segments(sh, orig)
    base = {s: json.load(open(W / "segments" / s / "cues_ja.json")) for s, _, _ in segs}
    names = set(base)
    # out cues are copies of orig cues, in order; pair them back by position among kept keys
    res = {}; oi = 0
    it = iter(out); nxt = next(it, None)
    skip_keys = {s[0] for s in skipped}
    for i, x in enumerate(S["cues"]):
        if key_of(x, i) in skip_keys:
            res[i] = None
        else:
            res[i] = nxt; nxt = next(it, None)
    edits = {"_insert": []}; maps = {s: {} for s in names}
    for i, x in enumerate(orig):
        y = res[i]; slug = x.get("seg")
        if "src_idx" in x and slug in names:
            j = x["src_idx"]; bd = base[slug]
            if j >= len(bd["cues"]):
                return "not written (src_idx out of range)"
            if y is None:
                maps[slug][j] = (x.get("speaker", "Member"), "DROP"); edits[f"{slug}:{j}"] = {"drop": True}; continue
            maps[slug][j] = (y["speaker"], y["en"])
            bc = bd["cues"][j]; e = {}
            if abs(y["start"] - (bc["start"] + bd["offset_sec"])) > .001: e["start"] = y["start"]
            if abs(y["end"] - (bc["end"] + bd["offset_sec"])) > .001: e["end"] = y["end"]
            if y["text_ja"] != bc["text_ja"]: e["ja"] = y["text_ja"]
            if e: edits[f"{slug}:{j}"] = e
        elif y is not None:
            edits["_insert"].append({kk: v for kk, v in y.items() if kk not in ("cue_id", "idx")})
    for slug in names:
        for j in range(len(base[slug]["cues"])):
            if j not in maps[slug]:
                maps[slug][j] = ("Member", "DROP"); edits[f"{slug}:{j}"] = {"drop": True}
    (W / "en_maps").mkdir(exist_ok=True)
    old_e = (W / "edits.json").read_bytes() if (W / "edits.json").exists() else None
    old_m = {p: p.read_bytes() for p in (W / "en_maps").glob("*.tsv")}
    for slug in names:
        (W / "en_maps" / f"{slug}.tsv").write_text("".join(f"{j}\t{n}\t{t}\n" for j, (n, t) in sorted(maps[slug].items())), encoding="utf-8")
    (W / "edits.json").write_text(json.dumps(edits, ensure_ascii=False, indent=1), encoding="utf-8")
    rep = build_stitch(sh, segs)
    want = sorted([dict(start=x["start"], end=x["end"], text_ja=x["text_ja"], name=x["name"], en=x["en"]) for x in out], key=lambda c: c["start"])
    if rep == want:
        return f"written, build stitch reproduces all {len(want)} cues"
    for p in (W / "en_maps").glob("*.tsv"):
        if p not in old_m: p.unlink()
    for p, bb in old_m.items(): p.write_bytes(bb)
    if old_e is None: (W / "edits.json").unlink()
    else: (W / "edits.json").write_bytes(old_e)
    return "not written (build stitch would not reproduce the translated cues; assemble from the translated cues)"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    raise SystemExit("call via tl-pack / tl-apply")
