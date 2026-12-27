# 261226 KIV4 Kokoten — NOTES

## Phase 1 complete — Pass D (pre-Diarizer)
- Title: HKT48 261226 KIV4 LOD 1700 1080p DMM HD@UNITEDLAB
- Audio: /workspace/work/hkt48_20261226_kiv4_kokoten/original.wav — 7955.904 s (2:12:35.90), sha256 86c2779dd042d5492be8d9d9ab738e2f7abd5496572a723be2f32feae45c3bcd
- Handoff: /workspace/work/hkt48_20261226_kiv4_kokoten/versions/v01_pre_diar_cues.json — 903 untranslated JA cues, 0 overlaps; sha256 da1497d68a287903c5d1b88a9bf7b5385decedc9f410bb27c02c19057d524209
- Built with subs ja-cues v01_pre_diar from edits.json + inserts.tsv. Previous raw version: versions/v01_raw_cues.json (858 cues).
- Not yet sent to Diarizer or HKT Loremaster. No translation. thankyou-fix not run.

## Segments
- kage_ana: 0:00:00–0:01:52
- zenza_intro: 0:02:16–0:02:51
- zenza_song_talk: 0:05:15–0:05:37
- zenza_outro: 0:06:12–0:06:50
- radio_name: 0:15:12–0:15:48
- intro: 0:24:20–0:47:12
- u1_mc: 0:52:07–0:52:30
- u2_mc: 0:56:57–0:57:15
- mc2: 1:09:48–1:15:40
- mc3: 1:28:10–1:31:25
- encore_announcement_start: 1:37:14–1:37:35
- encore_announcement: 1:37:35–1:38:05
- encore_call: 1:42:55–1:44:05
- mc4: 1:47:38–1:55:35
- outro: 2:03:32–2:04:00
- sendoff: 2:06:52–2:08:05
- post_sendoff: 2:08:37–2:08:41
- post_show: 2:10:49–2:12:35
- Opening act: Yamakawa Maria and Tsurukawa Nachi, となりのバナナ (song approx. 0:02:50–0:06:15).
- Radio Name spoken letter: 0:15:25–0:15:43.
- Encore announcement: Ijima Riria's 100th theater performance, 1:37:15–1:38:01. Encore break 1:38:05–1:42:55 checked: crowd chants only.
- Encore hype calls: 1:43:08–1:43:28; Jounetsu Highway starts approx. 1:43:10–1:47:40 (landmark), lyrics not subtitled.
- endscan 2:08:05–2:12:35: first screen 4 hits; investigation reran the screener and found 3 different hits. Remaining first-screen spans and the final tail were checked with crops/d_final.json. Added 31 cues (1 first-timer greeting + 30 post-show talk); repetitive thank-yous skipped. Added post_sendoff and post_show to segments_def.json.

## Pass D counts
- Dropouts: 13 gaps ≥ 8 s, all cropped; speech recovered in 8, 5 left blank (silence, song tail, or hallucinations).
- Rescan: 82 candidates → 69 kept, 13 filtered (4 silence, 1 duplicate, 8 cheer). Inserted 13 cues; 4 more candidates corrected existing cues; others were duplicates, cheers, or unconfirmed.
- Thank-you audit: 11 original flags, 9 fixed, 2 false positives mid-catchphrase/call-and-response. One additional flag appeared after cleanup at 0:40:16 and was fixed. Final audit: 2 remaining flags, both false positives.
- Evidence: crops/d_gaps.json, crops/d_separated.json, crops/d_verify.json, crops/d_extra.json, crops/rescan_v01_raw.json, crops/rescan_v01_raw_confirm.json, crops/endscan.json, crops/d_final.json, crops/d_final2.json.
- Logs: logs/rescan_v01_raw_candidates.tsv, logs/rescan_v01_raw_filtered.tsv, logs/endscan.log (first screen), logs/endscan_investigate.log, logs/endscan_hits.tsv, logs/endscan_candidates.json, logs/d_final_inserts.json.
- Lore questions: /workspace/work/hkt48_20261226_kiv4_kokoten/lore_questions_v01_pre_diar.md; matched glossary: /workspace/work/hkt48_20261226_kiv4_kokoten/logs/glossary_v01_pre_diar.tsv.
- Doubts: /workspace/work/hkt48_20261226_kiv4_kokoten/doubts.md.

## Next
- Send versions/v01_pre_diar_cues.json to Diarizer and the consolidated lore questions to HKT Loremaster. Then Phase 2 (Pass E).

## Phase 2 complete — Pass E (speaker hints + translation)
- Applied Diarizer hints: `versions/v01_hinted_cues.json`. Reviewed `logs/hints_run_pronoun_audit.tsv` (216 flagged lines) and Diarizer's caveats.
- Translated all 903 cues into `versions/v01_translated_cues.json`, using `subs glossary-view --matched-only` (`logs/glossary_v01_hinted.tsv`) and all 18 Loremaster verdicts. Lore corrections are reflected in English only; Japanese and timings are unchanged.
- Speaker overrides (19):
  - 0:00:15.34 (idx 0): Member → Eguchi Kokoha — Continuous kage-ana announcement; self-identifies at 0:01:33.42.
  - 0:00:20.90 (idx 2): Member → Eguchi Kokoha — Continuous kage-ana announcement; self-identifies at 0:01:33.42.
  - 0:02:31.79 (idx 26): Member → Tsurukawa Nachi — Zenza self-introduction.
  - 0:02:33.31 (idx 27): Member → Yamakawa Maria — Zenza self-introduction.
  - 0:15:25.36 (idx 39): Member → Tanaka Iori — Radio Name reader self-introduction.
  - 0:15:29.22 (idx 40): Member → Tanaka Iori — Continuous Radio Name letter reading by Tanaka Iori.
  - 0:15:31.84 (idx 41): Member → Tanaka Iori — Continuous Radio Name letter reading by Tanaka Iori.
  - 0:15:35.62 (idx 42): Takemoto Kurumi → Tanaka Iori — Continuous Radio Name letter reading by Tanaka Iori.
  - 0:15:38.52 (idx 43): Member → Tanaka Iori — Continuous Radio Name response following Tanaka Iori's letter reading.
  - 0:15:38.98 (idx 44): Member → Tanaka Iori — Continuous Radio Name response following Tanaka Iori's letter reading.
  - 0:15:42.00 (idx 45): Member → Tanaka Iori — Continuous Radio Name response following Tanaka Iori's letter reading.
  - 0:41:32.44 (idx 368): Member → Eguchi Kokoha — Corrects her own age after saying she was 20; Eguchi is 19.
  - 0:41:46.44 (idx 374): Member → Eguchi Kokoha — Starts her own intro topic, interrupted and resumed at 0:42:08.
  - 1:12:12.16 (idx 531): Ihara Hanna → Yasui Hina — Continues Yasui Hina's own story, referring to herself as Hina.
  - 1:28:37.68 (idx 611): Member → Eguchi Kokoha — Begins the continuous story Eguchi continues in the next cue.
  - 1:49:55.96 (idx 726): Member → Morisaki Saaya — Confirms she was Izawa's conversation partner; Izawa names Saa-chan, and Saaya continues the topic.
  - 1:53:16.00 (idx 795): Member → Tachibana Kokoro — Responds as the person Han-chan passes things to; continues directly into Tachibana's next line.
  - 2:11:25.00 (idx 884): Member → Ihara Hanna — Responds directly after being addressed as Han-chan, then continues answering.
  - 2:12:11.48 (idx 897): Member → Eguchi Kokoha — Direct answer to the question addressed to Koko-chan.
- Retained: photo callback 0:25:22.60 and 0:25:23.60 as Member; 0:42:04.84 as Member; encore announcement as Member/Crowd; 0:45:55.60 Eguchi Kokoha; 2:11:54.60 Takemoto Kurumi.
- Verification: 903/903 non-empty English, valid speaker names, no Japanese or stray markup in English. `subs cues-diff versions/v01_pre_diar_cues.json versions/v01_translated_cues.json` → `ZERO_DIFF: 903 cues`; no Diarizer remap needed.
- Doubts: `doubts.md` (32 items).
- Stopped before Passes F–H. No build, gate, commit, or push. `en_maps/` was not generated; Phase 3 should build from or transfer the translations in `versions/v01_translated_cues.json`.

## Phase 3 — Passes F–H (v01 built + gated; STOPPED before commit: cues-diff not ZERO_DIFF)
- Build: `subs build` needs en_maps and would re-stitch/tighten/de-collide (418 adjacent cue pairs are < 80 ms apart, mostly touching ends), which would move verified crop times. Instead assembled v01 directly from `versions/v01_translated_cues.json` with `logs/assemble_v01.py`: toolkit `write_ass` header/style (1920x1080 Default, same as other unreviewed shows), Dialogue lines written without snap. Output `stitched_v01.json`, `versions/v01_cues.json`, `versions/v01_pre_onset.ass` (903 cues). Pre-gate cues-diff vs pre-Diarizer: ZERO_DIFF.
- ritual_ok set on 76 cues of genuine repeated stock phrases/calls (Thank you very much!, YES!, Huh?, Please support me..., Hanchaka-chan!, Amazing!, etc.) so the copy-forward check passes.
- `allow_gaps.json` written for the 18 non-speech gaps (songs, encore-break chants, end-greeting rounds, credits), based on Phase 1 crop evidence.
- Gate first failed: `segments/post_sendoff/asr.json` and `segments/post_show/asr.json` did not exist (segments added from endscan inserts). Created them from Phase 1 large-v3 crop T0.0 word timestamps (`logs/make_tail_asr.py`).
- `subs gate v01 --earlystart --promote`: GATE PASS, 903 cues, LEAD 0, overlaps 0, empty EN 0, speech holes 0, copy-forward 0, glossary rejects 0. 24 STUBs (ear-check list, mostly short thank-yous). Early-start trial: 8 flags (`logs/earlystart_v01.tsv`), not changed. thankyou-fix: 1 moved, 3 FLAG_ZERO_SPEECH (0:25:07.41, 1:29:02.40, 2:03:41.14) left unchanged.
- `subs cues-diff versions/v01_pre_diar_cues.json versions/v01_cues.json` -> DIFF: 4 changes; cues 903 -> 903 (4 time):
  - 0:01:25.53-0:01:31.33 -> 0:01:30.68-0:01:31.33 (onset LEAD fix; cue now 0.65 s; voicing shows voice 88.25-91.15, so the fix may be late)
  - 0:02:33.31-0:02:37.08 -> 0:02:34.84-0:02:37.08 (onset LEAD fix, Yamakawa Maria self-intro)
  - 0:31:02.96-0:31:06.52 -> 0:31:04.46-0:31:06.52 (onset LEAD fix, Nagano Rara)
  - 1:10:06.38-1:10:06.74 -> 1:10:06.89-1:10:08.07 (thankyou-fix MOVED)
- Stopped before commit/push as instructed. v01.ass + v01_cues.json need Diarizer remap_v0x. Nothing copied to the repo; repo still only has Loremaster's staged lore.md, glossary.json, sources note.
- Published speaker_hints.tsv will need current_tag refreshed to the v01 speaker names (Diarizer's file still has pre-hint Member tags).

## v02 — user review round
- Built directly from v01 with `logs/assemble_v02.py`: 903 → 916 cues (13 added, 22 modified, 881 unchanged). Untouched ASS lines are byte-identical. `idx` and `cue_id` are renumbered sequentially to match the v02 ASS.
- Evidence: `crops/v02_review.json` (13 windows) and `crops/v02_review_extra.json` (2 tighter windows), faster-whisper large-v3, T0.0 + T0.4, VAD off, word timestamps. Raw crops recovered all three missing spans; no vocal separation was needed.
- Resolved by the user (subtitle text already matched, left unchanged): 0:06:38 City Joho Fukuoka; 0:15:29 Takapi-san. Previous doubts and notes: `logs/v01_doubts.md`, `logs/v01_NOTES.md`.
- Ishii Ayane: catchphrase restored as call-and-response. Her third beat changes every show, so this show's third beat follows the user's ear and this show's crop; it does not need a Loremaster check. English keeps the locked glossary spelling "Ayane iro".
- 2:12:11: 「いとをかし」 is classical Japanese, Eguchi Kokoha's callback to the encore time-travel MC at 1:51:04, continued by かたじけない. Kept "How utterly charming!".
- 0:38:24: user asked "Tanaka Yuri?"; left as v01 and added to doubts because the crops disagree.
- 1:37:15–1:38:01: the nine encore-break announcement cues are now Crowd, per the user's reply to that doubt.
- Speaker tags on new cues are based on context: opening-act dialogue, Ishii's call-and-response, and Takemoto Kurumi continuing the final-song introduction. v02 needs Diarizer `remap_v0x` with both `versions/v02.ass` and `versions/v02_cues.json`.
- `allow_gaps_v02.json`: v02-specific copy with the opening-song gap ending at 0:05:08.84 and the final-song gap starting at 2:04:07.90. Original segment definitions and ASR files are unchanged.
- Gate: `subs gate v02 --earlystart --promote` → PASS; 916 cues, 0 overlaps, 0 LEADs, 0 empty EN, 0 glossary rejects. Gated `versions/v02.ass` directly, without a pre-onset pass, to preserve existing timings.
- Diff: `logs/cues_diff_v01_v02.txt` → 26 changes (11 JA, 2 time+JA, 13 added). Full diff including speaker and English changes: `logs/v02_full_diff.txt`. Postmortem: `POSTMORTEM.md`.
- No git or HKT48Subtitles changes.
