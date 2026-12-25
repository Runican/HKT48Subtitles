# 261224 KIV4 Kokoten — NOTES

## Pass D wrap (v01_pre_diar)
- versions/v01_pre_diar_cues.json: 1110 cues (raw 1041). Built by logs/build_pre_diar.py from finished crops only; no new ASR.
- opening_act: 山川マリア name fix; mid-song spoken skit 2:57.6–3:20.4 incl. メリークリスマス; 4:20.06 show-start announcement; 4:29.18 チェックしてね. Sung lyrics not subtitled. シティ情報Fukuoka not heard.
- u2_sketch: recovered クリスマスイブに起きた奇跡、どんな奇跡?
- Dropped ghosts: 0:23:54.18 イチャキは? (silence), 0:24:54.47 お願いします (dup, prob 0.01), 0:25:28.63 よろしくお願いします。 (dup tail), 1:07:47.80 duplicate で、りりたんは?.
- thankyou-fix NOT applied. 0:40:40.55 thank-you moved to voiced 0:40:41.00–0:40:42.10.
- endscan deviant: 良いメリークリスマスを 2:20:18.50, メリークリスマス 2:20:22.40, メリークリスマスイブ x2 2:20:44.54/2:20:46.10. またねー 2:19:22.62 not added (T0.4 reads ありがとー).
- Overlaps: 0. Only true overlaps trimmed (7 small end trims).
- Stopped before Pass E. Not yet sent to Diarizer.

## Passes E–G (v01_translated)
- Built `versions/v01_translated.ass` (1920×1080 Default style) and `versions/v01_translated_cues.json` (1,110 cues).
- All 1,110 cue timings are 100% identical to `v01_pre_diar_cues.json` (`v01_pre_diar_cues.json` untouched; `thankyou-fix` not run; 0 overlaps).
- `allow_gaps.json` created for all 23 verified non-speech/song/applause/roulette/instrumental/sendoff gaps.
- `check_cues.py` (`--ass`, `--glossary`, `--silence`, `--allow-gaps`): **PASS** (`empty_en=0`, `over_max_dur=0`, `overlap_flags=0`, `copyforward_groups=0`, `topic_only_flags=0`, `speech_holes=0`, `ass_empty=0`, `ass_placeholders=0`, `glossary_rejects=0`, `markup_tags=0`).
- `doubts.md` written with 10 concise ASR/ear-check items. Waiting on Diarizer speaker hints before final `v01` merge and commit.

## Speaker application + v01 (staged, not committed)
- Hints: diarization/speaker_hints_full.tsv (1110 rows, matched by start). Rules: medium/high applied (725), unsure top-1 margin >= 0.10 applied (43), intro pure JA-cheer unsure -> Crowd (13). thankyou-fix not run.
- Content overrides: 0:00:21.27 Tsurukawa Nachi, 0:00:24.64 Yamakawa Maria (self-intros); opening_act 0:02:59.44 + 0:03:11.00 Tsurukawa Nachi, 0:03:11.94 Yamakawa Maria (skit turns); 0:04:29.18 All (both say チェックしてね); crowd name/catch replies 0:30:26.78, 0:31:18.65, 0:32:17.00, 0:34:53.66, 0:39:06.68 -> Crowd; u2_sketch 0:53:06.32 どんな奇跡? -> Member; mc2 1:06:35.20 -> Yasui Hina, 1:07:44.96 -> Yasui Hina; mc5 1:57:47.25 クリスマス? -> Crowd; 2:01:40.54 -> Imamura Maria; 2:04:49.07 -> Kuriyama Rina; 2:07:38.87 -> Izawa Miyu. Cheer-cleared member closings kept their member (0:24:30.89 Takemoto Kurumi; 0:33:35.76 Eguchi Kokoha by continuous turn).
- Intro group photo 0:22:57-0:24:18: no line clearly spoken by Yamakawa Maria or Tsurukawa Nachi; main-cast hints kept, unclear lines stay Member.
- 0:40:25.05 メリークリスマスイブ kept Morisaki Saaya (medium; her call sequence third beat).
- Timings identical to v01_pre_diar_cues.json (0 diffs).
- Gate: check_cues PASS; onset_gate LEAD 9 / STUB 37. All 9 LEADs checked against word times + 100 ms RMS: audio stays at speech level across the orphaned-first-word gap (stretched first words), except 1:57:49.03 which has a ~0.3 s dip right at onset then continuous speech. Timings left unchanged per the identical-timing rule. Early-start trial: 21 flags (logs/earlystart_v01.tsv), review-only.

## v02 review fixes (not committed)
- Base: versions/v01.ass / v01_cues.json. thankyou-fix not run. Not committed or pushed; v02.ass + v02_cues.json still need Diarizer remap_v0x.
- Applied all 9 user items. 1110 -> 1119 cues (deleted 1 applause thank-you; inserted 6 Radio Name lines, 2 Jounetsu Highway lines, 2 outro echoes).
- Radio Name 0:13:13.44-0:13:32.52, speaker Takemoto Kurumi. Letter sender left as "Masha-san" (doubt).
- Jounetsu Highway spoken start 1:37:54.66-1:37:59.82, speaker Member.
- Hina 1:42:37.80 "You just heard \"Jounetsu Highway.\""
- 2:05:32.80 "Killer pass!" Akiyoshi Yuka, per user ear + Loremaster キラーパス.
- Intro thank-you retimes: Akiyoshi 0:25:07.22->0:25:11.15 and 0:25:20.79->0:25:19.51; Kuriyama 0:26:04.84->0:26:08.35; Eguchi 0:32:17.98->0:32:21.00; Nagano 0:34:54.74->0:34:55.55 and 0:35:02.42->0:35:01.55. Akiyoshi 0:25:01.96 left.
- allow_gaps.json: added 8251.34-8262.91 applause after the deleted close thank-you.
- check_cues v02: PASS, overlap_flags=0.
- subs gate v02 --no-thankyou-fix: check_cues PASS, LEAD 9. Same 9 LEADs as published v01 (stretched first words, previously ear-checked). Not moved.
- Evidence: crops/v02_radio.json, crops/v02_misc.json, crops/v02_ty.json, crops/v02_ty2.json, logs/sep/ (htdemucs vocals, on-demand), logs/v02_sep_asr.log.
