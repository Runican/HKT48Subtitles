# HKT48 250301 RESET Revival 12:30 — Working Notes

- **Title:** `HKT48 250301 RESET Revival LOD 1230 1080p DMM`
- **Audio:** `original.wav` (16 kHz mono, 7271.19 s / 2:01:11.19, sha256 `81ce72aae4d441d723e838a71b5e797b5f5340176415eeb0e855b04f01d4c57c`); `source/250301_1230.wav` identical.
- **Segments (blind finder):** intro 1040–2108; mc2 3292–3662; mc3 4466–5162; encore_call 5440–5842; mc4 6386–6696; close 6988–7022; end_greetings 7022–7180 (skip, endscan); outro 7180–7271.19.
- **Pass B:** large-v3 all segments (`logs/asr_all.log`); encore_call 0 segs, checked with 21 VAD-off crops.
- **Pass C/D (2026-12-25):** dropout crops (`crops/dropouts.json`, `dropouts2.json`), rescan (`crops/rescan_v00_pre.json`, 89 candidates), verification crops (`crops/passd*.json`, `crops/ty_check.json`), endscan + investigate + extra large-v3 crops of the first screener's hits (`crops/endscan_extra.json`).
- **JA handoff:** `versions/v01_pre_diar_cues.json` (944 cues) via `subs ja-cues` from `edits.json` + `inserts.tsv` (untouched during Passes E–G while Diarizer runs on it).
  - Dropped ghosts: intro:50 1166.12 ありがとうございます (digital silence, −70 dB); intro:119 1396.51 ご視聴ありがとうございました (cheer); intro:282 1879.71 ありがとうございました (tail of 〜だったんですよ); intro:110 ballooned Morisaki self-intro replaced by crop lines.
  - Retimed mc3:88 お話ししていきたいと思います from 4765.14 (cheer) to 4772.32–4775.32.
  - Endscan deviant line 夜の配信も見てね 7167.06–7170.76 inserted (seg label `insert`, inside the skipped sendoff span).
- **Intro thank-you audit (261223 regression prevention):** `thankyou-fix` dry-run (`--all-thankyou`, scratch JA ASS `scratch/v01_pre_diar_ja.ass`) proposed 5 MOVED and 3 FLAG_ZERO_SPEECH. **None applied** (`thankyou-fix` not run in Pass F/G): every intro `ありがとうございます` / `よろしくお願いします` cue was verified on its voiced span or ASR word times in Pass D, and the proposed moves would have pushed cues late (same regression as 261223). Log: `logs/thankyou_fix_v01_pre_diar.tsv`.
- **Passes E–G (2026-12-25):**
  - Translated all 944 cues into `versions/v01_translated.ass` and `versions/v01_translated_cues.json`.
  - Applied HKT Loremaster's 4 Pass D verdicts: Morisaki Saaya Kumamoto hometown, `脳内彩る` ("Coloring your mind—") + `RESET公演よろしくね` catchphrase, `チームKIV`, rejected `モーガーさん` clap mush (`0:22:30.74`), and `あきちゃんのお箱` (`1:18:30.46`, rejecting `あやちゃん`).
  - Trimmed **7** true overlaps (80 ms de-collide gap on `end` times of idx 26, 31, 32, 558, 591, 728, 750; all other 937 cues keep exact `v01_pre_diar_cues.json` timestamps).
  - Created `allow_gaps.json` for the 10 verified non-speech/song/sendoff/Pass-D-chant spans.
  - `check_cues.py` PASS (0 empty EN, 0 overlaps, 0 over-max-dur, 0 glossary rejects, 0 copy-forward, 0 speech holes, 0 placeholders).
  - Pending: apply Diarizer's speaker hints (and remap if needed for the 7 trimmed ends) before final delivery/publish.

## Pass H — speaker hints + v01 (2026-12-25)
- Hints: diarization/speaker_hints_full.tsv (same rows as speaker_hints_review_fullname.tsv, plus the top_candidate column that subs hints needs for unsure top-1; the review file's hint_name is literally "unsure" on unsure rows). Review file sha unchanged 2eb87b2e….
- subs hints with scratch/v01_skip.json (18 content skips) -> versions/v01.ass + versions/v01_cues.json (944 cues).
  - medium applied: 647 (324 changed, 323 confirmed provisional). unsure top-1 margin>=0.10 applied: 22 (13 changed, 9 confirmed). intro pure JA-cheer -> Crowd: 10.
  - skipped for content: 18 — Crowd catchphrase/name-call replies 76, 181, 226, 271, 572, 642; All echo 306; calling up Kurina 563; addressing Rino 627; continuous turns 348, 354 (Akiyoshi), 630 (Rino), 746, 747 (Akiyoshi), 754, 755 (Hiiro), 759 (Akiyoshi, addressed as Yuka-san), 791 (Akiyoshi song title).
  - remaining Member: 162.
- Timings: unchanged from v01_translated (only the 7 overlap end-trims vs v01_pre_diar_cues.json).
- 4 onset LEADs (0:20:08.20, 0:22:30.74, 0:34:42.00, 1:20:26.24): each cue starts on its first ASR word; the flag is an orphaned stretched first word (internal gap >= 1.5 s), not lead-in silence. silencedetect (-35 dB) shows no silence at any of the 4 starts. Not trimmed; moving starts would cut the first syllable. Gate therefore reports LEAD 4.
- Gate: subs gate v01 --no-thankyou-fix --allow-gaps allow_gaps.json --earlystart (stitched_v01.json = copy of v01_cues.json): check_cues PASS; onset LEAD 4 (see above), STUB 27 (thank-you ear-check list); earlystart 12 flags (review-only). thankyou-fix not run.
- Staged to unreviewedShows/stages/2025/HKT48 250301 RESET Revival LOD 1230 1080p DMM/ (ASS, doubts.md, NOTES.md). Not committed.
