# Speaker notes — 261227 H6 Mokugekisha, remap onto v02 (review round)

HKT48 261227 H6 LOD 1700 1080p DMM HD@UNITEDLAB — *Mokugekisha*. Unreviewed show; no voice-bank changes.
Remapped v01 hints (`speaker_hints_v01.tsv`) and E17 flags (`possible_overlaps_v01.tsv`) onto `versions/v02.ass` and `versions/v02_cues.json` (909 cues).
Script: `diarization/remap_v02.py` (+ `diarization/remap_v02_work/check_overlaps_v02.py` and `write_outputs_v02.py`). `speaker_hints_review_fullname_v02.tsv` is byte-identical to `speaker_hints_v02.tsv`.

## Audio source and verification

- The full-show `original.wav` (sha256 `4606b85d3de4fbaafb969e7c8fe82efa75fe8e62d1c52b76e7cdf834a300af2c`) is no longer in the workdir, and no surviving copy was found under `/workspace`, `/home/box/shared`, `/tmp` or the agent store.
- Raw audio was taken from `segments/<segment>/original.wav`, placed at the `offset_sec` in `segments/<segment>/meta.json` (same boundaries as `segments_def.json`). Every segment WAV is 16 kHz mono PCM_16 (raw, not denoised or separated), and each one's length matches its segment definition.
- Sample-exactness: 25 unchanged v01 cues across 9 segments (encore_mc, final_outro, intro, kage_ana, mc2, mc3, mc4, post_show, zenza_intro) were re-embedded from the segment WAVs. Every one reproduced its cached Pass D embedding in `cache/show_emb.json` at cosine 1.000000 (max abs diff 0).
- `segments/encore_call/` has no WAV. Its only cue, 1:35:19.02–1:35:21.26 (「よっしゃアンコール行くぞ」, `Member`), is unchanged from v01 and was `unsure`. It was re-scored from its cached Pass D embedding of `original.wav` in `cache/show_emb.json`, which reproduced the v01 row exactly (unsure, 0.08 / 0.013). No new or changed cue falls in `encore_call`.
- All 12 added cues and all timing-changed cues lie inside `intro`, `mc3` or `mc4`, which have verified raw segment audio.
- E17 overlap check: a full-length timeline (7493.973 s) was rebuilt in memory from the segment WAVs at their offsets, with silence over song spans and `encore_call`. 14 control checks on unchanged cues reproduced their saved Pass D `overlap_integral`, instability and spans exactly (0 mismatches). Nothing was written as `original.wav`.

## Alignment and method

- Subtitleist's cues-diff v01 → v02: 25 changes = 1 timing, 6 JA text, 5 timing+JA, 12 added, 1 removed; 898 → 909 cues. One more cue (1:53:42.95) changed only its English text.
- Where a cue was split, the piece that keeps the original start is the added cue and the moved remainder is the modified (start-shifted) cue, following the diff.
- Unchanged cues and JA-text-only changes kept their v01 hints and scores, except that `unsure` cues were re-embedded as the rules require. All 207 such re-embeds reproduced the v01 cos, margin and runner-up exactly.
- Added, start-shifted, end-shortened and `unsure` cues were re-embedded from the verified segment audio and scored against the saved `centroids.npz` (15 main cast; `zenza_intro` uses only Yamakawa Maria and Tsurukawa Nachi with a 0.60 cutoff). No changed cue is in `zenza_intro`.
- Promotion gate: cosine ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s. Start-shifted cues that were already `medium` use the Pass D gate: cosine ≥ 0.40, margin ≥ 0.05. Crowd, Fan, All, Multiple and pure JA cheers are never given a hint.
- The removed cue 1:26:18.24–1:26:24.04 (「いいよね、もう渋谷がごめんなさいだもんね」) was dropped. It was not an overlap flag (saved fused rank 49.2%).

## Added, shifted and changed cues

| Type | v01 window | v02 window | Segment | v02 speaker | JA | EN | Gate | Top candidate (cos / margin) | v02 hint | Blocked by |
|---|---|---|---|---|---|---|---|---|---|---|
| end_shortened | 0:23:16.88–0:23:22.68 | 0:23:16.88–0:23:17.20 | intro | Yanase Reia | 難しい | That's hard. | promotion | Yanase Reia (0.42 / 0.112) | unsure | cos<0.50, dur<0.7s |
| ja_text_only | 0:23:45.96–0:23:46.76 | 0:23:45.96–0:23:46.76 | intro | Member | まいちゃん | Mai-chan! | promotion | Ryuto Ayane (0.37 / 0.036) | unsure | cos<0.50, margin<0.10 |
| added | — | 0:24:34.89–0:24:36.02 | intro | Crowd | ゆうなー！ | Yuuna! | promotion | Toyonaga Aki (0.043 / 0.02) | unsure | cos<0.50, margin<0.10, nonperson_Crowd |
| start_shifted | 0:24:34.89–0:24:36.55 | 0:24:36.02–0:24:36.55 | intro | Yamauchi Yuna | ありがとうございます | Thank you! | promotion | Ichimura Airi (0.073 / 0.01) | unsure | cos<0.50, margin<0.10, dur<0.7s, pure_cheer |
| ja_text_only | 0:34:35.12–0:34:36.64 | 0:34:35.12–0:34:36.64 | intro | Toyonaga Aki | 負傷者出る、負傷者 | Someone's gonna get hurt! Injured! | promotion | Toyonaga Aki (0.333 / 0.056) | unsure | cos<0.50, margin<0.10 |
| ja_text_only | 1:01:32.96–1:01:36.57 | 1:01:32.96–1:01:36.57 | mc2 | Matsunaga Yui | すごい頼もしい先輩なんですけど、 | She's a really dependable senpai, though, |  | (carried) | medium Matsunaga Yui |  |
| added | — | 1:16:38.94–1:16:39.66 | mc3 | Fujino Kokoha | すごい！ | Amazing! | promotion | Kurihara Sae (0.355 / 0.037) | unsure | cos<0.50, margin<0.10 |
| start_shifted | 1:16:38.94–1:16:41.06 | 1:16:39.66–1:16:41.06 | mc3 | Ichimura Airi | しようという気持ちで | That's the spirit we're going into it with. | pass_d | Ichimura Airi (0.676 / 0.174) | medium Ichimura Airi |  |
| ja_text_only | 1:18:17.98–1:18:20.65 | 1:18:17.98–1:18:20.65 | mc3 | Yanase Reia | でもあの競馬はあの一緒に見てたんですけど、動画 | But, um, that race, um, we were watching it together—the video. |  | (carried) | medium Yanase Reia |  |
| added | — | 1:26:14.62–1:26:15.32 | mc3 | Member | あ、いけんだ | Oh, that's no good. | promotion | Ichimura Airi (0.159 / 0.048) | unsure | cos<0.50, margin<0.10 |
| start_shifted | 1:26:14.62–1:26:17.34 | 1:26:15.32–1:26:17.34 | mc3 | Ikuno Rina | そしてあいちーさん、イヤリング気づいてます | And Aichi-san, did you notice your earrings? | pass_d | Ikuno Rina (0.534 / 0.08) | medium Ikuno Rina |  |
| removed | 1:26:18.24–1:26:24.04 | — | mc3 | Member | いいよね、もう渋谷がごめんなさいだもんね | It's fine. Shibui's already said she's sorry. |  |  | dropped |  |
| added | — | 1:26:30.66–1:26:32.88 | mc3 | Member | 怒ろうとして出てきたら、イヤリングついてる | She came out looking like she was about to get mad, and she had her earrings on. | promotion | Kurihara Sae (0.317 / 0.057) | unsure | cos<0.50, margin<0.10 |
| added | — | 1:26:34.68–1:26:35.74 | mc3 | Member | 大恥かいたわ | That was so embarrassing! | promotion | Ishikawa Amiyu (0.319 / 0.069) | unsure | cos<0.50, margin<0.10 |
| added | — | 1:26:37.16–1:26:38.14 | mc3 | Member | キラキラしてる | They're sparkling! | promotion | Yoshida Mei (0.147 / 0.019) | unsure | cos<0.50, margin<0.10 |
| added | — | 1:26:38.64–1:26:39.08 | mc3 | Member | もういいよね | It's fine now, right? | promotion | Kitagawa Hiiro (0.176 / 0.047) | unsure | cos<0.50, margin<0.10, dur<0.7s |
| added | — | 1:26:40.40–1:26:41.99 | mc3 | Member | もう渋いちゃんがごめんなさいだもんね | Shibui-chan has already said she's sorry, after all. | promotion | Kurihara Sae (0.628 / 0.082) | unsure | margin<0.10 |
| ja_text_only | 1:46:04.86–1:46:07.80 | 1:46:04.86–1:46:07.80 | encore_mc | Toyonaga Aki | 最後までチームHで趣味楽しんでいきましょう | Until the very end, let's enjoy our hobbies together as Team H! |  | (carried) | medium Toyonaga Aki |  |
| ja_text_only | 1:51:32.87–1:51:39.21 | 1:51:32.87–1:51:39.21 | mc4 | Toyonaga Aki | 今日はあの…昨日…昨日と…明日？Hのメンバーはグリーティングイベントがあるということでね、 | Today, um... yesterday... yesterday and... tomorrow? The Team H members have greeting events, you see, |  | (carried) | medium Toyonaga Aki |  |
| added | — | 1:53:30.00–1:53:33.14 | mc4 | Member | なんか今日おかしいよね | Something's off today, huh? | promotion | Toyonaga Aki (0.26 / 0.044) | unsure | cos<0.50, margin<0.10 |
| start_shifted | 1:53:27.74–1:53:33.54 | 1:53:33.14–1:53:34.46 | mc4 | Member | やばいやばいやばい | Oh no, oh no, oh no! | promotion | Nakano Minami (0.394 / 0.055) | unsure | cos<0.50, margin<0.10 |
| added | — | 1:53:34.46–1:53:36.00 | mc4 | Member | ごめん聞いてなかったけど | Sorry, I wasn't listening, but... | promotion | Kurihara Sae (0.591 / 0.172) | medium Kurihara Sae |  |
| added | — | 1:53:39.62–1:53:40.42 | mc4 | Member | 悪いわ | My bad. | promotion | Ichimura Airi (0.185 / 0.01) | unsure | cos<0.50, margin<0.10 |
| added | — | 1:53:41.00–1:53:41.66 | mc4 | Member | 悪い悪い | Sorry, sorry! | promotion | Toyonaga Aki (0.294 / 0.089) | unsure | cos<0.50, margin<0.10, dur<0.7s |
| start_shifted | 1:53:36.00–1:53:41.80 | 1:53:41.66–1:53:42.95 | mc4 | Member | はいというわけでね | All right, so... | promotion | Toyonaga Aki (0.346 / 0.007) | unsure | cos<0.50, margin<0.10 |
| english_only | 1:53:42.95–1:53:44.61 | 1:53:42.95–1:53:44.61 | mc4 | Toyonaga Aki | うまく締まりましたということで | And with that, we've wrapped things up nicely! (TN: "umaku" = nicely, punning on "uma" = horse) |  | (carried) | medium Toyonaga Aki |  |

## Non-person and pure-cheer cleanup

None.

No carried hint needed cleaning. All non-person rows are unsure: {'All': 1, 'Crowd': 18}. The added Crowd cue 0:24:34.89 「ゆうなー！」 and the pure-cheer cue 0:24:36.02 「ありがとうございます」 (Yamauchi Yuna) are unsure.

## Promotions from unsure to medium

None.

Added cues that scored medium:

| Start | Segment | v02 speaker | Hint | Cos | Margin | EN | JA |
|---|---|---|---|---|---|---|---|
| 1:53:34.46 | mc4 | Member | Kurihara Sae | 0.591 | 0.172 | Sorry, I wasn't listening, but... | ごめん聞いてなかったけど |

## Counts

**909 cues: 623 medium (620 agree with v02, 3 disagree), 286 unsure, 0 high.**
v01: 898 cues, 622 medium (620 agree, 2 disagree), 276 unsure.

## Medium disagreements with v02

| Start | Segment | v02 speaker | Hint | Cos | Margin | Runner-up | EN | JA |
|---|---|---|---|---|---|---|---|---|
| 1:24:48.95 | mc3 | Kurihara Sae | Ishikawa Amiyu | 0.535 | 0.081 | Nakano Minami | You're making it sound like it's my fault! | なんか私のせいみたいな |
| 1:53:34.46 | mc4 | Member | Kurihara Sae | 0.591 | 0.172 | Ishikawa Amiyu | Sorry, I wasn't listening, but... | ごめん聞いてなかったけど |
| 2:03:35.20 | post_show | Member | Ishikawa Amiyu | 0.605 | 0.174 | Matsunaga Yui | Thank you for telling me! | ありがとうございます、教えてくれて |

`Member` is a placeholder tag, not a named speaker. 1:53:34.46 is a newly added cue whose medium hint is Kurihara Sae.

## By segment

| Segment | Cues | Medium | Unsure | High | Overlap flags |
|---|---|---|---|---|---|
| zenza_intro | 6 | 4 | 2 | 0 | 0 |
| kage_ana | 2 | 0 | 2 | 0 | 0 |
| intro | 344 | 266 | 78 | 0 | 6 |
| mc2 | 65 | 48 | 17 | 0 | 1 |
| mc3 | 290 | 186 | 104 | 0 | 11 |
| encore_call | 1 | 0 | 1 | 0 | 0 |
| encore_mc | 2 | 1 | 1 | 0 | 0 |
| mc4 | 95 | 70 | 25 | 0 | 2 |
| final_outro | 4 | 4 | 0 | 0 | 0 |
| post_show | 100 | 44 | 56 | 0 | 5 |

## Overlaps

`possible_overlaps_v02.tsv` keeps the 18-column 250320 layout and 25 rows. Main-hint confidence: {'medium': 21, 'unsure': 4}. Segments: {'intro': 6, 'mc2': 1, 'mc3': 11, 'mc4': 2, 'post_show': 5}.
`second_voice` is `?` on every row, and every `change_time` is non-blank and inside its cue.

- 1:01:32.96-1:01:36.57 → 1:01:32.96-1:01:36.57: text "and it's a really impressive promotion," → "She's a really dependable senpai, though,"; ja_text "すごい頼もしい宣伝なんですけど、" → "すごい頼もしい先輩なんですけど、".
- 1:53:36.00-1:53:41.80 → 1:53:41.66-1:53:42.95: cue_start "1:53:36.00" → "1:53:41.66"; cue_end "1:53:41.80" → "1:53:42.95"; change_time "1:53:36.27" → "1:53:41.66"; conf "0.989" → "0.132"; margin "1.4381" → "0.0586"; sl "0.624423" → "" (E17 recomputed on the new window).

The same E17 detector was run on the 12 added cues and the 6 timing-changed cues (18 windows). **None of them enters the top 25 by fused rank.** The highest is the start-shifted 1:26:15.32–1:26:17.34 at 95.2%, below the lowest top-25 score of 97.4%.

| Cue | Segment | Type | Overlap integral | Instability | Fused rank % | Overlap spans |
|---|---|---|---|---|---|---|
| 0:23:16.88–0:23:17.20 | intro | end_shortened | 0.0681 |  | 9.7 |  |
| 0:24:34.89–0:24:36.02 | intro | added | 0.1441 |  | 24.2 |  |
| 0:24:36.02–0:24:36.55 | intro | start_shifted | 0.1171 |  | 23.0 |  |
| 1:16:38.94–1:16:39.66 | mc3 | added | 0.5962 |  | 37.2 | 1:16:38.94-1:16:39.67 |
| 1:16:39.66–1:16:41.06 | mc3 | start_shifted | 0.6941 | 0.198356 | 73.7 | 1:16:39.66-1:16:40.51 |
| 1:26:14.62–1:26:15.32 | mc3 | added | 0.1935 |  | 15.2 |  |
| 1:26:15.32–1:26:17.34 | mc3 | start_shifted | 0.9166 | 0.492366 | 95.2 | 1:26:15.42-1:26:16.76 |
| 1:26:30.66–1:26:32.88 | mc3 | added | 0.3798 | 0.386916 | 81.7 |  |
| 1:26:34.68–1:26:35.74 | mc3 | added | 0.4261 |  | 28.6 | 1:26:34.68-1:26:35.77 |
| 1:26:37.16–1:26:38.14 | mc3 | added | 0.2399 |  | 17.5 | 1:26:37.97-1:26:38.16 |
| 1:26:38.64–1:26:39.08 | mc3 | added | 0.3740 |  | 25.8 | 1:26:38.64-1:26:39.10 |
| 1:26:40.40–1:26:41.99 | mc3 | added | 0.7859 | 0.068777 | 66.7 | 1:26:40.40-1:26:41.27 |
| 1:53:30.00–1:53:33.14 | mc4 | added | 0.4668 | 0.311134 | 78.5 | 1:53:32.60-1:53:33.14 |
| 1:53:33.14–1:53:34.46 | mc4 | start_shifted | 1.1715 |  | 63.1 | 1:53:33.14-1:53:34.48 |
| 1:53:34.46–1:53:36.00 | mc4 | added | 0.6922 | 0.222734 | 75.1 | 1:53:34.46-1:53:35.31 |
| 1:53:39.62–1:53:40.42 | mc4 | added | 0.4629 |  | 45.2 | 1:53:39.65-1:53:40.43 |
| 1:53:41.00–1:53:41.66 | mc4 | added | 0.1320 |  | 22.7 |  |
| 1:53:41.66–1:53:42.95 | mc4 | start_shifted | 0.0586 |  | 13.2 |  |

Note: the v01 flag 1:53:36.00–1:53:41.80 (fused 0.989) is now 1:53:41.66–1:53:42.95. On its new, shorter window E17 scores it at fused rank 13.2%, so it would no longer be in the top 25. It is kept in the list, updated to the v02 window with recomputed scores, because the remap updates existing flags rather than re-selecting them. Treat it as a weak flag.

## Input integrity

All 260 hashed input files (v02/v01/pre-diar versions, v01 diarization outputs, centroids, embedding cache, E17 scores, every file under `segments/`, the voice bank, the ONNX model) are unchanged from start to end. See `remap_v02_work/input_sha256_start.txt` and `input_sha256_end.txt`.

Key inputs:

```
ae5743e6b36fb32079f5ba0da3816c10d7d1269238b644dc4073402f6edc8793  versions/v02.ass
18c2ba567ddff388b9296b2e79eb1e360a7ea0dff5970f11d44fae83aa0159b9  versions/v02_cues.json
705fa26f1ccfcd3c91d8dc91af80207c3d044832e38efd539821d62c174aa20f  diarization/speaker_hints_v01.tsv
b5f1dd63da155d589c798c727352390a45b75eb12536ea417baa82dce655a9ad  diarization/possible_overlaps_v01.tsv
e28181516ad1cf72a9189a72a516290aae288578389debec2e5ff96c5a1a5f54  diarization/centroids.npz
4f5932541011fe32d0e4c64fb310725bd392170d28e0314216d267f8b814fc46  /home/box/shared/repos/HKT48Subtitles/assets/diarization/bank/index.json
dbb1ccc7754caff552ebc46347a51aaee2669bb24efc740e665d1a1133d20e98  /workspace/work/diarization_lab/.cache_models/wespeaker/voxceleb_resnet293_LM.onnx
```

HKT48Subtitles state at start:

```
ae2193df5a4b7fd61a48241b7e034281732f36d6
```

HKT48Subtitles state at end:

```
ae2193df5a4b7fd61a48241b7e034281732f36d6
```

This run did not modify the repository or the voice bank, and staged or committed nothing.
