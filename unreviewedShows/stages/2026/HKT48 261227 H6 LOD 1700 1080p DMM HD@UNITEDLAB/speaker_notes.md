# Speaker notes — 261227 H6 Mokugekisha, remap onto v01

HKT48 261227 H6 LOD 1700 1080p DMM HD@UNITEDLAB — *Mokugekisha*. Unreviewed show; no voice-bank changes.
Remapped pre-diar Pass D hints and E17 flags onto `versions/v01.ass` and `versions/v01_cues.json` (898 cues).
Script: `diarization/remap_v01.py`. `speaker_hints_review_fullname_v01.tsv` is byte-identical to `speaker_hints_v01.tsv`.

## Method

- All 898 cues align 1:1 by index and cue_id. `v01.ass` matches `v01_cues.json` on start, end, speaker and English text for every cue. Japanese text and segments are unchanged; 884 cues keep their bounds and 14 change timing.
- Saved Pass D `centroids.npz` (consistent with `centroids.json`) reproduce 897 scored pre-diar rows. Main segments use the 15 main cast; `zenza_intro` uses only Yamakawa Maria and Tsurukawa Nachi, with a 0.60 cosine cutoff.
- 284 cues were processed for re-embedding from raw `original.wav` with WeSpeaker ResNet293-LM: all 13 start-shifted cues and every unsure cue. 614 unchanged medium cues carried their pre-diar hints and scores, subject to non-person and pure-cheer cleanup.
- Start-shifted cues previously medium use Pass D: cosine ≥ 0.40, margin ≥ 0.05, duration ≥ 0.7 s. Previously unsure cues are promoted only at cosine ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s. Crowd, Fan, All, Multiple and pure JA cheers remain unsure.
- The single end-only extension (1:24:22.58) was previously unsure and was re-embedded under the promotion gate.

## Timing adjustments

| Type | Pre-diar | v01 | Segment | v01 speaker | JA | Pre-diar hint (cos / margin) | v01 hint (cos / margin) | v01 top candidate | Change |
|---|---|---|---|---|---|---|---|---|---|
| thankyou_fix | 0:25:32.93–0:25:33.25 | 0:25:34.90–0:25:37.02 | intro | Member | ありがとうございます | unsure (0.121 / 0.002) | unsure (0.469 / 0.14) | Shibui Mina | unchanged |
| onset_fix | 0:26:15.16–0:26:20.84 | 0:26:17.10–0:26:20.84 | intro | Ryuto Ayane | 愛嬌が左のほっぺにはパワーが詰まっとるっちゃん | medium Ryuto Ayane (0.75 / 0.415) | medium Ryuto Ayane (0.767 / 0.441) | Ryuto Ayane | unchanged |
| onset_fix | 0:30:05.00–0:30:09.70 | 0:30:06.80–0:30:09.70 | intro | Kitagawa Hiiro | 太陽みたいに彩やかに博多のスーパー | medium Kitagawa Hiiro (0.838 / 0.187) | medium Kitagawa Hiiro (0.839 / 0.174) | Kitagawa Hiiro | unchanged |
| thankyou_fix | 0:31:21.43–0:31:21.83 | 0:31:22.23–0:31:24.53 | intro | Member | ありがとうございます | unsure (0.098 / 0.021) | unsure (0.471 / 0.116) | Kurihara Sae | unchanged |
| onset_fix | 0:37:23.69–0:37:26.49 | 0:37:24.95–0:37:26.49 | intro | Ikuno Rina | みんなに会いに | medium Ikuno Rina (0.575 / 0.161) | medium Ikuno Rina (0.59 / 0.129) | Ikuno Rina | unchanged |
| thankyou_fix | 0:37:37.72–0:37:38.08 | 0:37:38.61–0:37:39.89 | intro | Member | ありがとうございます | unsure (0.084 / 0.022) | unsure (0.201 / 0.065) | Yoshida Mei | unchanged |
| end_extended | 1:24:22.58–1:24:23.82 | 1:24:22.58–1:24:24.95 | mc3 | Member | 街中もこうやって | unsure (0.271 / 0.024) | unsure (0.345 / 0.022) | Shibui Mina | unchanged |
| onset_fix | 1:24:23.82–1:24:28.82 | 1:24:24.95–1:24:28.82 | mc3 | Shibui Mina | 1枚は玄関入って見えるところに置いて | medium Shibui Mina (0.692 / 0.201) | medium Shibui Mina (0.681 / 0.201) | Shibui Mina | unchanged |
| onset_fix | 1:24:47.88–1:24:51.06 | 1:24:48.95–1:24:51.06 | mc3 | Kurihara Sae | なんか私のせいみたいな | medium Ishikawa Amiyu (0.483 / 0.095) | medium Ishikawa Amiyu (0.535 / 0.081) | Ishikawa Amiyu | unchanged |
| onset_fix | 1:24:51.06–1:24:56.09 | 1:24:52.60–1:24:56.09 | mc3 | Shibui Mina | さえちゃんが話しかけてくるから悪いんですよめっちゃ | medium Shibui Mina (0.674 / 0.228) | medium Shibui Mina (0.681 / 0.231) | Shibui Mina | unchanged |
| onset_fix | 1:27:07.82–1:27:13.62 | 1:27:09.00–1:27:13.62 | mc3 | Member | お金持ち? | unsure (0.34 / 0.027) | unsure (0.21 / 0.004) | Fujino Kokoha | unchanged |
| thankyou_fix | 1:27:56.38–1:27:56.74 | 1:27:57.56–1:27:58.53 | mc3 | Member | ありがとうございます | unsure (0.091 / 0.016) | unsure (0.478 / 0.092) | Ikuno Rina | unchanged |
| onset_fix | 1:58:14.54–1:58:18.22 | 1:58:13.36–1:58:18.22 | final_outro | Ryuto Ayane | 皆さんの気持ちを込めて私たちが皆様のことをお見送りさせていただきます | medium Ryuto Ayane (0.772 / 0.286) | medium Ryuto Ayane (0.809 / 0.297) | Ryuto Ayane | unchanged |
| onset_fix | 2:03:33.70–2:03:36.66 | 2:03:35.20–2:03:36.66 | post_show | Member | ありがとうございます、教えてくれて | unsure (0.546 / 0.036) | medium Ishikawa Amiyu (0.605 / 0.174) | Ishikawa Amiyu | promoted |

## Non-person and pure-cheer cleanup

None.

All non-person rows are unsure: {'All': 1, 'Crowd': 17}. All 49 pure JA cheer rows are unsure.

## Promotions from unsure to medium

| Start | Segment | v01 speaker | Hint | Cos | Margin | EN | JA |
|---|---|---|---|---|---|---|---|
| 2:03:35.20 | post_show | Member | Ishikawa Amiyu | 0.605 | 0.174 | Thank you for telling me! | ありがとうございます、教えてくれて |

## Counts

**898 cues: 622 medium (620 agree with v01, 2 disagree), 276 unsure, 0 high.**
Pre-diar: 621 medium, 277 unsure.

## Medium disagreements with v01

| Start | Segment | v01 speaker | Hint | Cos | Margin | EN | JA |
|---|---|---|---|---|---|---|---|
| 1:24:48.95 | mc3 | Kurihara Sae | Ishikawa Amiyu | 0.535 | 0.081 | You're making it sound like it's my fault! | なんか私のせいみたいな |
| 2:03:35.20 | post_show | Member | Ishikawa Amiyu | 0.605 | 0.174 | Thank you for telling me! | ありがとうございます、教えてくれて |

## By segment

| Segment | Cues | Medium | Unsure | High | Overlap flags |
|---|---|---|---|---|---|
| zenza_intro | 6 | 4 | 2 | 0 | 0 |
| kage_ana | 2 | 0 | 2 | 0 | 0 |
| intro | 343 | 266 | 77 | 0 | 6 |
| mc2 | 65 | 48 | 17 | 0 | 1 |
| mc3 | 284 | 186 | 98 | 0 | 11 |
| encore_call | 1 | 0 | 1 | 0 | 0 |
| encore_mc | 2 | 1 | 1 | 0 | 0 |
| mc4 | 91 | 69 | 22 | 0 | 2 |
| final_outro | 4 | 4 | 0 | 0 | 0 |
| post_show | 100 | 44 | 56 | 0 | 5 |

## Overlaps

`possible_overlaps_v01.tsv` retains all 25 flags in the 18-column 250320 layout. Confidence: {'medium': 21, 'unsure': 4}. Segments: {'intro': 6, 'mc2': 1, 'mc3': 11, 'mc4': 2, 'post_show': 5}.
English text, Japanese text, main speaker and main confidence are updated to v01. `second_voice` is `?` on every row, and every `change_time` is within its cue. Flags are for review only.

- Timing update at 1:24:23.82 → 1:24:24.95: cue_start 1:24:23.82 → 1:24:24.95; change_time 1:24:23.82 → 1:24:24.95.

## Remaining watchouts

- kage_ana 0:04:28.42: unsure (cos 0.526, margin 0.007, runner-up Ishikawa Amiyu).
- kage_ana 0:04:37.27: unsure (cos 0.138, margin 0.02, runner-up Ishikawa Amiyu).
- Pass D diagnostically matched the first kage_ana cue (0:04:28.42) to Tsurukawa Nachi at 0.677; kage_ana is still scored only against the main cast.
- Other pre-diar watchouts in `speaker_notes.md` remain applicable.

## Input integrity

Start and end SHA-256 values match:

```
4606b85d3de4fbaafb969e7c8fe82efa75fe8e62d1c52b76e7cdf834a300af2c  /workspace/work/hkt48_20261227_h6_mokugekisha/original.wav
27ef516936632393a25d4a782f1be1b1c0e464b35f3528cd3aa05cdf2942bdce  /workspace/work/hkt48_20261227_h6_mokugekisha/versions/v01.ass
a16a06849873e139dfe4a496910f9bd7d08311b6acda20947bc3dc1114439eb2  /workspace/work/hkt48_20261227_h6_mokugekisha/versions/v01_cues.json
4c4680abc7139b33ab7fd4b7a497793e85b0a16a291eeed35f0061e729d47ea0  /workspace/work/hkt48_20261227_h6_mokugekisha/versions/v01_pre_diar_cues.json
19ffa72ba1753e9c642e8f8ebadc7808448f13590f0afbae903744084af69b05  /workspace/work/hkt48_20261227_h6_mokugekisha/diarization/speaker_hints.tsv
97c82e4dd7406870c0874055673046be530fefedaa023b6bfe7951fe94bff1e6  /workspace/work/hkt48_20261227_h6_mokugekisha/diarization/possible_overlaps.tsv
e28181516ad1cf72a9189a72a516290aae288578389debec2e5ff96c5a1a5f54  /workspace/work/hkt48_20261227_h6_mokugekisha/diarization/centroids.npz
4f5932541011fe32d0e4c64fb310725bd392170d28e0314216d267f8b814fc46  /home/box/shared/repos/HKT48Subtitles/assets/diarization/bank/index.json
dbb1ccc7754caff552ebc46347a51aaee2669bb24efc740e665d1a1133d20e98  /workspace/work/diarization_lab/.cache_models/wespeaker/voxceleb_resnet293_LM.onnx
126c3b2f2f84c0533790ba5980363ac18f3897345a3601ebe8f81377a820c697  /workspace/work/hkt48_20261227_h6_mokugekisha/diarization/centroids.json
```

HKT48Subtitles state at start:

```
e510c03a1dc85e67d1bbdb8d8c437bb3c767f31f
 M assets/hkt48/glossary.json
?? assets/hkt48/sources/q-20261228-h6-mokugekisha-261227.md
?? "unreviewedShows/stages/2026/HKT48 261227 H6 LOD 1700 1080p DMM HD@UNITEDLAB/"
```

HKT48Subtitles state at end:

```
e510c03a1dc85e67d1bbdb8d8c437bb3c767f31f
 M assets/hkt48/glossary.json
?? assets/hkt48/sources/q-20261228-h6-mokugekisha-261227.md
?? "unreviewedShows/stages/2026/HKT48 261227 H6 LOD 1700 1080p DMM HD@UNITEDLAB/"
```

This run did not modify the repository or voice bank and staged or committed nothing.
