# HKT48 261229 H6 LOD 1230 1080p DMM HD@UNITEDLAB — notes

## Phase 1A complete
- original.wav SHA-256 verified: a9c09bf28ef6b062bc6a910b430836d939846ef11791e2d6827f3c34d5888271. VM was free.
- Kept the existing subs.json (subs init never overwrites) and added stage_template.
- Blind finder with the Mokugekisha template: segment_finder/candidates_v1.json, song_landmarks.json; 12 translated segments in segments_def.json (2783 s, about 46.4 min).
- subs prep done: silence_full.json, segments/<seg>/original.wav and meta.json.
- subs asr: faster-whisper large-v3, 1774 s (29 min 34 s), 827 raw segments -> segments/<seg>/asr.json; log logs/asr_phase1a.log.
- subs post-asr: 865 Japanese cues -> segments/<seg>/cues_ja.json, gaps.json, ja_lists/<seg>.txt; 11 stretched gaps in logs/stretched_gaps.tsv; log logs/post_asr_phase1a.log.
- subs init-allow-gaps: allow_gaps.json, 12 generated inter-segment entries.

- zenza_intro: 0:00:00–0:00:37 (high)
- zenza_outro: 0:04:25–0:04:50 (low)
- kage_ana: 0:05:20–0:05:48 (low)
- intro: 0:22:10–0:47:58 (high)
- u1_mc: 0:52:12–0:52:26 (low)
- u4_mc: 1:05:36–1:05:51 (low)
- mc2: 1:08:53–1:11:16 (high)
- c1_mc: 1:18:32–1:18:48 (low)
- mc3: 1:22:48–1:33:42 (high)
- encore_tail: 1:45:15–1:45:52 (low)
- encore_mc: 1:50:20–1:50:38 (high)
- mc4: 1:53:40–1:57:48 (high)

## Unresolved / for Phase 1B
- Empty initial ASR: kage_ana, u4_mc, c1_mc, encore_tail, encore_mc. encore_mc (1:50:20–1:50:38) had clear speech in a base finder probe; prioritize VAD-off crops there.
- zenza_outro (0:04:25–0:04:50) contains 「目撃者公園」 at 0:04:29 and 「HKT48」 at 0:04:37, so it may be the actual kage-ana. The segment labeled kage_ana (0:05:20–0:05:48) is unconfirmed.
- Skipped for now: encore crowd chants 1:38:58–1:45:15; end greetings 2:01:30–2:07:16 (endscan needed). Finder skips are recorded only in segment_finder/candidates_v1.json.

## Early evidence
- Ishimatsu Yuina appears: member intro 0:45:12–0:45:25. 0:45:14.18 「いつもニコニコ」, 0:45:15.02 「ゆいな」, 0:45:16.52 「ゆいなだよ中学3年成人4歳の石松ゆいなです」 (middle of that line is garbled), crowd 「ゆいな」 at 0:45:21.20. Not checked by voice.
- mc3 at 1:23:47 mentions Akiyoshi Yuka; birthday talk in mc3 and mc4.

## Next
subs recover --workdir /workspace/work/hkt48_20261229_h6_mokugekisha_1230 --ver v01_raw

## Phase 1B recover + review-pack complete (2027-01-01 13:33 CET)
- subs recover --ver v01_raw: faster-whisper large-v3, 12:49:30–13:33:13 CET, 2623 s (43 min 43 s); all stages done. Checkpoints logs/recover_v01_raw.json, logs/recover_v01_raw.log; candidates logs/recover_v01_raw_candidates.tsv (302).
- Previously empty segments: encore_mc yielded 「最後までチームベースと一緒に楽しんでいきましょう」 at T0.0 (1:50:29.26–1:50:32.08), unconfirmed by T0.4; kage_ana yielded 「お疲れ様でした」 at both temperatures; u4_mc only likely subtitle hallucinations; c1_mc only a stock hallucination (auto-dropped); encore_tail fragments/cheers. Unverified.
- subs review-pack: 7 auto-dropped (5 STOCK_HALLUCINATION, 2 TINY_DISAGREEMENT), 53 merged; 256 review items incl. 14 audit/stretched. Batches review/pack_v01_raw_01.tsv–_07.tsv (40×6 + 16); decisions review/decisions_v01_raw_01.tsv–_07.tsv; automatic resolutions review/auto_v01_raw.tsv.
- Endscan 2:01:30–2:07:16: 11 hits, 16 large-v3 windows, 161 candidate rows (36 CHECK-VOICING); logs/endscan_hits.tsv, logs/endscan_candidates.json. Thank-you audit: 37 intro blocks, 13 flagged (5 MISSING_TY, 8 CHEER_PINNED); logs/recover_v01_raw_thankyou_audit.txt.
- Encore crowd-chant span 1:38:58–1:45:15 was not separately scanned; encore_tail and encore_mc were covered by dropout recovery.
- Next: verification workers fill review/decisions_v01_raw_NN.tsv (1–2 batches each), prioritizing encore_mc; then subs review-apply --workdir /workspace/work/hkt48_20261229_h6_mokugekisha_1230 --ver v01_raw. Nothing inserted.

## Phase 1B merge complete (2027-01-01)
- subs review-apply merged all 7 decision files: 865 -> 952 cues (87 added, 11 existing cues replaced).
- Removed verified stock hallucinations 「ご視聴ありがとうございました」 c0245 (0:34:09) and c0537 (0:52:20) by rerunning review-apply with review/decisions_v01_raw_hallucinations.tsv passed explicitly via --decisions, plus --force. Final: 950 cues.
- Output: versions/v01_pre_diar_cues.json (sha256 83d19335673be0d6e08f9eedb9a93ae06cc00ee3bc6ddd58e31e46b5178eef81), identical to stitched_v01_pre_diar.json (subs cues-diff: ZERO_DIFF).
- Lore: lore/lore_batch_v01.md (12 questions).
- Next: parent sends the pre-Diarizer cues to Diarizer and the lore batch to HKT Loremaster.

## Phase 2 complete — speaker hints + translation (2027-01-01)
- All 950 cues translated: versions/v01_translated_cues.json (sha256 d513f9e1743c4029ca06dbe9224a597b984b25db58af569ce4a52f5a11da2962), identical stitched_v01_translated.json.
- Start hints: phase2/v01_hinted_cues.json; overrides logs/phase2_speaker_overrides.json. Guest unsure hints below 0.60 left as Member (0:00:11, 0:00:20, 0:00:24, 0:04:37).
- Speakers: 675 medium, 33 unsure with margin >= 0.10, 29 Crowd, 213 Member.
- segments_def.json: added end_greetings 2:01:30–2:07:16.60 (53 cues). Renamed former zenza_outro 0:04:25–0:04:50 to kage_ana (2 cues); former empty kage_ana 0:05:20–0:05:48 retained as overture_unconfirmed. Segment directories moved to match; backups in phase2/. allow_gaps.json refreshed.
- en_maps/*.tsv + edits.json reproduce all 950 translated cues. Phase 3 can assemble directly from versions/v01_translated_cues.json, as on 261227; a normal subs build will tighten timings.
- subs cues-diff against versions/v01_pre_diar_cues.json: ZERO_DIFF (950 cues). Segment labels changed only.
- Phase 3: end_greetings contains intentionally skipped thank-you rounds; review holes there accordingly.
- doubts.md written. Stopped before build/gate.

## Phase 3 complete — v01 assembled, gated, cues-diff written (2027-01-01)
- Assembled directly from versions/v01_translated_cues.json into stitched_v01.json, preserving timings (logs/assemble_v01.py).
- First pregate (logs/pregate_v01_run1.log): 6 repeated-English groups, all verified as real spoken repeats and marked ritual_ok; 18 holes; 1 glossary false positive.
- Glossary: 0:00:20 「山川まりあです」 → "I'm Yamakawa Maria." is correct; まりあ matched Imamura Maria as a substring. Fixed the live /workspace/scripts/check_cues.py to ignore the full Yamakawa name for that entry only. Backup: logs/check_cues_before_phase3.py. Repo mirror assets/scripts/check_cues.py still needs updating.
- Holes: additional large-v3 crops in crops/phase3.json recovered 2 cues at 2:06:07 and 2:06:11 and added 「いやでも」 to the cue at 2:06:20 (start now 2:06:19.50). Approved the other 17 holes in allow_gaps.json; reasons in logs/phase3_approved_gaps.json, including skipped end-greeting rounds.
- Second pregate: PASS (logs/pregate_v01_run2.log).
- First gate attempt stopped before changing subtitles because the newly added end_greetings segment had no asr.json (logs/gate_v01_run1.log). Created segments/end_greetings/asr.json from existing large-v3 crops, as on 261228 (logs/phase3_end_asr.py).
- subs gate v01 --earlystart --promote: **GATE PASS**, rc=0; 952 cues, overlaps 0, LEAD 0, STUB 17, earlystart 4, empty EN 0, glossary rejects 0, speech holes 0, copy-forward 0, over-max duration 0. Log: logs/gate_v01_run2.log.
- Gate timing fixes: 2 LEADs (1:25:43, 1:26:56) and 4 thank-yous (0:30:01, 0:32:27, 0:34:32, 0:39:54); 4 FLAG_ZERO_SPEECH left unchanged. Root ASS is byte-identical to versions/v01.ass; stitched_v01.json synchronized to versions/v01_cues.json.
- cues-diff vs versions/v01_pre_diar_cues.json: exit 1, 950 → 952; 6 timing-only changes, 1 timing+JA change, 2 added, 0 removed. Output: logs/cues_diff_v01.txt (also versions/v01_cues_diff.txt).
- Next: parent sends both versions/v01.ass and versions/v01_cues.json to Diarizer for remap_v0x; keep original.wav until Diarizer signs off. Pass H remains for the later worker.
- 2027-01-01 14:25: tag-only edit after remap sign-off: 0:00:11.22, 0:00:20.42 → Yamakawa Maria, 0:00:24.25 → Tsurukawa Nachi (self-naming / same sentence; Diarizer leans 0.595/0.567/0.598). No timing/text change.

## v02 — review round 1 (2027-01-02)
- Applied review/r1/review_decisions.jsonl (43 ops) with review/v02_resolve.json: one cue deleted, one inserted at 0:34:37.27 (Kurihara Sae; existing ASR has nothing there, so JA ありがとうございます is inferred from the user's English and her identical preceding thanks). No typos found in the user's English.
- Partial review remains; publish under unreviewedShows/stages/2026/. Postmortem: POSTMORTEM.md.
- subs gate v02 --promote: PASS, 952 cues, LEAD 0, 14 STUBs. Every final time, speaker and deletion matches the export.
- Intro thank-you retimes are being handled by a separate toolkit change. Kurihara Sae thanks twice at 0:34:34 and 0:34:37 intentionally.
- Closing 2:07:03 / 2:07:08: the user's 良いお年を supersedes the earlier Loremaster reading 良いお年寄り.
- subs diar-remap --ver v02 used the existing segment audio. NEEDS DIARIZER: yes: 1 medium disagreement (0:40:45.08, user set Kurihara Sae, hint Yamauchi Yuna), 3 changed guest cues at 0:00:11.22 / 0:00:20.42 / 0:00:24.25 (the v01 tag edits), base cues warning.
