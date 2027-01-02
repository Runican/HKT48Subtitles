# 250224 H6 — checkpoints

## Phase 1A
- Blind finder: segment_finder/candidates_v1.json (mokugekisha). Reviewed map: segment_finder/candidates_v2.json and segments_def.json; prep done for 19 segments (81.3 min).
- Finder misaligned the second half: Inochi no Imi was at 1:31:50, actual encore break around 1:37–1:45. Added unit_mc (1:04:26.5–1:08:24.5), birthday_video (1:37:15–1:41:00, very quiet audio), encore_tail (1:44:20–1:45:01.5), and joined the birthday section into mc4 (2:05:56–2:29:28).
- Finder proposed duplicate segment names; wrote unique suffixed names.
- End greetings 2:33:10.5–2:38:33.1 remain skipped for endscan.
- Phase 1A complete (2027-01-02 18:48 CET): large-v3 ASR exited 0, 19/19 segments, 2760 s (46 min), logs/asr_1a.log. post-asr wrote 1612 JA cues (logs/post_asr_1a.log); init-allow-gaps wrote 18 inter-segment entries to allow_gaps.json.
- Empty ASR: A_mc_1, A_mc_2, B_mc_4, B_mc_5, encore_tail. Post-ASR lists 26 gaps ≥8 s; details in logs/post_asr_1a.log. Largest: birthday_video 0–123.31 s relative (very quiet audio).
- Stopped after Phase 1A. Next: subs plan --phase 1b-pack (recover --ver v01_raw, then review-pack).

## 2027-01-02 20:00 CET — Phase 1B recovery + review pack (v01_raw)
- recover (large-v3) done: 323 candidates, nothing inserted (logs/recover_v01_raw_candidates.tsv). First run exited at endscan investigate with VM BUSY; resumed from checkpoint after vmcheck was free.
- thankyou-audit: 27 intro blocks checked, 9 flagged (6 CHEER_PINNED, 3 MISSING_TY).
- review-pack: 7 batches (review/pack_v01_raw_01.tsv–07.tsv), 259 review items; 8 auto-dropped, 66 merged (review/auto_v01_raw.tsv).
- Next: verification of review batches (1–2 per worker), then review-apply. No batch opened or verified yet.

## 2027-01-02 20:07 CET — 1b-verify-07
- Filled review/decisions_v01_raw_07.tsv (r241–r259): 9 keep, 8 drop, 1 replace-text, 1 retime. Evidence: crops/verify_07.json (large-v3). Not applied; stopped before review-apply.
- Doubts: 2:36:12 もう早みんな (kept; unclear wording); 2:36:13.80 いた (dropped; follow-up crop did not hear it); 2:36:25.40 行くぞー! (dropped; passes disagree, follow-up heard only thanks); 2:36:48.44 メリーお誕生日おめでとう (kept; unusual メリー, though all passes agree); 2:37:04–07 possible missed speech inside r256 (one pass heard 最初は分かったね; others stretched 最高で); 2:37:15–20 dropped ほぉほぉ and クソ (weak/inconsistent ASR, some voice detected).

## Phase 1B verification — batches 01–02 (2027-01-02 20:08 CET)
- Filled review/decisions_v01_raw_01.tsv and review/decisions_v01_raw_02.tsv (80 items), using existing recovery crops, voicing and glossary. No additional crops: VM remained busy with parallel workers.
- Batch 01: keep 7, drop 27, replace-text 3, retime 3. Batch 02: keep 12, drop 14, replace-text 11, retime 3. Not applied.
- Dropped r009–r017 as song lyrics in low-confidence A_mc_1–3 windows; existing English fragments c0010/c0011 nearby were left untouched.
- Doubts: 0:03:50–0:04:10 unclear opening audio (dropped); 0:04:33–0:04:40 possibly untranscribed speech before HKT48 call; 0:23:38 counting 3 vs 2; 0:23:45 next-pose timing; 0:27:02 kept 嬉しい despite weak voicing; 0:27:59 Ikuno vs いくぞー; 0:28:02 existing よろしくお願いします vs ありがとうございます; 0:30:22 missing Toyonaga thank-you; 0:32:25 continuation 本当に、だからなん; 0:32:58 Kurihara thank-you timing; 0:34:10 crowd call; 0:34:35–0:35:03 imitation crosstalk; 0:35:30 dropped thank-you; 0:35:38 Morisaki thank-you timing; 0:36:49 Hijirin call; 0:39:46 dropped unclear line; 0:39:57 Ichimura thank-you.
- Stopped after verification; next for parent: remaining verification batches, then 1b-apply.

## 2027-01-02 20:08 CET — 1b-verify-05-06
- Filled review/decisions_v01_raw_05.tsv (keep 7, drop 19, replace-text 11, retime 3) and review/decisions_v01_raw_06.tsv (keep 13, drop 22, replace-text 5, retime 0). Stopped before review-apply. Follow-up large-v3 crops: crops/verify_05_06.json.
- Doubts: 1:56:59–1:57:14 loud cheering with inconsistent speech ASR; dropped r165–r167. 2:00:02 kept え、ちょっと; alternate decode 誰. 2:02:18 kept シルトレン; possibly チルドレン, differing decodes. 2:04:57–2:05:00 dropped r195/r196; decodes disagree. 2:06:01 dropped ありがとうございました; only loud unvoiced audio. 2:28:28 dropped r204; 会場 拍手 vs ありがとうございます over applause. 2:33:27 changed r210 to 係員のご案内があるまで; one decode still heard おがえない. 2:35:08 kept 嬉しい; alternate decode was a low-confidence ありがとう.
- Boundary: r161 retimed to 1:56:37.21–38.09; previous-batch r160 covers 1:56:36.13–37.43.


## 2027-01-02 20:13 CET — Phase 1B verification 03–04
- Filled review/decisions_v01_raw_03.tsv (r081–r120: 7 keep, 25 drop, 7 replace-text, 1 retime; +5 extra rows) and review/decisions_v01_raw_04.tsv (r121–r160: 16 keep, 17 drop, 6 replace-text, 1 retime; +1 extra row). Follow-up large-v3 crops: crops/verify_v01_raw_03_04.json. review-apply not run.
- Removed stretched fragment c0461; removed likely stock-hallucination cues c0885 and c0886. Split c0879 into three cues using original word timings.
- Doubts: 0:41:27 cheer-pinned c0424 left unchanged (later thank-you c0425 exists); 0:43:19–0:43:29 wording 反対になった, thank-you; 1:05:21–1:06:01 crosstalk; 1:21:53 dropped unclear reply; 1:22:30 ice cream vs 愛してる; 1:38:30–1:38:57 birthday narration name/wording; 1:40:40 end of birthday video; 1:44:40 encore chant dropped; 1:54:57–1:55:57 birthday speech; 1:56:07–1:56:37 birthday song and 馬だ.
- Next: remaining verification batches, then subs review-apply.
- Correction 03–04: r160 retimed to 1:56:36.13–37.21 with 馬って感じで, ending where batch 05 starts r161 あれじゃない?. Batch 04 final pack counts: 16 keep, 16 drop, 6 replace-text, 2 retime, plus 1 extra row.

## 2027-01-02 20:15 CET — Phase 1b-apply
- review-apply (all 7 decision files): 1718 cues, 109 inserted, 5 timing adjustments -> versions/v01_pre_diar_cues.json.
- Initially empty segments remain empty; existing recovery crops cover all five windows, so no new crops ran. A_mc_1 and A_mc_2: song lyrics, dropped. B_mc_4 and B_mc_5: only stock hallucinations / weak fragments, dropped. encore_tail: inconsistent chant or stock hallucination; dropped.
- Wrote lore/lore_batch_v01.md (14 questions, including all requested ASR name readings), review/handoff_passd_v01.md and lore/handoff_lore_v01.md. Nothing sent.
- Stopped after 1b-apply; not translated. Next for parent: send both handoffs.

## 2027-01-02 20:31 CET — Phase 2 translation
- Packed with explicit --cues versions/v01_pre_diar_cues.json because Diarizer had not delivered final hints yet (Diarizer was still running overlap detection). Phase 3 must apply final Pass D hints and audit pronouns.
- Filled tl/v01/ (53 batches); subs tl-apply --ver v01 wrote versions/v01_translated_cues.json and stitched_v01_translated.json: 1717 translated, 1 skipped, 111 speaker tags, 95 JA corrections; 73 locked-term warnings (full log: tl/v01_apply.log).
- Stopped before build/gate.
Phase 2 doubt candidates:
- 1:38:30 wrote 24歳 from the committee script; ASR heard 24回.
- 0:43:19 Aichi is provisional; preceding みんなの反対になった is unknown.
- 1:55:37–1:55:43 candle-blowing wording unknown; translated cautiously.
- 1:56:08 "Happy birthday, dear Aichi" is provisional; 1:53:17–19 尊重! rendered as 村長! (provisional).
- 2:02:15–18 エイチからね rendered as あいちーからね (provisional).
- 0:03:49 せーに; 0:18:25 isolated "by H."; 0:24:37 チューエンゴロビー (translated as lobby).
- 0:27:53 Ikuno's 福岡県新市; 0:34:06 Ihara's ちょうとうちょくちょいない; 0:35:16–21 Morisaki's call request; 0:38:03 Ito's トークと写真; 0:42:00 Shibui's catchphrase.
- 0:29:41 onward 鞘ちゃん/沙耶ちゃん mostly translated as Sae-chan (Kurihara); 2:00:14 沙耶 may instead be Morisaki Saaya. Recheck.
- 0:32:05–10, 0:36:56, 2:07:56, 2:08:22 愛知る/愛知ってしまう treated as a coined verb for Aichi's slip-ups; original JA retained. 2:29:02 愛知りながらも similarly unclear.
- 0:53:37–0:58:31 B_mc segments look like song lyrics; translated rather than dropped.
- 1:05:00–1:06:17 unit_mc crosstalk, including エンジン, サイミーチャー, 能上の娘.
- 1:20:54 女性で似てる; 1:21:56 Reia line; 1:28:02 一村五天.
- 1:31:49 closing song 命の意味 romanized as *Inochi no Imi*; title not verified.
- 1:53:49 二階公園 rendered as second show; 1:54:43 バイオリン.
- 1:56:40–41 ボリューム検索 and ねじばんのやつだ (possibly 掲示板); 1:56:58 あいちらないでよ.
- 2:02:07 ディック候補; 2:04:30 onward and 2:05:18–28 動物圧 unclear.
- 2:17:54 skipped ご視聴ありがとうございました as likely stock hallucination; restore if spoken.
- 2:19:40–54 ご規制 rendered as 5th gen; check.

## 2027-01-02 20:45 CET — Phase 3 build and gate
- Applied Pass D hints with subs hints (tl/hints/v01_skip.json, tl/hints/v01_hinted.json) and wrote them before build with subs tl-apply --force --draft tl/hints/v01_draft.tsv. Pronoun audit: fixed 0:36:18 and 0:37:33.
- subs build v01: 1717 cues. Pregate: marked 32 genuine repeated cues ritual_ok; approved 17 verified holes (allowed gaps in allow_gaps.json). Rerun pregate PASS.
- Gate #1 PASS; gate #2 PASS and promoted. Final ASS and versions/v01_cues.json match line by line: named 1375, Member 321, Crowd 21. The 24 closing-greeting cues outside segments_def caused no gate error.
- UNRESOLVED: thankyou-retime --apply moved 0:32:58.73 → 0:33:01.44 (Kurihara Sae) and 0:35:38.30 → 0:35:41.07 (Morisaki Saaya). The re-gate rebuilt from versions/v01_pre_onset.ass and reverted both in the promoted ASS and versions/v01_cues.json. stitched_v01.json still records the new times.
- Stopped after step 5. No remap, no messages. Doubts in doubts.md.

## 2027-01-02 20:49 CET — Thank-you retimes restored
- Resolved the reverted thank-you retimes with the fixed toolkit. Ran subs vmcheck (VM free), subs thankyou-retime --ver v01 --apply, and subs gate v01 --earlystart --promote.
- Gate PASS (check_cues rc=0, LEAD=0). versions/v01.ass and the promoted root ASS are identical, sha256 fbfc73fac42748840bedd435d0a24aa173d81685564bbffb38b90382bb2c428e. Kurihara Sae is at 0:33:01.44 and Morisaki Saaya at 0:35:41.07; named/Member/Crowd remain 1375/321/21.
- Updated doubts.md. Previous files are in backup_pre_retime_fix_20270102/. No remap, no messages. Next: phase 3 remaining checks and the parent remap.
