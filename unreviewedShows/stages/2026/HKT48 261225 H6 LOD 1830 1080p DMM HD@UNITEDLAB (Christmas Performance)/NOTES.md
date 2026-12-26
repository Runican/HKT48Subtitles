# 261225 H6 Mokugekisha — NOTES

- Title: HKT48 261225 H6 LOD 1830 1080p DMM HD@UNITEDLAB (Christmas Performance)
- Stage: Team H 6th Stage "Mokugekisha", UNITEDLAB, Christmas Performance.
- Audio: 8055.21 s (2:14:15.21), 16 kHz mono; audio.sha256 fdccfba1da29cbfdb63c9e7bffc69109760c256682af7c6be12439793f7ec2c1.
- Cast: 16 main members listed in show.json; Yamakawa Maria and Tsurukawa Nachi only as zenza girls.
- Pass A: blind finder saved in segment_finder/candidates_v1.json; prep completed.

## Pass B–D (2026-12-26)
- large-v3 ASR on all 10 segments; post-asr done. kage_ana and encore_speech raw ASR returned 0 cues; recovered by gap crops.
- Pass D: dropout gap crops, missed-line rescan + confirm, verify/suspect/final crops, endscan + investigate, htdemucs vocal separation on encore_start/encore_tail (logs/sep). No ASR re-run after d_final.
- kage_ana (4:18–4:45): チームH目撃者公演始まります / メリークリスマス ×2 / HKT48. Speaker of the kage-ana not identifiable from audio.
- encore_speech (1:35:55–1:41:15): one spoken hype call at 1:35:55.62 やったー!タイムパーティー行くぞー! (sep vocals + verify T0.4; raw crop heard アンコール行くぞー). Rest is crowd アンコール/頑張れ chanting → skipped. Sep tail 1:41:07 ご視聴ありがとうございました = hallucination.
- endscan (2:09:20–2:11:34 end greetings): deviant speech kept: 皆さん風邪には気をつけて / 気をつけてね (2:11:06–2:11:11), メリークリスマス ×2 + バイバイ (2:11:22–2:11:27). 2:09:30–2:09:52 素敵なプレゼントになった人 / やったー sits inside the greeting rounds; left out as greeting-round noise pending review. Other hits were ありがとう rounds.
- Pre-diar JA list: versions/v01_pre_diar_cues.json (1069 cues). Build script logs/build_pre_diar.py + logs/build_pre_diar_extra.py (final d_suspect/d_final/endscan/sep fixes); change log logs/build_pre_diar.log.
- Intro thank-you timing fixes: 0:22:50.14, 0:26:28.15, 0:31:42.15, 0:32:50.45, 0:35:32.34, 0:42:36.99 moved onto voiced speech; missing thank-yous inserted at 0:24:52.01 (Yanase), 0:27:40.90 (Ryuto), 0:34:42.20 (Yoshida).
- Unresolved wording (for Pass E / doubts): 0:29:41 デーちゃんもね; 1:18:15 この分に; 1:22:45 わざとらしい出方; 1:55:30/1:55:32 ちゃんとやりたい (T0.4 ちょっと待って); 2:08:08 案の定さ、もうこうすれば (suspect アンドジョーさん); 1:35:55 タイムパーティー; 0:36:33 and 0:39:36 おめでとうございます crops (T0 only) between Ishikawa/Matsunaga self-intro and topic — not inserted.
- Stopped before Pass E. Not yet sent to Diarizer.

## Passes E–H (v01, 2026-12-26)
- Diarizer hints applied with subs hints. The review TSV lacks top_candidate, so logs/hints_input_v01.tsv adds that column from diarization/speaker_hints_full.tsv after verifying all shared columns match.
- Applied: 741 medium, 42 unsure top-1 (margin >= 0.10), 13 automatic intro JA-cheer Crowd tags; 33 content overrides (logs/speaker_overrides_v01.json); 241 cues remain Member.
- Kage-ana 0:04:27.00: weak Ryuto Ayane hint skipped -> Member; kage-ana speaker remains unknown.
- 0:25:20.31 持ってきましたー!: Ichimura Airi -> Fujino Kokoha. This is Yanase's intro, but Yanase has just said Kokoha brought the donuts, and Ichimura responds immediately afterward.
- Zenza self-introductions: Yamakawa Maria 0:00:18.97 and Tsurukawa Nachi 0:00:23.37: both already had the correct full names; the Japanese surname was corrected to 靏川. No guest appears outside zenza_intro.
- Pronoun pass: 509 lines with pronouns whose speaker changed; reviewed low-margin medium hints in mc3 and christmas_mc (23). No further speaker changes there.
- Pass E: 14 additional large-v3 crop windows in crops/e_suspect.json; Japanese corrections in logs/ja_fixes.json (original ASR retained as text_ja_asr).
- v01: 1,070 cues (1,069 from Pass D plus one recovered cue at 2:03:12.26). Standard subs build --no-tighten was run in review/dryrun; the delivered v01 preserves all 1,069 verified cues and their original ends, while taking the standard build's reading-time extensions. The standard build would have merged two intro thank-yous and trimmed 80 ms from hundreds of adjacent cue ends.
- Gate PASS with --no-thankyou-fix --earlystart; LEAD 0, 0 overlaps. Four LEADs moved: 0:38:27.96, 1:23:27.37, 2:03:12.26, 2:12:09.33. At 2:03:12.26, confirmation crops showed earlier speech (あきちゃん前髪がないから), so a separate cue was inserted at 2:03:12.26–2:03:15.07 (logs/split_203.py).
- Early-start: 1:27:27.48 fragment shortened to 1:27:28.50–1:27:29.90. Remaining 3 flags left unchanged: 0:22:21.78 and 0:27:30.66 are drawn-out announcements; 2:03:58.39 has speech at the beginning followed by a pause.
- 2:08:28.64 thank-you extended to 2:08:30.10 to cover the voiced tail.
- Pass H: reviewed the full translated cue list in story order. No audio listening was available to this pass; timing checks used ASR word timestamps and voicing.
- Staged uncommitted. Next: send versions/v01.ass and versions/v01_cues.json to Diarizer for remap_v0x.

## v02 review fixes (2026-12-26)
- Applied all 12 user chat review items with subs apply-review from v01, preserving v01 metadata (review/build_v02.py). 1,071 cues.
- Evidence: crops/v02_review.json, crops/v02_review_tight.json, crops/v02_qwen.txt. Postmortem in POSTMORTEM.md.
- Gate PASS: 0 overlaps, 0 LEADs, 0 speech holes, 0 glossary rejects. Promoted locally; not committed or pushed. Timing and JA changed, so v02.ass + v02_cues.json need Diarizer remap_v0x.
