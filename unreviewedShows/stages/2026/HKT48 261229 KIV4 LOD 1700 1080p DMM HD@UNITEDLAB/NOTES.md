# 261229 KIV4 Kokoten — NOTES

- Title: HKT48 261229 KIV4 LOD 1700 1080p DMM HD@UNITEDLAB
- Audio: original.wav sha256 febdc37c3ae06f9fabe63b07d1cf653daa0ed6d9c7c5c13d70f90e4c088dbd30 (verified), 7811.9 s
- No KIV4 stage template exists in assets/hkt48/stage_templates/ and subs.json has none, so `subs find-segments` ran energy-only (candidates_v1.json, 14 low-confidence islands).
- Review: chroma alignment to 261226 same-stage audio (segment_finder/align_prev.json; offset -134 s early, -144, -166 mid, -191 mc4, -219 late), low-band energy runs, and faster-whisper base probes (segment_finder/review_base_probes.jsonl). Finder missed radio_name, u2_mc, zenza_outro; false island 0:05:25-0:06:00 (song lyrics).
- segments_def.json written (16 slots).

## Phase 1A
- prep done; large-v3 ASR 13:00:41–13:27:58 CET = 1637 s (27.3 min).
- ASR returned 0 segments for zenza_outro, radio_name, encore_break, end_greetings (VAD) — left for recover.
- post-asr: 876 JA cues. init-allow-gaps: 12 entries.
- Next: subs recover --workdir . --ver v01_raw

## Phase 1 end
- Applied all nine review decision files with `subs review-apply --workdir . --ver v01_raw --decisions review/decisions_v01_raw_01.tsv ... _09.tsv`, which also merged, sorted and de-overlapped the cues: 959 cues (84 inserted) in `versions/v01_pre_diar_cues.json`; `stitched_v01_pre_diar.json` is identical. No overlapping cues and no cue edited twice.
- Empty initial ASR: recovery had already run VAD-off large-v3 crops over all four segments. zenza_outro (4 cues) and radio_name (11 cues) contain recovered speech. encore_break is mostly crowd encore chants (kept the 1:35:10 hype call). end_greetings is mostly repetitive thanks (kept three New Year/specific greetings). Fresh crops: `crops/p1_empty_segments_tail.json`, `crops/p1_empty_segments_greetings.json`; no additional cues.
- Doubts draft: `doubts.md`. Lore batch: `lore/lore_batch_v01.md`. Handoff messages: `review/handoff_passd_v01.md`, `lore/handoff_lore_v01.md`.
- Next: parent sends Pass D handoff to Diarizer and lore batch to HKT Loremaster.

## Phase 2/3 (v01)
- tl-pack from versions/v01_pre_diar_cues.json (all Member), 35 batches translated, tl-apply: 959 translated, 9 JA corrections from Loremaster (0:03:12, 0:13:13, 0:26:40, 0:26:42, 0:40:45, 1:07:32, 1:07:49, 1:59:54, 2:06:46). Draft key drift (keys 659 and 939 missing) fixed before apply; 0:40:13 EN set to "Thank you for watching."
- subs build v01: 959 cues. allow_gaps: 19 verified holes approved (song boundaries, sendoff pauses, repetitive end-greeting rounds) via tl/verified_gaps.tsv.
- Gate #1 FAIL copy-forward on genuine repeated stock lines; marked ritual_ok (repeated よろしくお願いします / 盛り上がって / 漢字一文字 / 幸? / 私?). Gate PASS.
- thankyou-retime --apply: 1 CHEER_PINNED cue, 0 MOVE, 1 DELETE suggestion (0:35:06). Re-gate PASS.
- Pass D hints applied with subs hints (tl/hints/v01_hinted.json) and written with subs set (tl/hints/v01_speaker_edits.tsv). 10 hint rows unmatched because onset shifted starts; matched by index: 5 medium applied, 5 unsure below margin stay Member. Guest unsure top-1 below cos 0.60 left Member (9 cues). Overrides: 0:39:30 Ihara Hanna; 0:00:18 Tsurukawa Nachi; 0:00:21 Yamakawa Maria; Rokusate lines Imamura Maria (two すごい! reactions at 1:46:48/50 left Member).
- stitched_v01.json had 3 stale pre-onset starts (416, 883, 884); synced to v01_cues.json (backup tl/hints/stitched_v01_before_sync.json).
- Pitfall: re-gate regenerates v01.ass from v01_pre_onset.ass, which still has all-Member names, wiping ASS speakers. Re-applied speakers with subs set after the last gate; do not re-gate v01 without updating pre_onset names. Final v01.ass sha256 2e0d7820d7c757065683d3f8c68a1530de6844f937efca872469ff20e5139e47.
- diar-remap --ver v01 --from passd: NEEDS DIARIZER: yes (3 medium disagreements, 6 promotions, 17 demotions, 17 retimed overlap flags, 1 weak overlap flag, 15 changed guest cues). Not sent (no agent messages).
