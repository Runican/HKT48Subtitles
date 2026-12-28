# 261227 H6 Mokugekisha — notes

## Phase 1b
- Built versions/v01_pre_diar_cues.json from the existing large-v3 ASR; no full-show rerun.
- 898 untranslated Japanese cues, 0 overlaps.
- Edit sources: logs/base_edits.py, logs/extra_edits.py; assembled by logs/assemble_phase1b.py into edits.json.
- Added encore_call (1:35:18–1:35:26) for the spoken hype line 「よっしゃアンコール行くぞ」. Pure crowd encore chants and repetitive end-greeting thanks were skipped.
- Kage-ana speaker is unidentified.
- Ready for Diarizer Pass D. Lore questions: lore_questions.md. Doubts: doubts.md.

## Phase 2 complete — Pass E (speaker hints + translation)
- Ran `subs hints` with `diarization/speaker_hints.tsv` → `versions/v01_hinted_cues.json`; pronoun audit in `logs/pronoun_check.tsv`, post-translation audit in `logs/phase2_pronoun_audit.tsv`.
- Diarizer input: 621 medium, 277 unsure, 0 high. Retained 620 medium hints. Applied 19 unsure top-1 hints with margin ≥ 0.10 from `speaker_hints_full.tsv`, of which 17 remain after content overrides. Did not promote the two unsure zenza guest hints by voice; did not use the kage-ana diagnostic.
- Final non-individual tags: Crowd 17, All 1, Member 240. Includes 2 intro pure cheers tagged Crowd by `subs hints` and the existing Crowd cue at 1:54:02.
- Explicit content overrides (17; `logs/phase2_speaker_overrides.json`):
  - 0:00:20.27 (idx 2): Member → Yamakawa Maria — Self-introduction 「山川万里愛です」; content evidence, not a promotion of the below-cutoff guest voice hint.
  - 0:22:51.57 (idx 16): Ishikawa Amiyu → Ryuto Ayane — Continuous opening turn: Ryuto asks the crowd if they are having fun and immediately continues to the commemorative photo; 0.36 s cue.
  - 0:29:26.09 (idx 121): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:29:32.57 (idx 124): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:30:10.20 (idx 142): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:30:16.08 (idx 146): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:31:19.85 (idx 164): Kurihara Sae → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:34:54.41 (idx 246): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:34:59.81 (idx 249): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:36:30.07 (idx 281): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:36:32.55 (idx 283): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:36:35.05 (idx 285): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:37:26.49 (idx 300): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:37:35.54 (idx 305): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:38:46.92 (idx 329): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 0:38:57.92 (idx 333): Member → Crowd — Clear intro call-and-response / audience call following the member prompt or self-introduction.
  - 1:24:47.88 (idx 621): Ishikawa Amiyu → Kurihara Sae — Responds as the person being blamed for chatting through the panel; Shibui immediately addresses Sae-chan.
- Translated all 898 cues into `versions/v01_translated_cues.json` (sha256 `1b24023bf1e4e748ecdc7bcf3b7e0740287f22ec66a2dab82024974a2b66b14d`), using `logs/glossary_v01_hinted.tsv` and all 16 synced Loremaster verdicts. Lore corrections are English-only; Japanese and timings are unchanged.
- Set `ritual_ok` on 62 cues of genuine repeated stock phrases.
- Verification: `subs cues-diff versions/v01_pre_diar_cues.json versions/v01_translated_cues.json` → `ZERO_DIFF: 898 cues`; full Diarizer re-embed remap is not needed, only a refresh of current_tag/EN metadata. `check_cues.py` with the glossary: PASS, 0 empty EN, 0 copy-forward, 0 glossary rejects, 0 markup tags, 0 overlaps (`logs/check_cues_v01_translated.txt`).
- Consolidated doubts: `doubts.md`. Phase 1 doubts preserved in `logs/doubts_v01_pre_diar.md`.
- Stopped before Passes F–H. No build, gate, git operation, or repo change. `en_maps/` was not generated; Phase 3 should assemble from `versions/v01_translated_cues.json` to preserve timings.

## Phase 3 — Passes F–G (v01 built + gated)
- Assembled versions/v01.ass, versions/v01_cues.json and stitched_v01.json directly from versions/v01_translated_cues.json with logs/assemble_v01.py, using the toolkit's standard HKT48 header. No subs build de-collision; all 458 initially touching pairs were preserved at assembly (456 remain after retiming).
- Initial report-only onset check: 8 LEADs, 19 STUBs (logs/onset_v01_initial.txt). Checked every LEAD with voicing and faster-whisper large-v3 crops (logs/voicing_phase3*.txt, crops/phase3_timing.json, crops/phase3_timing_tight.json). Applied conservative starts because several automatic proposals would have clipped speech.
- After verifying the LEADs, ran the first full gate with a pre-onset copy so the standard timing-only thankyou-fix (C_gated_0.5) would run. First attempt failed on missing torch; reran with PYTHONPATH=/workspace/work/_research/thankyou_onset/pydeps:/workspace/work/_research/overlap_sep/.venv_sep/lib/python3.13/site-packages.
- thankyou-fix checked 16 STUBs: 4 moved, 3 FLAG_ZERO_SPEECH left unchanged for ear-check (0:23:53.39, 0:29:36.57, 1:23:26.96). No speaker changes from thankyou-fix. Log: logs/thankyou_fix_v01.tsv.
- Second gate run found 12 speech holes because no allow-gaps file existed. Wrote allow_gaps.json for songs, encore chants, laughter, applause and repetitive end greetings, based on Phase 1 and Phase 3 crops. The final-outro cue was extended to cover its earlier spoken start.
- Final subs gate v01 --earlystart --promote --workdir /workspace/work/hkt48_20261227_h6_mokugekisha: **GATE PASS**, rc=0; 898 cues, overlaps 0, LEAD 0, STUB 15, earlystart 7, empty EN 0, glossary rejects 0, speech holes 0 (12 allowed gaps), copy-forward 0, over-max duration 0, ASS empty 0, placeholders 0. Log: logs/gate_v01_run3.log. Root ASS is byte-identical to versions/v01.ass; ASS matches versions/v01_cues.json.
- Timing adjustments (Japanese text unchanged on all cues):
  - 0:25:32.93–0:25:33.25 → 0:25:34.90–0:25:37.02: thankyou-fix moved it to 0:25:35.84; moved back slightly to include voice from 0:25:34.98.
  - 0:26:15.16–0:26:20.84 → 0:26:17.10–0:26:20.84: 「右のほっぺ」 starts at 0:26:17.20; automatic proposal 0:26:17.80 would have clipped it.
  - 0:30:05.00–0:30:09.70 → 0:30:06.80–0:30:09.70: earlier part was the preceding request and cheering; 「太陽みたいに」 begins around 0:30:06.9.
  - 0:31:21.43–0:31:21.83 → 0:31:22.23–0:31:24.53: thankyou-fix.
  - 0:37:23.69–0:37:26.49 → 0:37:24.95–0:37:26.49: removed leading cheer; kept before the earliest cropped 「みんな」 at 0:37:25.05.
  - 0:37:37.72–0:37:38.08 → 0:37:38.61–0:37:39.89: thankyou-fix.
  - 1:24:22.58–1:24:23.82 → 1:24:22.58–1:24:24.95: extended the preceding cue to cover the continuation 「掲げながら」.
  - 1:24:23.82–1:24:28.82 → 1:24:24.95–1:24:28.82: 「1枚」 starts at 1:24:25.02; automatic proposal 1:24:25.64 would have clipped it.
  - 1:24:47.88–1:24:51.06 → 1:24:48.95–1:24:51.06: starts before voice at 1:24:49.05; 「私のせい」 follows around 1:24:49.70.
  - 1:24:51.06–1:24:56.09 → 1:24:52.60–1:24:56.09: keeps 「でもパネルの…」 from about 1:24:52.66; automatic proposal 1:24:53.61 would have clipped it.
  - 1:27:07.82–1:27:13.62 → 1:27:09.00–1:27:13.62: removed the preceding tail and quiet audio; kept the earlier possible 「お金持ち」 rather than moving to the automatic 1:27:12.92.
  - 1:27:56.38–1:27:56.74 → 1:27:57.56–1:27:58.53: thankyou-fix.
  - 1:58:14.54–1:58:18.22 → 1:58:13.36–1:58:18.22: both crop temperatures start the closing line at 1:58:13.36.
  - 2:03:33.70–2:03:36.66 → 2:03:35.20–2:03:36.66: 「ありがとうございます」 starts at 2:03:35.30; automatic proposal 2:03:35.54 would have clipped it.
- Early-start flags were not auto-fixed. Initial 14; final 7 are listed in logs/earlystart_v01.tsv and doubts.md.
- subs cues-diff versions/v01_pre_diar_cues.json versions/v01_cues.json: **DIFF: 14 changes; cues 898 -> 898 (14 time)**, exit 1. Diarizer remap_v0x is required with both versions/v01.ass and versions/v01_cues.json.
- Speakers and English are unchanged from Phase 2, retaining its 17 unsure promotions and 17 content overrides. 656 speaker tags differ from the pre-Diarizer cues, and Diarizer's current_tag column differs from v01 on the same 656 cues.
- No git or HKT48Subtitles changes.

## v02 — user chat review (2026-12-28)
- Base versions/v01_cues.json. Patched only the flagged cues with review/build_v02.py → versions/v02_cues.json + versions/v02.ass (909 cues). Untouched cues keep v01 times, text and speakers (14 v01 cues changed, all flagged or inside the two named ranges).
- Whole-show original.wav was absent; rebuilt a timeline wav from segments/*/original.wav at their meta offsets for crops (sha differs from audio.sha256 because song spans are silence and encore_call has no wav). Deleted after crops.
- Evidence: crops/review_v02.json, review_v02_tight.json, review_v02_b.json, review_v02_c.json, review_v02_d.json, review_v02_vad.json (large-v3 only).
- allow_gaps_v02.json: old laughter entry 5184.04–5201.99 replaced by 5177.34–5190.66 (laughter/unrecoverable); later part now has recovered cues. init-allow-gaps --check: 0 unresolved holes.
- Gate: subs gate v02 --earlystart --promote → PASS, exit 0, LEAD 0, 0 overlaps. First run failed on copy-forward because the moved 「はいというわけでね」 (1:53:41.66) lost ritual_ok; restored.
- subs cues-diff v01 → v02: DIFF 25 changes; 898 → 909 (1 time, 6 ja, 5 time+ja, 12 added, 1 removed). Timing/JA changed → Diarizer remap_v0x needed for v02.
- Postmortem: POSTMORTEM.md. No git or repo changes.
