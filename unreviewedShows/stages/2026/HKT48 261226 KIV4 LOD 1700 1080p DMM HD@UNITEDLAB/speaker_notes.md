# Speaker notes — 261226 KIV4 Kokoten, remap onto v02

HKT48 261226 KIV4 LOD 1700 1080p DMM HD@UNITEDLAB — *Koko ni Datte Tenshi wa Iru*. User review round; the show is still in review, and nothing was added to the voice bank.
Remapped from v01 (903 cues) to `versions/v02.ass` / `versions/v02_cues.json` (916 cues), also checking against `versions/v01_pre_diar_cues.json`.
Outputs are only in this `diarization/` folder. Nothing was staged or committed in HKT48Subtitles. `speaker_hints_v02.tsv` and `speaker_hints_review_fullname_v02.tsv` are byte-identical.
Script: `diarization/remap_v02.py`. Work files: `diarization/remap_v02_work/`.

## v01 → v02 diff

903 → 916 cues: **13 added, 23 modified, 880 unchanged, 0 deleted, 0 splits**. Subtitleist reported 22 modified cues; the delivered files contain those 22 plus one English-only correction at 0:38:24.06 ('Tanaka Yuri-san,' → 'Tanaka Iori-san,').
Cues were aligned by timestamps and overlap, because `idx` and `cue_id` were renumbered after the insertions. No cue changed segment. `v02.ass` matches `v02_cues.json` on start, end, speaker and English text for all 916 cues.
Compared directly with pre-diar, v02 has the same 13 additions; all 903 pre-diar cues now have English translations. Five starts and two ends differ from pre-diar (the four v01 timing fixes plus the two v02 timing changes).

## Method

- Raw `original.wav` (16 kHz mono PCM), WeSpeaker ResNet293-LM ONNX. No denoised audio.
- Main show: the same 16 main-cast centroids from 279 same-show intro seeds. `zenza_intro`, `zenza_song_talk` and `zenza_outro`: only Yamakawa Maria and Tsurukawa Nachi, using the exact Pass D bank prototypes (54 and 44 lines). The rebuilt references reproduce all 902 scored pre-diar rows.
- The voice bank was updated after Pass D by the previously approved reviewed batches. It now contains 3 additional eligible Tsurukawa Nachi lines (47 total). This remap kept the Pass D prototypes, read through the historical bank index in git commit `c2d3e1e`. A diagnostic using the current bank gave the same top candidates and the same medium/unsure decisions for the four new zenza cues.
- Unchanged-bound medium cues kept their v01 hints and scores. v01 already contains the corrected embeddings for the four cues whose timing changed between pre-diar and v01.
- Added and start-shifted cues were re-embedded from raw WAV. Promotion gate: single-person talk, duration ≥ 0.7 s, cosine ≥ 0.50, margin ≥ 0.10, plus cosine ≥ 0.60 in zenza. Crowd/Fan/All/Multiple and pure JA cheers are always unsure.
- 181 eligible unchanged-bound unsure cues were also re-embedded from raw WAV, as in the v01 remap; their scores were unchanged. Skipped unchanged-bound unsure cues: 62 pure_cheer, 20 Crowd, 1 too_short_to_embed.

## Added cues (13)

The four cues at 0:05:08–0:05:19 are tagged `zenza_song_talk` in `v02_cues.json` and fall within the opening act (0:02:16–0:06:50), so they were scored only against the two zenza guests. They begin slightly before the original talk-finder boundary (0:05:15). `v02.ass` has no segment markers; its timestamps and speakers match the JSON.
The five intro cues and four outro cues are main-show cues and were scored against the 16 main-cast centroids. The fifth intro addition, 0:32:21.90, is slightly after the reported 0:32:08–0:32:15 span.

| v02 cue | Segment | Scored against | v02 speaker | JA | Top-1 | Top-2 | Cos | Margin | Dur (s) | Result | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0:05:08.84–0:05:10.46 | zenza_song_talk | 2 zenza guests | Yamakawa Maria | ねえねえなっちなっち | Yamakawa Maria | Tsurukawa Nachi | 0.346 | 0.061 | 1.62 | unsure | cos<0.50, margin<0.10, guest_bank_cutoff |
| 0:05:10.46–0:05:11.26 | zenza_song_talk | 2 zenza guests | Tsurukawa Nachi | なに? | Tsurukawa Nachi | Yamakawa Maria | 0.264 | 0.237 | 0.80 | unsure | cos<0.50, guest_bank_cutoff |
| 0:05:11.58–0:05:14.02 | zenza_song_talk | 2 zenza guests | Yamakawa Maria | 金閣寺を建てた人って知ってる? | Yamakawa Maria | Tsurukawa Nachi | 0.61 | 0.265 | 2.44 | medium Yamakawa Maria | pass |
| 0:05:14.32–0:05:16.20 | zenza_song_talk | 2 zenza guests | Tsurukawa Nachi | そりゃもちろん知ってるよ | Tsurukawa Nachi | Yamakawa Maria | 0.501 | 0.16 | 1.88 | unsure | guest_bank_cutoff |
| 0:32:09.52–0:32:11.10 | intro | 16 main cast | Ishii Ayane | この音色は〜？ | Ishii Ayane | Oba Risaki | 0.638 | 0.232 | 1.58 | medium Ishii Ayane | pass |
| 0:32:11.12–0:32:12.34 | intro | 16 main cast | Crowd | あやね色！ | Takemoto Kurumi | Ihara Hanna | 0.084 | 0.006 | 1.22 | unsure | cos<0.50, margin<0.10, v02_speaker_Crowd |
| 0:32:12.86–0:32:14.82 | intro | 16 main cast | Ishii Ayane | あなたの心も〜？ | Ishii Ayane | Eura Yuka | 0.576 | 0.178 | 1.96 | medium Ishii Ayane | pass |
| 0:32:14.86–0:32:15.77 | intro | 16 main cast | Crowd | あやね色！ | Imamura Maria | Takemoto Kurumi | 0.019 | 0.01 | 0.91 | unsure | cos<0.50, margin<0.10, v02_speaker_Crowd |
| 0:32:21.90–0:32:22.50 | intro | 16 main cast | Crowd | ハタチ！ | Imamura Maria | Eguchi Kokoha | 0.18 | 0.049 | 0.60 | unsure | cos<0.50, margin<0.10, dur<0.7s, v02_speaker_Crowd |
| 2:03:56.90–2:03:59.16 | outro | 16 main cast | Takemoto Kurumi | 2026もう少しですが | Takemoto Kurumi | Eura Yuka | 0.731 | 0.305 | 2.26 | medium Takemoto Kurumi | pass |
| 2:03:59.18–2:04:01.86 | outro | 16 main cast | Takemoto Kurumi | さあ、声、腹から出せますか? | Takemoto Kurumi | Eura Yuka | 0.436 | 0.098 | 2.68 | unsure | cos<0.50, margin<0.10 |
| 2:04:04.28–2:04:05.82 | outro | 16 main cast | Takemoto Kurumi | それでは聴いてください | Takemoto Kurumi | Akiyoshi Yuka | 0.484 | 0.16 | 1.54 | unsure | cos<0.50 |
| 2:04:05.82–2:04:07.90 | outro | 16 main cast | Takemoto Kurumi | 最強アイドルよろしく！ | Takemoto Kurumi | Fukui Karen | 0.463 | 0.075 | 2.08 | unsure | cos<0.50, margin<0.10 |

Four added cues received new medium hints, all agreeing with v02: 0:05:11.58 Yamakawa Maria, 0:32:09.52 and 0:32:12.86 Ishii Ayane, and 2:03:56.90 Takemoto Kurumi. The other nine added cues are unsure.

## Timing-changed existing cues

| v02 cue | Segment | Scored against | v02 speaker | JA | Top-1 | Top-2 | Cos | Margin | Dur (s) | Result | Gate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0:32:18.63–0:32:21.00 | intro | 16 main cast | Ishii Ayane | ここにだって天使はいる公演、すごく楽しい… | Ishii Ayane | Tachibana Kokoro | 0.725 | 0.129 | 2.37 | medium Ishii Ayane | pass |
| 0:32:24.30–0:32:26.50 | intro | 16 main cast | Ishii Ayane | チームKIVの石井彩音です！よろしくお願いします！ | Ishii Ayane | Eura Yuka | 0.802 | 0.293 | 2.20 | medium Ishii Ayane | pass |

- 0:32:18.63: end moved from 0:32:19.79 to 0:32:21.00. This extension recovered actual speech (「公演、すごく楽しい…」), rather than adding reading-time padding, so the full window was re-embedded. It remains medium Ishii Ayane (v01 0.654 / 0.136; v02 0.725 / 0.129). There were no reading-time-only extensions.
- 0:32:24.88 → 0:32:24.30: start shifted earlier. It remains medium Ishii Ayane (v01 0.745 / 0.264; v02 0.802 / 0.293).

## Modified cues (23)

| v02 start | Segment | Changes | v01 hint | v02 hint | Cos / margin |
|---|---|---|---|---|---|
| 0:05:23.58 | zenza_song_talk | text_ja: なんて言ってホントにお子ちゃまだね → なっちって本当におこちゃまだね; text_en: Just kidding! You're really such a child! → Nacchi, you really are such a kid, huh? | Yamakawa Maria (medium) | Yamakawa Maria (medium) | 0.602 / 0.327 |
| 0:26:00.39 | intro | text_ja: じゃあ、サイア。 → じゃあ、サーヤ。; text_en: Okay, Saia. → Okay, Saaya. | Takemoto Kurumi (medium) | Takemoto Kurumi (medium) | 0.456 / 0.161 |
| 0:30:06.27 | intro | text_ja: つゆきだー! → 初雪だー! | unsure (unsure) | unsure (unsure) | 0.303 / 0.023 |
| 0:32:02.62 | intro | text_ja: あやねいろとハタチお願いします → 『あやね色』と『ハタチ』お願いします！; text_en: please shout "Ayane iro!" and "Twenty!" → Please call out 'Ayane iro' and 'Twenty'! | Ishii Ayane (medium) | Ishii Ayane (medium) | 0.735 / 0.253 |
| 0:32:18.63 | intro | end: 0:32:19.79 → 0:32:21.00; text_ja: ここにだって天使がいる → ここにだって天使はいる公演、すごく楽しい…; text_en: There are angels here too! → Koko ni Datte Tenshi wa Iru is so much fun... | Ishii Ayane (medium) | Ishii Ayane (medium) | 0.725 / 0.129 |
| 0:32:24.30 | intro | start: 0:32:24.88 → 0:32:24.30; text_ja: 石井エンデですよろしくお願いします → チームKIVの石井彩音です！よろしくお願いします！; text_en: I'm Ishii Ayane. Nice to meet you! → I'm Ishii Ayane from Team KIV! Nice to meet you! | Ishii Ayane (medium) | Ishii Ayane (medium) | 0.802 / 0.293 |
| 0:38:24.06 | intro | text_en: much closer to Tanaka Yuri-san, → much closer to Tanaka Iori-san, | Izawa Miyu (medium) | Izawa Miyu (medium) | 0.836 / 0.246 |
| 0:39:21.86 | intro | text_ja: 福岡県出身、高校2年生、17歳、福岡ぴょこと橘こころです。 → 福岡県出身、高校2年生、17歳、こ、ここっぺこと立花心良です。; text_en: From Fukuoka, second-year high school student, 17 years old—I'm Tachibana Kokoro, also known as Koko-ppe! → From Fukuoka, second-year high school student, 17 years old—I'm Tachibana Kokoro, also known as Ko-Koko-ppe! | Tachibana Kokoro (medium) | Tachibana Kokoro (medium) | 0.849 / 0.286 |
| 1:10:50.22 | mc2 | text_ja: 雪入れってことですか → 雪入れてってことですか?; text_en: You mean you landed in the snow? → You mean put snow in it? | Ishii Ayane (medium) | Ishii Ayane (medium) | 0.65 / 0.058 |
| 1:29:38.30 | mc3 | text_ja: これからもぜひ私たち 警報の応援をよろしくお願いします → で、はい、これからもぜひ私たちKIVの応援をよろしくお願いします; text_en: Please continue to support us in Team KIV! → So yes, please keep supporting us, Team KIV! | Fukui Karen (medium) | Fukui Karen (medium) | 0.785 / 0.168 |
| 1:29:41.80 | mc3 | name: Member → Fukui Karen | unsure (unsure) | unsure (unsure) | 0.335 / 0.099 |
| 1:29:44.78 | mc3 | text_ja: あれ彼ね シンポジーじゃないですか? → あれ、かれんれん新ポジじゃないですか?; text_en: Hey, Karen, that was your new position, right? → Wait, isn't that a new position for Karen-ren? | Ihara Hanna (medium) | Ihara Hanna (medium) | 0.621 / 0.14 |
| 1:37:15.00 | encore_announcement_start | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.143 / 0.126 |
| 1:37:18.16 | encore_announcement_start | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.191 / 0.013 |
| 1:37:22.00 | encore_announcement_start | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.155 / 0.012 |
| 1:37:31.80 | encore_announcement_start | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.181 / 0.053 |
| 1:37:36.70 | encore_announcement | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.118 / 0.006 |
| 1:37:40.62 | encore_announcement | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.058 / 0.027 |
| 1:37:46.44 | encore_announcement | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.04 / 0.004 |
| 1:37:57.42 | encore_announcement | name: Member → Crowd | unsure (unsure) | unsure (unsure) | 0.181 / 0.048 |
| 1:52:02.86 | mc4 | text_ja: アキュー様のフレッシュで若々しくてすごい似合ってました → 秋吉様のフレッシュで若々しくてすごい似合ってました; text_en: Akyu-sama looked so fresh and youthful. It really suited her! → Akiyoshi-sama looked so fresh and youthful. It really suited her! | Ihara Hanna (medium) | Ihara Hanna (medium) | 0.799 / 0.294 |
| 2:11:14.20 | post_show | text_ja: 麗麗の声を感じながら歌ってます → かれんれんの声を感じながら歌ってます; text_en: I sing while feeling Reirei's voice. → I sing while feeling Karen-ren's voice. | Tanaka Iori (medium) | Tanaka Iori (medium) | 0.536 / 0.181 |
| 2:12:11.48 | post_show | text_ja: 糸おかし! → いとをかし! | unsure (unsure) | unsure (unsure) | 0.446 / 0.045 |

No existing unsure cue was promoted to medium, and no existing medium cue was demoted.

## Non-person rows and cheers

No previously medium row needed cleaning: every non-person row and pure cheer was already unsure or was blocked by the gate. All 23 `Crowd` rows are unsure (12 existing in v01, 8 encore cues changed to Crowd, 3 newly added Crowd cues). There are no Fan, All or Multiple tags. All 73 pure JA cheer rows are unsure.

All nine encore-announcement cues are tagged `Crowd` and remain unsure: 1:37:15.00, 1:37:15.68, 1:37:18.16, 1:37:22.00, 1:37:31.80, 1:37:36.70, 1:37:40.62, 1:37:46.44, 1:37:57.42. The cue at 1:37:15.68 was already Crowd in v01.

## Hint counts (v02)

**916 cues: 643 medium, 273 unsure, 0 high.** Against v02 speaker tags: **641 medium agree, 2 medium disagree**.

Medium disagreements (the same two as v01):

| Start | Segment | v02 speaker | Hint | Cos | Margin | EN | JA |
|---|---|---|---|---|---|---|---|
| 0:15:35.62 | radio_name | Tanaka Iori | Takemoto Kurumi | 0.496 | 0.067 | I'm looking forward to the performers' performance! | 選手のパフォーマンス楽しみにしているね |
| 1:12:12.16 | mc2 | Yasui Hina | Ihara Hanna | 0.551 | 0.05 | After that, Hina couldn't trust her best friend anymore. | そっからひなも親友のこと信じられなくて |

New unsure cues with margin ≥ 0.10, none of which meets the cosine requirement:

- 0:05:10.46 (zenza_song_talk): top Tsurukawa Nachi, cos 0.264, margin 0.237; blocked by cos<0.50, guest_bank_cutoff.
- 0:05:14.32 (zenza_song_talk): top Tsurukawa Nachi, cos 0.501, margin 0.16; blocked by guest_bank_cutoff.
- 2:04:04.28 (outro): top Takemoto Kurumi, cos 0.484, margin 0.16; blocked by cos<0.50.

The earlier watchout remains: the two opening-act guests return for the intro group photo around 0:25:20; 0:25:22.60 and 0:25:23.60 are still unsure.

| Segment | Medium | Unsure |
|---|---|---|
| kage_ana | 21 | 2 |
| zenza_intro | 2 | 5 |
| zenza_song_talk | 3 | 7 |
| zenza_outro | 0 | 3 |
| radio_name | 1 | 6 |
| intro | 321 | 115 |
| u1_mc | 4 | 2 |
| u2_mc | 2 | 0 |
| mc2 | 90 | 28 |
| mc3 | 44 | 18 |
| encore_announcement_start | 0 | 5 |
| encore_announcement | 0 | 4 |
| encore_call | 1 | 4 |
| mc4 | 124 | 45 |
| outro | 8 | 6 |
| sendoff | 5 | 9 |
| post_sendoff | 0 | 1 |
| post_show | 17 | 13 |

## Overlaps

`possible_overlaps_v02.tsv` retains all 25 existing flags and is byte-identical to `possible_overlaps_v01.tsv`: none of the flagged cues changed between v01 and v02. Every row was checked against v02 for timestamps, segment, English text, Japanese text, main speaker and main confidence. The file keeps the 18-column layout; every `second_voice` is `?`, and every `change_time` is non-blank and within its cue.

The same E17 detector was run on raw `original.wav` for all 13 added cues and the 2 timing-changed cues, using the original full-show window grid. Four nearby unchanged control cues reproduced their saved Pass D overlap scores exactly. The new scores were ranked together with the saved Pass D scores for the unchanged cues. Pass D published the top 25 by fused rank (minimum published score 0.973). **None of the recovered cues enters the top 25**, and none has a detected overlap span. The highest new score is 86.6 at 2:03:59.18.

| Cue | Segment | Type | Overlap integral | Instability | Fused rank % | Overlap spans |
|---|---|---|---|---|---|---|
| 0:05:08.84–0:05:10.46 | zenza_song_talk | added | 0.0489 | 0.201 | 38.5 | none |
| 0:05:10.46–0:05:11.26 | zenza_song_talk | added | 0.1254 |  | 19.8 | none |
| 0:05:11.58–0:05:14.02 | zenza_song_talk | added | 0.1137 | 0.338 | 72.7 | none |
| 0:05:14.32–0:05:16.20 | zenza_song_talk | added | 0.2646 | 0.282 | 76.9 | none |
| 0:32:09.52–0:32:11.10 | intro | added | 0.0301 | 0.136 | 20.7 | none |
| 0:32:11.12–0:32:12.34 | intro | added | 0.0203 |  | 8.5 | none |
| 0:32:12.86–0:32:14.82 | intro | added | 0.0381 | 0.174 | 28.5 | none |
| 0:32:14.86–0:32:15.77 | intro | added | 0.0321 |  | 4.4 | none |
| 0:32:18.63–0:32:21.00 | intro | timing_changed | 0.0098 | 0.222 | 22.1 | none |
| 0:32:21.90–0:32:22.50 | intro | added | 0.1247 |  | 17.7 | none |
| 0:32:24.30–0:32:26.50 | intro | timing_changed | 0.0997 | 0.184 | 49.0 | none |
| 2:03:56.90–2:03:59.16 | outro | added | 0.0430 | 0.215 | 39.5 | none |
| 2:03:59.18–2:04:01.86 | outro | added | 0.3494 | 0.375 | 86.6 | none |
| 2:04:04.28–2:04:05.82 | outro | added | 0.2638 | 0.075 | 51.7 | none |
| 2:04:05.82–2:04:07.90 | outro | added | 0.1675 | 0.343 | 77.6 | none |

Final overlaps: 25 flags — mc2 10, mc4 9, intro 4, post_show 2; 21 medium, 4 unsure.

## Input integrity

Start and end SHA-256 values match for all recorded inputs (`remap_v02_work/input_sha256_start.txt`, `input_sha256_end.txt`). HKT48Subtitles `git status` was clean at both start and end, and HEAD remained `146cc211491a03c1af476ad254ac92061faaaf57`.

```
86c2779dd042d5492be8d9d9ab738e2f7abd5496572a723be2f32feae45c3bcd  ../original.wav
feb3db34cdbf5247dfa123e72648d0d30bc8a9236ef62356733822268508eed9  ../versions/v02.ass
fa155e47c24ae1e847847b0543e0872541bb38d7b3c7ee6256a6b436f854c469  ../versions/v02_cues.json
40601a3282e717f0230ad6fc0f6631a7d2f68f1a45d0abac924efe7c8411b0e3  ../versions/v01.ass
37311d7a9b6ce26ba8bdaf8ac82d9e8aee96ea566fde1ffbe9392dde76a20aa5  ../versions/v01_cues.json
3ce433710e615951457e2045ea8167b9ba4e280d3f2e0e1278d61d18683d8706  ../versions/v01_hinted_cues.json
da1497d68a287903c5d1b88a9bf7b5385decedc9f410bb27c02c19057d524209  ../versions/v01_pre_diar_cues.json
80e2a3559d89b9827fcb96261639fcb01979592224420799f0806f18ad6261b4  ../versions/v01_pre_onset.ass
0292a572cc43d5b3ddef07d4d521a06dab3796b6d175d3f85040083469890d90  ../versions/v01_raw_cues.json
f70cedc7e5be883c99085dda7aa57ceeb90efa27160876b4e1fea70701656651  ../versions/v01_translated_cues.json
c84ec4d920ab20c59126462a8e278836129e66df51969863f353839ae707ce9f  speaker_hints.tsv
c84ec4d920ab20c59126462a8e278836129e66df51969863f353839ae707ce9f  speaker_hints_review_fullname.tsv
35a65bcb4079c159bd4033379748caddd815698a2f3cfe547487b77a5a3abfe7  speaker_hints_full.tsv
b7142ac4884baa9924c3a45076b026ca683b6bcdaee6c097196b246cb3da408c  speaker_hints.json
b7142ac4884baa9924c3a45076b026ca683b6bcdaee6c097196b246cb3da408c  diar_hints.json
fa9c445fcd7f2b219db876c62596c8a93b4f4aa15a501c27de3d37ddd3dcfd92  possible_overlaps.tsv
94a88b1b65df68a322570b48c151dd110273a083a83e40f61dfe5b785fbb4211  speaker_notes.md
b1fa6195ed0a27840455e5a65d309ca2e7abae0728041718e015673785b5d61e  possible_overlaps_v01.tsv
35b2b4d036df99a9683cf21308374e1da0308218594dcb8e951a9a2146e61857  remap_v01.py
6e8d395105e9839bae79d288c648d32fa4676c34890555a1b9ecbc796f35f089  speaker_hints_review_fullname_v01.tsv
6e8d395105e9839bae79d288c648d32fa4676c34890555a1b9ecbc796f35f089  speaker_hints_v01.tsv
0a43c49e03cada1338aee854bcb70712ec00fa933ea754ca84aaa32f8d3f101a  speaker_notes_v01.md
4f5932541011fe32d0e4c64fb310725bd392170d28e0314216d267f8b814fc46  /home/box/shared/repos/HKT48Subtitles/assets/diarization/bank/index.json
dbb1ccc7754caff552ebc46347a51aaee2669bb24efc740e665d1a1133d20e98  /workspace/work/diarization_lab/.cache_models/wespeaker/voxceleb_resnet293_LM.onnx
```
