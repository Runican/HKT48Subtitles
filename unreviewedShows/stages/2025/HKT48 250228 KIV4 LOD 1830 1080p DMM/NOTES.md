# 250228 KIV4 Kokoten — NOTES

## Phase 1 complete — Pass D (pre-Diarizer)
- Title: HKT48 250228 KIV4 LOD 1830 1080p DMM
- Status: unreviewed → unreviewedShows/stages/2025/HKT48 250228 KIV4 LOD 1830 1080p DMM/
- Audio: /workspace/work/hkt48_20250228_kiv4_kokoten/original.wav — 7257.109 s, 16 kHz mono raw, sha256 261837a2957fb5e6341ff92c9c1fb84c38fc9e953d91daffd516386307a35f39
- Handoff: /workspace/work/hkt48_20250228_kiv4_kokoten/versions/v01_pre_diar_cues.json — **929 untranslated JA cues, 0 overlaps**; sha256 **bcb6d90586a65aff5313dc017c290fdc3542da4c5386743d89982aa5d356ee8a**
- Built with subs ja-cues v01_pre_diar from edits.json + inserts.tsv. Raw version: versions/v01_raw_cues.json (910 cues).
- ASR: faster-whisper large-v3. Blind talk-segment finder used; no Kokoten stage template.
- Not sent to Diarizer or HKT Loremaster. No translation, no git changes. thankyou-fix not run.

## Segments
| Segment | Time | v01_raw | v01_pre_diar |
|---|---|---:|---:|
| radio_name | 0:08:41.00–0:09:36.00 | 4 | 6 |
| intro | 0:17:40.00–0:38:55.00 | 471 | 479 |
| u1_mc | 0:43:35.00–0:44:05.00 | 2 | 3 |
| u2_mc | 0:48:25.00–0:48:42.00 | 3 | 3 |
| u3_mc | 0:53:03.00–0:53:25.00 | 1 | 0 |
| u4_mc | 0:56:40.00–0:56:56.00 | 0 | 0 |
| mc2 | 1:01:00.00–1:07:05.00 | 150 | 154 |
| mc3 | 1:19:25.00–1:21:20.00 | 40 | 40 |
| encore_call | 1:31:15.00–1:31:58.00 | 0 | 3 |
| mc4 | 1:36:12.00–1:43:35.00 | 168 | 170 |
| outro | 1:51:34.00–1:52:40.00 | 21 | 21 |
| sendoff | 1:55:48.00–1:56:32.00 | 5 | 5 |
| post_show | 1:59:02.00–2:00:57.10 | 45 | 45 |

- Kage-ana: not present in the recording's detected speech. The recording opens with the overture and first song; fan reports in baseline lore.md name Oba Risaki as kage-ana.
- Zenza/guests: none detected in the audio.
- Post-show: present, 1:59:02–2:00:57.1 (45 cues).
- u3_mc and u4_mc contain no verified speech. u3_mc's only raw cue was the hallucinated 「ご視聴ありがとうございました」 and was dropped.

## Pass D counts
- Long gaps: 13 gaps ≥ 8 s, checked in 15 crops (logs/cue_gaps.json, crops/d_gaps.json). Recovered the Radio Name wave call (2 cues) and encore hype calls (3 cues); extended the send-off thank-you. Remaining gaps were cheers, song audio, repetitive greetings or hallucinations.
- Additional medium gap: inserted 1 thank-you in u1_mc after voicing and a confirming crop.
- Rescan: 316 windows; 80 candidates → 58 kept, 22 filtered (7 silence, 4 duplicate, 11 cheer). Inserted 15 cues from rescan evidence, including Izawa's 「ふー」, which had been filtered as a cheer but is part of her catchphrase. Several existing cues were corrected, notably Saaya's and Oba's catchphrases.
- Thank-you audit: initial 29 intro blocks, 4 CHEER_PINNED flags. Moved 3 thank-yous later; dropped 1 cheer-pinned duplicate (Izawa, whose next cue begins with the thank-you). Final audit: 37 blocks, 1 flag at 0:28:15.90 (newly inserted Saaya thank-you), retained because both final crop temperatures and voicing support that position.
- Endscan: scanned 1:56:32–1:59:02 between sendoff and post_show. 3 hits, 4 large-v3 investigation crops; only repetitive thanks and goodbyes found. 0 cues inserted.
- Total changes: 910 raw + 21 inserts − 2 dropped = 929. edits.json: 36 entries (9 timing-only, 25 text corrections with or without timing changes, 2 drops).
- Confirmation batch: 48 of 70 windows completed in crops/d_verify.json. The batch was stopped early to wrap up; remaining windows are listed in logs/d_verify_windows.txt. Later candidates were judged from the existing rescan T0/T0.4 crops or left in doubts.md.
- Evidence: crops/d_gaps.json, crops/rescan_v01_raw.json, crops/rescan_v01_raw_confirm.json, crops/d_verify.json, crops/endscan.json; logs/voicing_initial.txt, logs/voicing_medium_gaps.txt, logs/thankyou_audit_initial.txt, logs/thankyou_audit_v01_pre_diar.txt, logs/endscan_hits.tsv, logs/inserts_v01_pre_diar_sources.tsv.
- Matched glossary: /workspace/work/hkt48_20250228_kiv4_kokoten/logs/glossary_v01_pre_diar.tsv.
- Lore questions: /workspace/work/hkt48_20250228_kiv4_kokoten/lore_questions_v01_pre_diar.md (23 questions).
- Doubts: /workspace/work/hkt48_20250228_kiv4_kokoten/doubts.md.

## Next
- Send versions/v01_pre_diar_cues.json to Diarizer and the consolidated lore questions to HKT Loremaster. Then Phase 2 (Pass E).

## Phase 2 complete — Pass E (speaker hints + translation)
- Applied Diarizer hints with the requested command: `versions/v01_hinted_cues.json` (684 changed, 245 kept, 0 unmatched). That review TSV has no `top_candidate` column, so `subs hints` was also run on `diarization/speaker_hints_full.tsv` into `logs/v01_hinted_full.json` (tag `full`). This applied 32 additional unsure top-1 hints with margin ≥ 0.10, preserving Crowd cheers. The translated file builds on that full result.
- Reviewed `logs/hints_run_pronoun_audit.tsv` (230 flagged lines), `logs/hints_full_pronoun_audit.tsv` (233 flagged lines), and Diarizer's caveats.
- Translated all 929 cues into `versions/v01_translated_cues.json` (sha256 f91d2c2470a3b57fa3bfe679dde305e9b2c2f8ce510a19bb76e1e1bac9ffb142), using `subs glossary-view --matched-only` (`logs/glossary_v01_hinted.tsv`) and all 23 Loremaster verdicts. Lore corrections are reflected in English only; Japanese and timings are unchanged.
- Speaker overrides (32), relative to the full-hints result:
  - 0:17:54.25 (idx 8): Fukui Karen → All — Standard unison group greeting completing Jitoe Nene's opening call: HKT48 Team KIV.
  - 0:19:56.62 (idx 40): Member → Crowd — Audience echo of Akiyoshi's catchphrase after she asked the audience to repeat it.
  - 0:20:04.06 (idx 43): Member → Crowd — Audience name call immediately following Akiyoshi's self-introduction, before her thank-you.
  - 0:22:02.37 (idx 93): Kuriyama Rina → Crowd — Audience response in Eguchi Kokoha's look-for-Koko catchphrase; Diarizer also dropped this cue as a cross-speaker outlier.
  - 0:22:04.57 (idx 94): Member → Eguchi Kokoha — Eguchi Kokoha's own answer in her locked look-for-Koko catchphrase.
  - 0:22:14.89 (idx 99): Member → Crowd — Audience name call immediately following Eguchi's self-introduction, before her thank-you.
  - 0:23:32.76 (idx 131): Member → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:25:11.01 (idx 169): Member → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:26:12.55 (idx 192): Member → Crowd — Audience response to Fukui Karen's angel-like little devil catchphrase call.
  - 0:27:04.36 (idx 209): Member → Crowd — Audience name call during or immediately after the member's self-introduction, before her thank-you.
  - 0:27:13.32 (idx 214): Izawa Miyu → Crowd — Audience name call during or immediately after the member's self-introduction, before her thank-you.
  - 0:28:05.32 (idx 234): Member → Crowd — Audience call completing Morisaki Saaya's catchphrase, before her thank-you.
  - 0:28:12.83 (idx 238): Izawa Miyu → Crowd — Audience name call during or immediately after the member's self-introduction, before her thank-you.
  - 0:29:50.72 (idx 280): Member → Crowd — Audience response in the member's call-and-response catchphrase.
  - 0:29:52.90 (idx 282): Member → Crowd — Audience response in the member's call-and-response catchphrase.
  - 0:30:00.21 (idx 287): Member → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:30:46.54 (idx 305): Fukui Karen → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:32:10.64 (idx 332): Member → Crowd — Audience response in the member's call-and-response catchphrase.
  - 0:32:22.58 (idx 339): Izawa Miyu → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:33:17.04 (idx 358): Member → Crowd — Audience response in the member's call-and-response catchphrase.
  - 0:33:27.29 (idx 363): Member → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:34:14.86 (idx 379): Member → Crowd — Audience response in Tachibana Kokoro's call-and-response catchphrase.
  - 0:34:18.72 (idx 381): Member → Crowd — Audience response in Tachibana Kokoro's call-and-response catchphrase.
  - 0:34:25.34 (idx 384): Tanaka Iori → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:35:12.79 (idx 399): Member → Crowd — Audience name call immediately following the member's self-introduction, before her thank-you.
  - 0:36:58.70 (idx 438): Member → Crowd — Audience name call immediately following Kuriyama's self-introduction, before her thank-you.
  - 0:37:50.05 (idx 458): Member → Crowd — Audience name call immediately following Tanaka's self-introduction, before her thank-you.
  - 0:38:09.47 (idx 466): Member → Tanaka Iori — Completes Tanaka Iori's continuous sentence about loving Setsubun.
  - 1:05:56.65 (idx 617): Member → Tachibana Kokoro — Announces her own turn to describe Karen-ren and continues directly into the next cue.
  - 1:06:50.77 (idx 640): Member → Crowd — Pure audience cheer in response to the hype call.
  - 1:39:29.42 (idx 773): Member → Akiyoshi Yuka — Completes Akiyoshi Yuka's preceding sentence asking to be admired for dancing or singing.
  - 2:00:37.98 (idx 921): Member → Imamura Maria — Completes Imamura Maria's continuous sentence about performing Souiu Koto February.
- Retained: 0:08:43.48 Sakamoto Erena; 0:24:36.17 Jitoe Nene; 0:29:22.76 Takemoto Kurumi; 0:34:10.56 Member; 1:59:55.98 Imamura Maria and 2:00:00.02 Jitoe Nene. All are noted in doubts.md.
- Verification: 929/929 non-empty English, consistent text/en/text_en fields, valid speaker names, no Japanese or stray markup in English, 0 overlaps. `subs cues-diff versions/v01_pre_diar_cues.json versions/v01_translated_cues.json` → `ZERO_DIFF: 929 cues`.
- Doubts: `doubts.md` (66 items).
- Stopped before Passes F–H. No build, gate, or git changes. `en_maps/` was not generated; Phase 3 should build from or transfer the translations in `versions/v01_translated_cues.json`.

## Phase 3 — Passes F–H (v01 built + gated; not committed, not copied to repo)
- Build: `subs build` needs en_maps and would re-snap times (523 adjacent cue pairs are < 80 ms apart). Assembled v01 directly from `versions/v01_translated_cues.json` with `logs/assemble_v01.py`: toolkit `write_ass` header/style (1920x1080 Default, same as 261226), Dialogue lines written without snap. Output `stitched_v01.json`, `versions/v01_cues.json`, `versions/v01_pre_onset.ass` (929 cues). Pre-gate cues-diff vs pre-Diarizer: ZERO_DIFF.
- ritual_ok set on 129 cues of genuine repeated stock phrases/calls (Thank you very much!, Yay!, That's right., Please support me..., name calls, etc.).
- `allow_gaps.json`: 12 verified non-speech gaps (overture/songs, Radio Name song continuation, encore-break chants, end-greeting rounds backed by Phase 1 d_gaps/endscan). Photo-time gaps in intro are >= 89% silence, so no entry needed.
- Every talk segment already had `segments/<seg>/asr.json` (encore_call ASR is empty; its 3 cues came from gap crops), so no crop-built ASR was needed.
- First gate run crashed in thankyou-fix: `/workspace/.venv` has no torch/denoiser. Reran with `PYTHONPATH=/workspace/work/_research/thankyou_onset/pydeps:/workspace/work/_research/overlap_sep/.venv_sep/lib/python3.13/site-packages` (existing installs; nothing installed or changed).
- `subs gate v01 --earlystart --promote`: GATE PASS, 929 cues, LEAD 0, overlaps 0, empty EN 0, over-max 0, speech holes 0, copy-forward 0, glossary rejects 0, ASS placeholders 0. 30 STUBs (ear-check, mostly short thank-yous). thankyou-fix: 0 moved, 2 FLAG_ZERO_SPEECH (0:27:17.01, 0:35:09.90) left unchanged; crops/voicing show speech at both. Promoted root ASS is byte-identical to versions/v01.ass.
- Onset LEAD fixes (2), both checked with voicing + large-v3 crops (`crops/phase3_timing.json`, `logs/voicing_phase3.txt`) and kept:
  - 0:37:41.62-0:37:46.89 -> 0:37:44.09-0:37:46.89 (Tanaka Iori 「はい誕生日は…」): 2261.3-2263.0 is the crowd イェーイ; both crop temperatures put はい at 2264.28. Not clipped.
  - 1:39:46.28-1:39:52.63 -> 1:39:49.57-1:39:52.63 (Eguchi Kokoha 「後半組は…」): 5984-5988.6 is crowd イエーイ; T0.0 starts the line at 5989.84, T0.4 stretches 後 back to 5988.58 over the cheer tail. Not clipped.
- Early-start trial: 2 flags (`logs/earlystart_v01.tsv`), not changed.
  - 0:31:16.21 Izawa Miyu 「すいませんマリアさんと行って」: crops put 「あ、あ、あ、すいません」 from 1875.50 and the line from 1877.62; start may be ~1.4 s early.
  - 1:02:12.56 Fukui Karen 「モノマネ担当、」: the cue covers unsubtitled replies 「え!?当てた?当てた?」 (3732.2-3734.06), 「当てた?」/「確かに」 (~3734.1-3734.9); 「モノマネ担当」 itself starts ~3736.04. Phase 1 d_verify crop had heard 当てた? too. Left for review (inserting would change cue count/timing).
- Spot-check: header OK; radio_name, intro, mc2, mc3, mc4, outro, post_show read correctly; the closing song is named in post_show (「そういうことフェブラリー」 -> Souiu Koto February), the outro only says 「あの曲」. All speaker names are full cast names or Member/Crowd/All; 0 Japanese characters in EN; ASS matches cues JSON.
- `subs cues-diff versions/v01_pre_diar_cues.json versions/v01_cues.json` -> DIFF: 2 changes; cues 929 -> 929 (2 time), both onset LEAD fixes above. Diarizer remap_v0x is needed before publishing.
- Nothing copied to HKT48Subtitles; no git add/commit/push; no agent messages.
