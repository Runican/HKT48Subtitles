"""gate: Pass G for one version (must PASS before delivery).

  1. onset_gate --fix on versions/<ver>_pre_onset.ass -> versions/<ver>.ass (LEAD: start = next word - 0.5 s)
  2. thankyou-fix (dns64 + Silero VAD C_gated_0.5) on onset_gate STUBs on pre-review builds
     (skipped automatically on apply-review builds, re-gates without pre-onset ASS, or when audio is missing)
  3. onset_gate report on <ver>.ass (LEAD must be 0; STUB = ear-check list)  -> logs/onset_gate_<ver>.txt
     restore speaker names and thankyou-retime timings from versions/<ver>_cues.json
  4. re-sync cue times from the ASS into versions/<ver>_cues.json (from stitched_<ver>.json)
  5. check_cues --ass --glossary --silence [--allow-gaps] [--max-dur]          -> logs/check_cues_<ver>.txt
  6. optional --earlystart: early-start flag list (trial, review-only)
  7. WARNING (never a FAIL) if the finder marked a tail end_greetings/sendoff span "skip" and there is no
     logs/endscan_hits.tsv -> run `subs endscan` (cheap base screener) before delivery.
Exit 0 only when check_cues PASSes and LEAD == 0.
If <ver>_pre_onset.ass is missing but <ver>.ass exists, step 1 is skipped (re-gate an existing file).
"""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from .common import Show, script, run, tm, fmt


def _is_review_build(sh: Show, ver: str, stitched_data: dict) -> bool:
    if stitched_data.get("source") == "apply-review":
        return True
    for root in (sh.out, sh.w):
        if (root / "build" / ver / "apply_log.json").exists():
            return True
    cues = stitched_data.get("cues") or []
    return any(c.get("user_time") or c.get("review_note") or c.get("resolved") for c in cues)



def _dlg_text(line):
    return line.rstrip("\r\n").split(",", 9)[9] if line.count(",") >= 9 else None


def _read_ass(ass):
    raw = ass.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    lines = raw.decode("utf-8-sig").splitlines(keepends=True)
    return lines, [i for i, l in enumerate(lines) if l.startswith("Dialogue:")], None, bom, None


def previous_mapping(P, texts):
    """Map rebuilt ASS Dialogue indexes to indexes in the previous current cues."""
    def en(c):
        return str(c.get("en") or c.get("text_en") or c.get("text") or "")
    # Same count: the gate itself zips ASS lines with cues by position, so position is the alignment.
    # Later EN edits (subs set) change some texts without moving cues; only a wholesale mismatch is unsafe.
    diff = sum(1 for j in range(len(P)) if texts[j] != en(P[j]))
    by_pos = diff <= max(5, len(P) // 20)
    mapping = {}
    if by_pos:
        mapping = {j: j for j in range(len(P))}
    else:
        from collections import defaultdict
        m = defaultdict(list)
        for j, c in enumerate(P):
            m[en(c)].append(j)
        unmatched = []
        for j, t in enumerate(texts):
            if t == en(P[j]):
                mapping[j] = j
            elif len(m.get(t, [])) == 1:
                mapping[j] = m[t][0]
            else:
                unmatched.append(j)
        if unmatched:
            raise SystemExit(f"gate: STOP speaker carry-over: {len(unmatched)} rebuilt lines cannot be matched to the "
                             f"previous cues (first ASS line #{unmatched[0] + 1}); refusing to lose speaker names")
    return mapping, by_pos, diff


def plan_speakers(prev_cues, ass):
    """Decide the speaker for each rebuilt Dialogue line. Returns (lines, idx, speakers, bom, how) where
    speakers[j] is the speaker for line j (or None). Raises SystemExit when named cues cannot be matched."""
    raw = ass.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    lines = raw.decode("utf-8-sig").splitlines(keepends=True)
    idx = [i for i, l in enumerate(lines) if l.startswith("Dialogue:")]
    P = prev_cues
    if len(idx) != len(P):
        named = sum(1 for c in P if (c.get("speaker") or c.get("name") or "Member") != "Member")
        if named:
            raise SystemExit(f"gate: STOP speaker carry-over: the rebuilt ASS has {len(idx)} lines but the previous "
                             f"cues file has {len(P)} cues ({named} named); refusing to rebuild from the pre-onset ASS "
                             "and lose speaker names")
        return lines, idx, [None] * len(idx), bom, "skipped (cue counts differ, previous cues all Member)"
    mapping, by_pos, diff = previous_mapping(P, [_dlg_text(lines[i]) for i in idx])
    spk = [(P[mapping[j]].get("speaker") or P[mapping[j]].get("name")) for j in range(len(idx))]
    how = "by position" if by_pos else "by EN text"
    if by_pos and diff:
        how += f", {diff} line(s) with edited EN"
    return lines, idx, spk, bom, how


def carry_speakers(prev_cues, ass, stitched_cues, plan=None):
    """Write the speakers from plan_speakers onto the rebuilt ASS and the stitched cues."""
    # Always edit the rebuilt ASS itself (onset fix may have moved times); the plan only supplies speakers.
    lines, idx, _, bom, _ = _read_ass(ass)
    spk, how = (plan[2], plan[4]) if plan else plan_speakers(prev_cues, ass)[2::2]
    if len(spk) != len(idx):
        raise SystemExit(f"gate: STOP speaker carry-over: rebuilt {ass.name} has {len(idx)} lines, expected {len(spk)}")
    if how.startswith("skipped"):
        return "speaker carry-over: " + how
    changed = 0
    for j, i in enumerate(idx):
        if not spk[j]:
            continue
        parts = lines[i].rstrip("\r\n").split(",", 9)
        eol = lines[i][len(lines[i].rstrip("\r\n")):]
        if parts[4] != spk[j]:
            parts[4] = spk[j]; changed += 1
            lines[i] = ",".join(parts) + eol
        if j < len(stitched_cues):
            stitched_cues[j]["name"] = spk[j]
            if "speaker" in stitched_cues[j]:
                stitched_cues[j]["speaker"] = spk[j]
    ass.write_bytes((b"\xef\xbb\xbf" if bom else b"") + "".join(lines).encode("utf-8"))
    return f"speaker carry-over: {changed} ASS Name field(s) restored from the previous cues ({how})"


RETIME_MARK = "thankyou_retimed"


def _same(a, b):
    return abs(float(a) - float(b)) <= 0.011


def _same_cue(a, b):
    return all(a[k] == b[k] for k in ("cue_id", "seg", "idx") if k in a and k in b)


def logged_retimes(sh, ver):
    """Latest thankyou-retime MOVE per cue, for moves recorded before cues carried RETIME_MARK."""
    roots = [sh.out] if sh.out == sh.w else [sh.out, sh.w]
    path = next((r / "logs" / "set_edits.jsonl" for r in roots if (r / "logs" / "set_edits.jsonl").exists()), None)
    out = {}
    if path is None:
        return out
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError as err:
            raise SystemExit(f"{path}:{n}: invalid edit log entry: {err}")
        if e.get("ver") != ver or e.get("source") != "thankyou-retime":
            continue
        i = int(e["cue"])
        ch = e["changes"]
        olds = list(out.get(i, {}).get("olds", []))
        olds.append(float(ch["start"]["old"]))
        out[i] = dict(start=float(ch["start"]["new"]), end=float(ch["end"]["new"]), olds=olds, key=e.get("key"))
    return out


def legacy_retime(c, stitched, rec):
    """Timing of an older recorded retime, including one an earlier gate reverted. Otherwise None."""
    if not rec or c.get(RETIME_MARK) or not _same_cue(c, stitched):
        return None
    if rec.get("key") is not None and c.get("cue_id") != rec["key"]:
        return None
    if not (_same(stitched["start"], rec["start"]) and _same(stitched["end"], rec["end"])):
        return None
    if _same(c["start"], rec["start"]) or any(_same(c["start"], old) for old in rec["olds"]):
        return rec["start"], rec["end"]
    return None


def plan_retimes(sh, ver, prev_cues, pre, stitched_cues):
    """Collect audio-based retimes from the current cues before rebuilding from the pre-onset ASS."""
    if prev_cues is None:
        return {}
    logs = logged_retimes(sh, ver)
    selected = {}
    for i, c in enumerate(prev_cues):
        if c.get(RETIME_MARK):
            selected[i] = (float(c["start"]), float(c["end"]))
        elif i in logs and i < len(stitched_cues):
            legacy = legacy_retime(c, stitched_cues[i], logs[i])
            if legacy:
                selected[i] = legacy
    if not selected:
        return {}
    lines, idx, _, _, _ = _read_ass(pre)
    if len(idx) != len(prev_cues) or len(idx) != len(stitched_cues):
        raise SystemExit(f"gate: STOP timing carry-over: {pre.name} has {len(idx)} lines, previous cues "
                         f"{len(prev_cues)}, stitched cues {len(stitched_cues)}; refusing to lose thank-you retimes")
    mapping, _, _ = previous_mapping(prev_cues, [_dlg_text(lines[i]) for i in idx])
    out = {}
    for j, i in mapping.items():
        if i in selected:
            if not _same_cue(prev_cues[i], stitched_cues[j]):
                raise SystemExit(f"gate: STOP timing carry-over: retimed cue #{i + 1} does not match "
                                 f"stitched cue #{j + 1}; refusing to lose thank-you retimes")
            out[j] = selected[i]
    if len(out) != len(selected):
        raise SystemExit("gate: STOP timing carry-over: not every retimed cue could be matched to the rebuilt ASS")
    return out


def carry_retimes(retimes, ass, stitched_cues):
    """Restore retimer timing after the gate's automatic timing fixes; keep BOM and line endings."""
    if not retimes:
        return
    lines, idx, _, bom, _ = _read_ass(ass)
    if len(idx) != len(stitched_cues):
        raise SystemExit(f"gate: STOP timing carry-over: rebuilt {ass.name} has {len(idx)} lines, "
                         f"expected {len(stitched_cues)}")
    for j, (start, end) in retimes.items():
        i = idx[j]
        raw = lines[i].rstrip("\r\n")
        eol = lines[i][len(raw):]
        p = raw.split(",", 9)
        p[1], p[2] = fmt(start), fmt(end)
        lines[i] = ",".join(p) + eol
        stitched_cues[j][RETIME_MARK] = True
    ass.write_bytes((b"\xef\xbb\xbf" if bom else b"") + "".join(lines).encode("utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs gate", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ver", help="version, e.g. v04")
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--out", help="write outputs here instead of the workdir (smoke tests)")
    ap.add_argument("--allow-gaps", help="allow-gaps JSON (default: allow_gaps_<ver>.json, else subs.json allow_gaps)")
    ap.add_argument("--max-dur", type=float, help="check_cues max cue duration (default subs.json max_dur, else check_cues default)")
    ap.add_argument("--stitched", help="cue JSON matching the pre-onset ASS (default <out>/stitched_<ver>.json)")
    ap.add_argument("--earlystart", action="store_true", help="also write the early-start flag list (trial step)")
    ty = ap.add_mutually_exclusive_group()
    ty.add_argument("--thankyou-fix", dest="thankyou_fix", action="store_true", default=None,
                    help="force dns64+VAD thankyou-fix even on review/re-gate builds")
    ty.add_argument("--no-thankyou-fix", dest="thankyou_fix", action="store_false",
                    help="skip dns64+VAD thankyou-fix")
    ap.add_argument("--promote", action="store_true", help="on PASS, copy versions/<ver>.ass to '<title>.ass' in the out dir")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out)
    V, L = sh.out / "versions", sh.out / "logs"
    pre, ass = sh.ver_in(f"{a.ver}_pre_onset"), V / f"{a.ver}.ass"
    stitched = Path(a.stitched) if a.stitched else (sh.out / f"stitched_{a.ver}.json")
    if not stitched.exists():
        stitched = sh.w / f"stitched_{a.ver}.json"
    S = json.load(open(stitched))
    is_review = _is_review_build(sh, a.ver, S)
    # Speakers tagged after the first build live in versions/<ver>_cues.json, not in <ver>_pre_onset.ass.
    prev_cues = None
    _cj0 = V / f"{a.ver}_cues.json"
    if _cj0.exists():
        try:
            prev_cues = json.load(open(_cj0, encoding="utf-8-sig")).get("cues")
        except Exception:
            prev_cues = None

    # Prepare documented inter-segment gaps before changing any subtitle timings.
    # Existing manual entries remain intact; generated entries never enter talk segments.
    if not a.allow_gaps:
        from . import allow_gaps
        current = sh.allow_gaps(a.ver)
        if current is None:
            out_default = sh.out / Path(sh.cfg.get("allow_gaps", "allow_gaps.json")).name
            if sh.out != sh.w and out_default.exists():
                current = out_default
            else:
                allow_gaps.initialize(sh, sh.w / sh.cfg.get("allow_gaps", "allow_gaps.json")
                                      if sh.out == sh.w else out_default, a.ver)
                current = sh.allow_gaps(a.ver) if sh.out == sh.w else out_default
        elif any(g.get("auto") == allow_gaps.AUTO for g in allow_gaps.read_list(current)):
            if sh.out != sh.w:
                target = sh.out / current.name
                existing = allow_gaps.read_list(current)
                refreshed = allow_gaps.merged(sh, existing)
                from .checkpoint import atomic_json
                atomic_json(target, refreshed, indent=1)
                current = target
            else:
                allow_gaps.initialize(sh, current, a.ver)
        auto_gaps = current
    else:
        auto_gaps = None

    # Check the speaker carry-over before the rebuild touches <ver>.ass, so a refusal leaves it unchanged.
    speaker_plan = None
    if pre.exists() and prev_cues is not None:
        speaker_plan = plan_speakers(prev_cues, pre)
        if len(speaker_plan[1]) != len(S["cues"]):
            raise SystemExit(f"gate: STOP speaker carry-over: {pre.name} has {len(speaker_plan[1])} lines but "
                             f"{stitched.name} has {len(S['cues'])} cues; refusing to rebuild and lose speaker names")

    retime_plan = plan_retimes(sh, a.ver, prev_cues, pre, S["cues"]) if pre.exists() else {}

    og = script("onset_gate.py")
    fix_json = L / f"onset_{a.ver}_fix.json"
    ran_pre = False
    if pre.exists():
        run([sys.executable, og, pre, *sh.asr_args(), "--fix", ass, "--json", fix_json],
            cwd=sh.w, out=L / f"onset_{a.ver}_fix.txt")
        ran_pre = True
        carry_retimes(retime_plan, ass, S["cues"])
    elif not ass.exists():
        raise SystemExit(f"neither {pre} nor {ass} exists")

    # Step 2: thankyou-fix (auto on pre-review first builds when audio exists; never auto-moves review builds)
    if a.thankyou_fix is False:
        print("thankyou-fix: skipped (--no-thankyou-fix)")
    elif a.thankyou_fix is None and is_review:
        print("thankyou-fix: skipped (apply-review version; preserving user timings)")
    elif a.thankyou_fix is None and not ran_pre:
        print("thankyou-fix: skipped (re-gate without pre-onset ASS)")
    elif not sh.audio.exists():
        print(f"thankyou-fix: skipped (audio missing: {sh.audio})")
    else:
        from .thankyou_fix import run_thankyou_fix
        run_thankyou_fix(
            sh,
            a.ver,
            ass,
            onset_json=fix_json if ran_pre else None,
            out_ass=ass,
            out_log=L / f"thankyou_fix_{a.ver}.tsv",
        )

    # Audio-based retimes win over the earlier pre-onset timing and any automatic fix on this rebuild.
    carry_retimes(retime_plan, ass, S["cues"])
    if retime_plan:
        print(f"timing carry-over: {len(retime_plan)} thankyou-retime cue(s) kept")
    run([sys.executable, og, ass, *sh.asr_args()], cwd=sh.w, out=L / f"onset_gate_{a.ver}.txt", check=False)
    last = open(L / f"onset_gate_{a.ver}.txt").read().strip().splitlines()[-1]
    lead = int(re.search(r"LEAD (\d+)", last).group(1)); print(last)
    if ran_pre and prev_cues is not None:
        print(carry_speakers(prev_cues, ass, S["cues"], speaker_plan))
    D = [l for l in open(ass, encoding="utf-8-sig") if l.startswith("Dialogue:")]
    C = S["cues"]
    assert len(D) == len(C), (len(D), len(C))
    for l, c in zip(D, C):
        p = l.split(",", 9); c["start"], c["end"] = round(tm(p[1]), 3), round(tm(p[2]), 3)
    cj = V / f"{a.ver}_cues.json"
    json.dump(S, open(cj, "w"), ensure_ascii=False, indent=1)
    cmd = [sys.executable, script("check_cues.py"), cj, "--dur", f"{sh.dur}", "--ass", ass,
           "--glossary", sh.glossary, "--silence", sh.silence]
    ag = a.allow_gaps or auto_gaps or sh.allow_gaps(a.ver)
    if ag: cmd += ["--allow-gaps", ag]
    md = a.max_dur or sh.get("max_dur")
    if md: cmd += ["--max-dur", f"{md}"]
    rc = run(cmd, cwd=sh.w, out=L / f"check_cues_{a.ver}.txt", check=False)
    txt = open(L / f"check_cues_{a.ver}.txt").read().splitlines()
    print("\n".join([l for l in txt if not re.search(r"ALLOWED|CPS", l)][-14:]))
    if a.earlystart:
        from . import earlystart
        earlystart.main(["--workdir", str(sh.w), "--out", str(sh.out), "--cues", str(cj)])
    from .endscan import gate_warning
    w = gate_warning(sh)
    if w:
        print(w)
    ok = rc == 0 and lead == 0
    print(f"GATE {'PASS' if ok else 'FAIL'} {a.ver}: check_cues rc={rc}, LEAD={lead}")
    if ok and a.promote:
        (sh.out / f"{sh.title}.ass").write_bytes(ass.read_bytes()); print("promoted ->", sh.out / f"{sh.title}.ass")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
