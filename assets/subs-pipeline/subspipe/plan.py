"""plan: fixed phase plan -> one ready-to-dispatch worker brief per phase (read-only on the show).

  subs plan --workdir W [--phase NAME] [-o DIR] [--ver v01]
  subs plan --workdir W --status

Phases (fixed): 1a | 1b-pack | 1b-verify-NN | 1b-apply | 2 | 3
  1a            segment map, prep, large-v3 ASR (vmcheck first), post-asr, init-allow-gaps
  1b-pack       subs recover + subs review-pack, exit after the pack
  1b-verify-NN  verify 1-2 review-pack batches (NN = first batch of the pair), fill decisions files
  1b-apply      review-apply + empty-segment check + handoff passd/lore files (no messaging)
  2             translation only: hints, tl-pack, translate, tl-apply, stop
  3             build, pregate, gate, thankyou-retime --apply, re-gate, stop (no remap, no messaging)

Without --phase every brief is written; --phase NAME writes one (1b-verify writes all verify briefs,
1b-verify-03 writes the brief that contains batch 03). Default DIR: <workdir>/plan.
--status prints the phase that is next from the files present. Nothing in the show is modified
except the brief files in DIR.
"""
from __future__ import annotations
import argparse, csv, json, re, sys
from pathlib import Path
from .handoff import cfg_of, gate_summary
from .status import review_batches

PHASES = ["1a", "1b-pack", "1b-verify", "1b-apply", "2", "3"]

RULES = ("Rules: toolkit commands only (subs <cmd> --help). Never write per-show scripts; if a toolkit command "
         "is missing or broken, stop and report it. Do not message any agent or the user. Never load whole-show "
         "tables (glossary.json, speaker_hints.tsv, cues_ja.json) into context. At 100k context, checkpoint "
         "NOTES.md and exit. Append a short checkpoint to NOTES.md before exiting.")


def slug_of(W):
    return W.name


def header(W, cfg, name):
    cast = cfg.get("cast") or []
    return [f"# {name} — {cfg.get('title', W.name)}",
            f"workdir: {W} | slug: {slug_of(W)} | repo_path: {cfg.get('repo_path', '(subs.json repo_path)')}",
            f"cast ({len(cast)}): {', '.join(cast) if cast else '(subs.json cast)'}",
            "Start with: subs status --workdir " + str(W), ""]


def packs(W, raw="v01_raw"):
    R = W / "review"
    return sorted(R.glob(f"pack_{raw}_[0-9][0-9].tsv")) if R.is_dir() else []


def batch_filled(W, p):
    d = p.with_name(p.name.replace("pack_", "decisions_", 1))
    if not d.exists():
        return False
    rows = [r for r in csv.reader(open(d, encoding="utf-8-sig"), delimiter="\t") if r and not r[0].startswith("#")]
    body = rows[1:] if rows and not rows[0][0][:1].isdigit() and rows[0][0] not in "nc" else rows
    return bool(body) and all(any(x.strip() in ("keep", "drop", "replace-text", "retime") for x in r) for r in body)


def verify_groups(W, raw="v01_raw"):
    ps = packs(W, raw)
    nums = [re.search(r"_(\d\d)\.tsv$", p.name).group(1) for p in ps]
    return [(nums[i:i + 2]) for i in range(0, len(nums), 2)]


def empty_segments(W):
    out = []
    for p in sorted(W.glob("segments/*/cues_ja.json")):
        try:
            if not json.loads(p.read_text(encoding="utf-8-sig")).get("cues"):
                out.append(p.parent.name)
        except Exception:
            pass
    return out


def brief(W, cfg, name, ver, raw="v01_raw"):
    H = header(W, cfg, name)
    if name == "1a":
        B = ["Phase 1A only: segment map, ingest, ASR, post-ASR.",
             "1. Segment bounds: user/ear bounds win; else subs find-segments (blind), review weak spots.",
             "2. subs init (if no subs.json), subs prep --src <media>.",
             "3. subs vmcheck. If the VM is busy: pause, do not start ASR, report who is busy. Never use a smaller Whisper model.",
             "4. subs asr (faster-whisper large-v3 only; background job; resumable).",
             "5. subs post-asr, then subs init-allow-gaps --workdir " + str(W) + ".",
             "STOP after step 5. Do not run recover, review-pack or any verification.",
             "Report: segment count, ASR runtime, cue count, empty-ASR segments, anything odd."]
    elif name == "1b-pack":
        B = ["Phase 1B recovery only.",
             f"1. subs vmcheck (busy -> pause and report; large-v3 only, never downgrade).",
             f"2. subs recover --workdir {W} --ver {raw}   (background job; rerun the same command if interrupted)",
             f"3. subs review-pack --workdir {W} --ver {raw}",
             "STOP as soon as the pack is written. Do not open, crop or verify any batch.",
             "Report: recover summary, number of review batches (review/pack_" + raw + "_NN.tsv), auto-drop count."]
    elif name.startswith("1b-verify-"):
        grp = name[len("1b-verify-"):].split("-")
        files = [f"review/pack_{raw}_{n}.tsv" for n in grp]
        dec = [f"review/decisions_{raw}_{n}.tsv" for n in grp]
        B = [f"Phase 1B verification: {len(grp)} batch(es) only: {', '.join(files)}.",
             "For each item decide keep / drop / replace-text / retime from the pack text and batched evidence "
             "(subs crops a-b ... for windows you need; large-v3 only, vmcheck first). Never invent dialogue.",
             f"Write {', '.join(dec)} (columns id, action, text, start, end, target). Note doubt candidates.",
             "STOP when these decisions files are filled. Do not touch other batches, do not run review-apply.",
             "Report: per batch keep/drop/replace/retime counts, doubt candidates (time, gist, why)."]
    elif name == "1b-apply":
        emp = empty_segments(W)
        B = ["Phase 1B apply.",
             f"1. subs review-apply --workdir {W} --ver {raw}   (all decisions_{raw}_NN.tsv; writes versions/{ver}_pre_diar_cues.json)",
             "2. Empty-segment check: segments with no initial ASR cues"
             + (f" ({', '.join(emp)})" if emp else "") +
             f": confirm from versions/{ver}_pre_diar_cues.json and recovery crops whether real speech is there; "
             "use subs crops only for unchecked windows. List the result; never invent lines.",
             f"3. Write handoff files only: subs handoff passd --ver {ver} --workdir {W} -o review/handoff_passd_{ver}.md ; "
             f"subs handoff lore --ver {ver} --workdir {W} -o lore/handoff_lore_{ver}.md (write the lore batch lore/lore_batch_{ver}.md first if missing).",
             "STOP after step 3. Do not translate.",
             "Report: cue count, empty-segment findings, handoff file paths, doubt candidates."]
    elif name == "2":
        B = ["Phase 2 translation only.",
             f"1. subs tl-pack --workdir {W} --ver {ver}   (applies Pass D hints if no hinted cues exist)",
             f"2. Translate batch by batch in tl/{ver}/ (fill only the EN column; note speaker=<Full Name> / ja=<corrected JA>; "
             "SKIP:<reason> for pure chants and greeting rounds). Use subs glossary-view --seg <seg>. Read 10-15 line story beats. Never invent dialogue.",
             f"3. subs tl-apply --workdir {W} --ver {ver}",
             "   If tl-apply reports key drift or missing keys: fix only the listed keys in the batch files "
             "(re-translate those lines). Do not shift keys by hand and do not write a script.",
             f"STOP after tl-apply writes versions/{ver}_translated_cues.json. Do not build or gate.",
             "Report: translated/skipped counts, speaker and JA changes, locked-term warnings worth a look, doubt candidates."]
    elif name == "3":
        B = ["Phase 3 build and gate only.",
             f"1. Assemble/build {ver} from versions/{ver}_translated_cues.json (subs build {ver} when en_maps/edits.json exist).",
             f"2. subs pregate --workdir {W} --ver {ver}   (before gate #1). Fix what it lists: real spoken repeats -> ritual_ok; "
             "true copy-forward -> fix EN; holes -> recover speech, or subs init-allow-gaps --approve only for verified non-speech.",
             f"3. subs gate {ver} --earlystart --promote --workdir {W}",
             f"4. subs vmcheck, then subs thankyou-retime --workdir {W} --ver {ver} --apply   (MOVE only).",
             f"5. Re-gate: subs gate {ver} --earlystart --promote --workdir {W}",
             "STOP after step 5, whether PASS or not (report a FAIL with its lines). Do not run the remap, do not message anyone.",
             "Report: gate results, pregate fixes, thank-you retimes (moved cues; DELETE/INSERT/ear-check suggestions), "
             "early-start flags, doubt candidates."]
    else:
        raise SystemExit(f"unknown phase {name}")
    return "\n".join(H + B + ["", RULES]) + "\n"


def names_for(W, phase, raw="v01_raw"):
    groups = verify_groups(W, raw)
    vnames = [f"1b-verify-{'-'.join(g)}" for g in groups]
    if phase is None:
        return ["1a", "1b-pack"] + vnames + ["1b-apply", "2", "3"], (None if groups else "no review batches yet: verify briefs appear after review-pack")
    if phase == "1b-verify":
        if not groups:
            raise SystemExit(f"no review/pack_{raw}_NN.tsv batches in {W}; run 1b-pack first")
        return vnames, None
    m = re.fullmatch(r"1b-verify-(\d\d)", phase)
    if m:
        for g in groups:
            if m.group(1) in g:
                return [f"1b-verify-{'-'.join(g)}"], None
        raise SystemExit(f"no review batch {m.group(1)} in {W}")
    if phase in ("1a", "1b-pack", "1b-apply", "2", "3"):
        return [phase], None
    raise SystemExit(f"unknown phase {phase!r}; one of: {', '.join(PHASES)}, 1b-verify-NN")


def next_phase(W, ver="v01", raw="v01_raw"):
    V = W / "versions"
    segs = [p for p in W.glob("segments/*") if p.is_dir()]
    asr = list(W.glob("segments/*/asr.json"))
    post = list(W.glob("segments/*/cues_ja.json"))
    if not segs or len(asr) < len(segs) or len(post) < len(segs):
        return "1a", "prep/ASR/post-asr not complete"
    if not packs(W, raw):
        return "1b-pack", "no review-pack batches yet"
    ps = packs(W, raw)
    unfilled = [p for p in ps if not batch_filled(W, p)]
    pre = V / f"{ver}_pre_diar_cues.json"
    if unfilled and not pre.exists():
        n = re.search(r"_(\d\d)\.tsv$", unfilled[0].name).group(1)
        for g in verify_groups(W, raw):
            if n in g:
                return f"1b-verify-{'-'.join(g)}", f"{len(unfilled)} of {len(ps)} batches unfilled"
    if not pre.exists():
        return "1b-apply", "all batches filled; pre_diar cues missing"
    tr = V / f"{ver}_translated_cues.json"
    built = (V / f"{ver}_pre_onset.ass").exists() or (V / f"{ver}.ass").exists()
    if not tr.exists() and not built:
        hints = (W / "diarization" / "speaker_hints.tsv").exists()
        return "2", "pre_diar cues ready" + ("" if hints else "; waiting for Diarizer Pass D hints")
    if not (V / f"{ver}.ass").exists() or "GATE PASS" not in gate_summary(W, ver):
        return "3", "translated; not gated PASS"
    return "done", f"{ver} gated PASS; remap/publish are the parent's steps"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs plan", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--phase", help="1a | 1b-pack | 1b-verify | 1b-verify-NN | 1b-apply | 2 | 3 (default: all)")
    ap.add_argument("-o", "--out", help="directory for the briefs (default <workdir>/plan)")
    ap.add_argument("--ver", default="v01")
    ap.add_argument("--status", action="store_true", help="print the next phase and exit")
    a = ap.parse_args(argv)
    W = Path(a.workdir).resolve()
    if not W.is_dir():
        raise SystemExit(f"workdir not found: {W}")
    if a.status:
        ph, why = next_phase(W, a.ver)
        print(f"next phase: {ph} ({why})")
        if ph.startswith("1b-verify"):
            print(f"brief: subs plan --workdir {W} --phase {ph}")
        elif ph != "done":
            print(f"brief: subs plan --workdir {W} --phase {ph}")
        return
    cfg = cfg_of(W)
    names, note = names_for(W, a.phase)
    D = Path(a.out).resolve() if a.out else W / "plan"
    D.mkdir(parents=True, exist_ok=True)
    for n in names:
        p = D / f"brief_{n}.md"
        p.write_text(brief(W, cfg, n, a.ver), encoding="utf-8")
        print(f"wrote {p}")
    if note:
        print(note)
    for g in verify_groups(W):
        assert len(g) <= 2
