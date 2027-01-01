"""gate: Pass G for one version (must PASS before delivery).

  1. onset_gate --fix on versions/<ver>_pre_onset.ass -> versions/<ver>.ass (LEAD: start = next word - 0.5 s)
  2. thankyou-fix (dns64 + Silero VAD C_gated_0.5) on onset_gate STUBs on pre-review builds
     (skipped automatically on apply-review builds, re-gates without pre-onset ASS, or when audio is missing)
  3. onset_gate report on <ver>.ass (LEAD must be 0; STUB = ear-check list)  -> logs/onset_gate_<ver>.txt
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
from .common import Show, script, run, tm


def _is_review_build(sh: Show, ver: str, stitched_data: dict) -> bool:
    if stitched_data.get("source") == "apply-review":
        return True
    for root in (sh.out, sh.w):
        if (root / "build" / ver / "apply_log.json").exists():
            return True
    cues = stitched_data.get("cues") or []
    return any(c.get("user_time") or c.get("review_note") or c.get("resolved") for c in cues)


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

    og = script("onset_gate.py")
    fix_json = L / f"onset_{a.ver}_fix.json"
    ran_pre = False
    if pre.exists():
        run([sys.executable, og, pre, *sh.asr_args(), "--fix", ass, "--json", fix_json],
            cwd=sh.w, out=L / f"onset_{a.ver}_fix.txt")
        ran_pre = True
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

    run([sys.executable, og, ass, *sh.asr_args()], cwd=sh.w, out=L / f"onset_gate_{a.ver}.txt", check=False)
    last = open(L / f"onset_gate_{a.ver}.txt").read().strip().splitlines()[-1]
    lead = int(re.search(r"LEAD (\d+)", last).group(1)); print(last)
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
