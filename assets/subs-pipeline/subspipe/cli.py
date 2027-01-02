"""subs <command> [args]  — run `subs <command> --help` for details."""
import importlib, sys

COMMANDS = {
    "init": ("init", "write a subs.json show config template into a workdir"),
    "find-segments": ("finder", "blind talk-segment finder: template walk + energy + short VAD + sparse base probes -> segment_finder/candidates_vN.json"),
    "vmcheck": ("vmcheck", "free RAM/GPU + heavy processes; exit 1 if the VM is busy (pause, never downgrade)"),
    "prep": ("prep", "Pass A: 16 kHz mono wav, whole-show silence map, per-segment cuts + meta"),
    "asr": ("asr", "Pass B: large-v3 word-timestamp ASR per talk segment (resumable, background job)"),
    "post-asr": ("postasr", "Pass C/D prep: segment silence, cleanup_ja, cues_ja, gaps, ja_lists"),
    "crops": ("crops", "tight VAD-off large-v3 crops (T0 + T0.4) for given windows (resumable)"),
    "rescan": ("rescan", "TRIAL missed-line rescan: <3 s gaps + inside ballooned cues -> crops -> candidates"),
    "recover": ("recover", "checkpointed Pass D: dropouts + grouped rescan + endscan + thankyou-audit (one large-v3)"),
    "init-allow-gaps": ("allow_gaps", "generate inter-segment allow_gaps.json before gate; --check reports unresolved holes"),
    "endscan": ("endscan", "end-greeting screener (cheap base FILTER) -> logs/endscan_hits.tsv; --investigate = large-v3 crops on hits"),
    "ja-cues": ("jacues", "stitch JA cues + edits/inserts -> versions/<ver>_cues.json (no EN, no ASS; Diarizer handoff)"),
    "review-pack": ("review_pack", "compact batched review of unresolved recovery candidates"),
    "review-apply": ("review_apply", "apply review-pack decisions -> versions/<ver>_pre_diar_cues.json"),
    "hints": ("hints", "apply Diarizer speaker hints by the standing rules + pronoun-pass list"),
    "build": ("build", "en_maps/*.tsv + edits/inserts -> versions/<ver>_pre_onset.ass (first build; snaps times)"),
    "remap": ("remap", "carry EN onto a re-built cues_ja for one segment (after re-ASR)"),
    "patch-en": ("patch_en", "patch en_maps rows from a slug:idx TSV"),
    "apply-review": ("review", "apply a review-app export (+ resolve file) -> <ver>_pre_onset.ass"),
    "thankyou-fix": ("thankyou_fix", "Pass G helper: dns64 + Silero VAD onset fix for applause-pinned Thank-you STUBs"),
    "pregate": ("pregate", "read-only pre-gate summary: gaps, repeated English, check_cues"),
    "gate": ("gate", "Pass G: onset fix + thankyou-fix + onset gate + check_cues (+ --earlystart) for a version"),
    "thankyou-audit": ("thankyou_audit", "report-only intro thank-you timing / missing thank-you flags"),
    "thankyou-retime": ("thankyou_retime", "audio-evidence retime proposals for cheer-pinned intro thank-you cues (large-v3 crops; dry run unless --apply)"),
    "glossary-view": ("glossary_view", "compact glossary entries for this show's cast and cue text (read-only)"),
    "soundalike": ("soundalike", "flag JA ASR text that sounds like a cast name or glossary term but is spelled differently (warnings only)"),
    "cues-diff": ("cues_diff", "compare two cue JSONs: timing + JA; ZERO_DIFF = no Diarizer remap needed"),
    "earlystart": ("earlystart", "TRIAL early-start flag list for a version (review-only)"),
    "tl-pack": ("tl", "Pass E: pre-translation cues -> compact per-segment translation batches in tl/<ver>/"),
    "tl-apply": ("tl", "Pass E: validate filled tl/<ver>/ batches -> versions/<ver>_translated_cues.json (+ en_maps)"),
    "set": ("setcmd", "small post-gate edits (speaker/JA/EN) across stitched, cues, ASS and promoted root ASS"),
    "handoff": ("handoff", "print a ready-to-send handoff message: passd | lore | publish | remap-diarizer"),
    "status": ("status", "read-only one-screen summary of where a workdir is and the next step"),
    "diar-remap": ("diar_remap", "thin wrapper around Diarizer's remap.py for a gated version"),
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__); print("commands:")
        for k, (_, h) in COMMANDS.items():
            print(f"  {k:13s} {h}")
        print(f"  {'check-deps':13s} import torch and denoiser through bin/subs")
        sys.exit(0)
    cmd = sys.argv[1]
    if cmd not in COMMANDS:
        sys.exit(f"unknown command {cmd!r}; try `subs --help`")
    mod = importlib.import_module(f"subspipe.{COMMANDS[cmd][0]}")
    if cmd in ("tl-pack", "tl-apply"):
        (mod.pack if cmd == "tl-pack" else mod.apply)(sys.argv[2:])
    else:
        mod.main(sys.argv[2:])


if __name__ == "__main__":
    main()
