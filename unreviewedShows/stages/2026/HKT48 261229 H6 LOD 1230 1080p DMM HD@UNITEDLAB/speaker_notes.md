# Speaker notes — 261229 H6 Mokugekisha 12:30, remap onto v01

HKT48 261229 H6 LOD 1230 1080p DMM HD@UNITEDLAB. Unreviewed show; no voice-bank changes and no commits. Pass D hints and E17 flags remapped onto versions/v01.ass and versions/v01_cues.json (952 cues). These are voice scores only; nobody has checked them by ear.

speaker_hints_v01.tsv and speaker_hints_review_fullname_v01.tsv are byte-identical. Both have the same 11 columns as Pass D, with top_candidate last. current_tag is Subtitleist's v01 tag; hint_name comes only from the voice.

**952 cues: 675 medium, 277 unsure, 0 high.** Of the medium hints, 675 agree with v01 tags and 0 disagree (0 tagged Member, 0 tagged as another speaker).

## Cue differences

Matched by time and Japanese text against versions/v01_pre_diar_cues.json. Confirmed 9 differences: 6 timing only, 1 timing and Japanese text, 0 Japanese text only, 2 added and 0 removed. The other 943 cues have the same time and Japanese text. This matches versions/v01_cues_diff.txt exactly.

Segment labels changed relative to the Pass D hints on 2 cue(s): 0:04:29.27 zenza_outro → kage_ana, 0:04:37.30 zenza_outro → kage_ana.
Changes in the cue lists' segment labels: zenza_outro → kage_ana: 2, insert → end_greetings: 53. Pass D had already assigned the closing cues to end_greetings.

## Method

- Saved 261229 centroids reproduce all 950 scored Pass D rows. Only zenza_intro is scored against the guests Yamakawa Maria and Tsurukawa Nachi. All other segments, including kage_ana and end_greetings, use the 16 main members.
- Carried 676 previously medium cues with unchanged audio windows or reading-time end extensions (0 end extensions). A segment relabel alone does not trigger re-embedding.
- Re-embedded 276 cues from raw original.wav with WeSpeaker ResNet293-LM: start-shifted, shortened or re-split, merged, added, and all previously unsure cues, including unsure cues whose window did not change. No denoised audio was used.
- Previously medium cues whose start shifted or whose end was shortened keep the Pass D gate, as in the 261228 KIV4 remap: cos ≥ 0.40, margin ≥ 0.05, duration ≥ 0.7 s. They are labeled with the new top candidate, which can differ from the previous one.
- Previously unsure and added cues become medium only at cos ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s. Zenza guests also need cos ≥ 0.60; zenza promotion additionally needs margin ≥ 0.10, with margin ≥ 0.05 for a previously medium re-embedded zenza cue.
- Crowd, Fan, All, Multiple and pure JA cheers remain unsure.

## Promotions, demotions and flips

### Promotions

None.

### Demotions

| v01 time | Type | v01 tag | Pass D hint (cos / margin) | v01 hint | Cos | Margin | Runner-up | JA |
|---|---|---|---|---|---|---|---|---|
| 0:25:09.27–0:25:10.37 | unchanged | Crowd | Nakano Minami (0.584 / 0.121) | unsure | 0.584 | 0.121 | Kitagawa Hiiro | 「キラキラ」 |
| 0:31:18.63–0:31:19.75 | unchanged | Crowd | Shibui Mina (0.499 / 0.132) | unsure | 0.499 | 0.132 | Ishikawa Amiyu | 「ゆいぱん」 |
| 0:44:28.47–0:44:29.73 | unchanged | Crowd | Ishikawa Amiyu (0.450 / 0.058) | unsure | 0.450 | 0.058 | Fujino Kokoha | 「ココハー」 |

### Flips between medium speakers

None.

### Non-person and pure-cheer cleanup

| v01 time | v01 tag | Previous hint | Reason |
|---|---|---|---|
| 0:25:09.27 | Crowd | Nakano Minami | nonperson_Crowd |
| 0:31:18.63 | Crowd | Shibui Mina | nonperson_Crowd |
| 0:44:28.47 | Crowd | Ishikawa Amiyu | nonperson_Crowd |

All 29 cues tagged Crowd, Fan, All or Multiple ({'Crowd': 29}) and all 63 pure JA cheer cues are unsure.

## Medium disagreements with v01

None.

## Requested voice checks

### Added and retimed closing cues

| v01 time | v01 tag | Hint | Confidence | Top candidate | Cos | Margin | Runner-up | JA | Result |
|---|---|---|---|---|---|---|---|---|---|
| 2:06:07.82–2:06:10.52 | Member | unsure | unsure | Toyonaga Aki | 0.270 | 0.061 | Ryuto Ayane (0.209) | 「ゆうにゃちゃん待ってるよ、待ってるよ」 | unsure; top candidate differs from the tag |
| 2:06:11.36–2:06:12.50 | Member | unsure | unsure | Yoshida Mei | 0.298 | 0.005 | Ryuto Ayane (0.294) | 「帰ってきました」 | unsure; top candidate differs from the tag |
| 2:06:19.50–2:06:23.06 | Ichimura Airi | Ichimura Airi | medium | Ichimura Airi | 0.599 | 0.292 | Ikuno Rina (0.306) | 「いやでも鼻で笑われると思ってたらね、思ってくれた。」 | agrees |

### Every cue in zenza_intro and kage_ana

| Segment | v01 time | v01 tag | Hint | Confidence | Top candidate | Cos | Margin | Runner-up | JA | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| zenza_intro | 0:00:11.22–0:00:15.28 | Member | unsure | unsure | Yamakawa Maria | 0.595 | 0.256 | Tsurukawa Nachi (0.338) | 「これから始まりますチームHさんの公演では公演の前」 | unsure; top candidate differs from the tag |
| zenza_intro | 0:00:15.28–0:00:19.18 | Yamakawa Maria | Yamakawa Maria | medium | Yamakawa Maria | 0.792 | 0.341 | Tsurukawa Nachi (0.451) | 「に私たち 全座ガールズが一曲披露させていただきます」 | agrees |
| zenza_intro | 0:00:20.42–0:00:21.66 | Member | unsure | unsure | Yamakawa Maria | 0.567 | 0.313 | Tsurukawa Nachi (0.253) | 「山川まりあです」 | unsure; top candidate differs from the tag |
| zenza_intro | 0:00:24.25–0:00:25.51 | Member | unsure | unsure | Tsurukawa Nachi | 0.598 | 0.204 | Yamakawa Maria (0.394) | 「鶴川なちです」 | unsure; top candidate differs from the tag |
| zenza_intro | 0:00:28.79–0:00:32.27 | Yamakawa Maria | Yamakawa Maria | medium | Yamakawa Maria | 0.640 | 0.303 | Tsurukawa Nachi (0.337) | 「それでは聴いてください ミニスカートの妖精」 | agrees |
| kage_ana | 0:04:29.27–0:04:32.13 | Member | unsure | unsure | Ishikawa Amiyu | 0.365 | 0.038 | Ryuto Ayane (0.327) | 「目撃者公演、始まりまーす!」 | unsure; top candidate differs from the tag |
| kage_ana | 0:04:37.30–0:04:40.30 | Member | unsure | unsure | Shibui Mina | 0.114 | 0.001 | Ryuto Ayane (0.113) | 「HKT48」 | unsure; top candidate differs from the tag |

Unsure rows remain unreliable even where the top candidate matches the v01 tag.

| Segment | v01 time | Eligible scores | Guest scores |
|---|---|---|---|
| zenza_intro | 0:00:11.22 | guests only | Yamakawa Maria 0.595; Tsurukawa Nachi 0.338 |
| zenza_intro | 0:00:15.28 | guests only | Yamakawa Maria 0.792; Tsurukawa Nachi 0.451 |
| zenza_intro | 0:00:20.42 | guests only | Yamakawa Maria 0.567; Tsurukawa Nachi 0.253 |
| zenza_intro | 0:00:24.25 | guests only | Yamakawa Maria 0.394; Tsurukawa Nachi 0.598 |
| zenza_intro | 0:00:28.79 | guests only | Yamakawa Maria 0.640; Tsurukawa Nachi 0.337 |
| kage_ana | 0:04:29.27 | main cast only | Yamakawa Maria 0.290; Tsurukawa Nachi 0.386 (diagnostic only) |
| kage_ana | 0:04:37.30 | main cast only | Yamakawa Maria 0.140; Tsurukawa Nachi 0.036 (diagnostic only) |

### Main-cast diagnostic for zenza_intro and Pass D comparison for kage_ana

| v01 time | Segment | Comparison | Result |
|---|---|---|---|
| 0:00:11.22 | zenza_intro | main cast (diagnostic only) | Ryuto Ayane 0.544; Kurihara Sae 0.525 |
| 0:00:15.28 | zenza_intro | main cast (diagnostic only) | Kurihara Sae 0.657; Ryuto Ayane 0.538 |
| 0:00:20.42 | zenza_intro | main cast (diagnostic only) | Ishikawa Amiyu 0.441; Kurihara Sae 0.436 |
| 0:00:24.25 | zenza_intro | main cast (diagnostic only) | Matsunaga Yui 0.467; Ishikawa Amiyu 0.440 |
| 0:00:28.79 | zenza_intro | main cast (diagnostic only) | Fujino Kokoha 0.490; Kurihara Sae 0.472 |
| 0:04:29.27 | kage_ana | Pass D (zenza_outro, guests): unsure; top Tsurukawa Nachi 0.386; runner-up Yamakawa Maria | v01: unsure; top Ishikawa Amiyu 0.365; hint unchanged |
| 0:04:37.30 | kage_ana | Pass D (zenza_outro, guests): unsure; top Yamakawa Maria 0.140; runner-up Tsurukawa Nachi | v01: unsure; top Shibui Mina 0.114; hint unchanged |

## Overlaps

possible_overlaps_v01.tsv keeps the same 25 flags in the 18-column layout; no flags were reselected. Text and Japanese text are updated to v01. Following previous remaps, main_speaker is the v01 tag and main_confidence is the confidence of the voice hint. second_voice is ? on every row, and every change_time lies inside its cue.

| Pass D cue | v01 cue | Type | Main speaker | Confidence | Voice hint | Change time | Rank conf: Pass D → v01 | Changed columns |
|---|---|---|---|---|---|---|---|---|
| 0:29:01.58–0:29:05.20 | 0:29:01.58–0:29:05.20 | unchanged | Ryuto Ayane | medium | Ryuto Ayane | 0:29:01.58 | 0.983 → 0.983 | text |
| 0:33:40.26–0:33:43.14 | 0:33:40.26–0:33:43.14 | unchanged | Toyonaga Aki | medium | Toyonaga Aki | 0:33:41.67 | 0.982 → 0.982 | text |
| 0:39:27.15–0:39:31.43 | 0:39:27.15–0:39:31.43 | unchanged | Ishikawa Amiyu | medium | Ishikawa Amiyu | 0:39:29.24 | 0.989 → 0.989 | text |
| 0:39:31.43–0:39:35.47 | 0:39:31.43–0:39:35.47 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 0:39:32.69 | 1.0 → 1.0 | text |
| 0:41:02.80–0:41:06.82 | 0:41:02.80–0:41:06.82 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 0:41:02.80 | 0.986 → 0.986 | text |
| 0:41:06.82–0:41:10.60 | 0:41:06.82–0:41:10.60 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 0:41:06.89 | 0.988 → 0.988 | text |
| 0:45:44.50–0:45:48.64 | 0:45:44.50–0:45:48.64 | unchanged | Ishimatsu Yuina | medium | Ishimatsu Yuina | 0:45:44.50 | 0.975 → 0.975 | text |
| 0:47:02.31–0:47:05.33 | 0:47:02.31–0:47:05.33 | unchanged | Shibui Mina | medium | Shibui Mina | 0:47:02.31 | 0.987 → 0.987 | text |
| 0:47:05.33–0:47:09.17 | 0:47:05.33–0:47:09.17 | unchanged | Shibui Mina | medium | Shibui Mina | 0:47:05.36 | 0.998 → 0.998 | text |
| 1:09:40.89–1:09:44.73 | 1:09:40.89–1:09:44.73 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 1:09:43.20 | 0.994 → 0.994 | text |
| 1:10:10.33–1:10:13.01 | 1:10:10.33–1:10:13.01 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 1:10:10.94 | 0.977 → 0.977 | text |
| 1:24:13.57–1:24:19.33 | 1:24:13.57–1:24:19.33 | unchanged | Fuchigami Mai | medium | Fuchigami Mai | 1:24:13.57 | 0.995 → 0.995 | text |
| 1:25:13.70–1:25:19.46 | 1:25:13.70–1:25:19.46 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 1:25:13.70 | 0.98 → 0.98 | text |
| 1:25:22.24–1:25:26.78 | 1:25:22.24–1:25:26.78 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 1:25:22.38 | 0.992 → 0.992 | text |
| 1:25:34.86–1:25:37.52 | 1:25:34.86–1:25:37.52 | unchanged | Yamauchi Yuna | medium | Yamauchi Yuna | 1:25:34.86 | 0.991 → 0.991 | text |
| 1:26:56.84–1:27:00.61 | 1:26:59.09–1:27:00.61 | start_shifted | Kitagawa Hiiro | medium | Kitagawa Hiiro | 1:26:59.09 | 0.985 → 0.586 | cue_start, text, change_time, conf, margin, sl |
| 1:27:37.72–1:27:42.70 | 1:27:37.72–1:27:42.70 | unchanged | Ishikawa Amiyu | medium | Ishikawa Amiyu | 1:27:37.87 | 0.976 → 0.976 | text |
| 1:29:01.76–1:29:04.32 | 1:29:01.76–1:29:04.32 | unchanged | Member | unsure | unsure | 1:29:01.83 | 0.984 → 0.984 | text, main_speaker |
| 1:30:16.65–1:30:19.87 | 1:30:16.65–1:30:19.87 | unchanged | Yanase Reia | medium | Yanase Reia | 1:30:16.65 | 0.997 → 0.997 | text |
| 1:30:24.61–1:30:28.13 | 1:30:24.61–1:30:28.13 | unchanged | Yanase Reia | medium | Yanase Reia | 1:30:25.02 | 0.996 → 0.996 | text |
| 1:30:57.72–1:31:00.38 | 1:30:57.72–1:31:00.38 | unchanged | Toyonaga Aki | medium | Toyonaga Aki | 1:30:57.72 | 0.993 → 0.993 | text |
| 1:31:28.62–1:31:31.36 | 1:31:28.62–1:31:31.36 | unchanged | Ichimura Airi | medium | Ichimura Airi | 1:31:28.62 | 0.978 → 0.978 | text |
| 1:32:51.30–1:32:53.54 | 1:32:51.30–1:32:53.54 | unchanged | Member | unsure | unsure | 1:32:51.30 | 0.981 → 0.981 | text, main_speaker |
| 1:33:00.26–1:33:03.34 | 1:33:00.26–1:33:03.34 | unchanged | Ichimura Airi | medium | Ichimura Airi | 1:33:00.48 | 0.979 → 0.979 | text |
| 1:33:06.80–1:33:10.14 | 1:33:06.80–1:33:10.14 | unchanged | Member | unsure | unsure | 1:33:06.80 | 0.999 → 0.999 | text, main_speaker |

E17 was recomputed on the changed windows of 1 flagged cue(s) and ranked against the existing scores. Weak flags: 1:26:59.09. Weak flags are retained because the remap updates existing flags rather than reselecting them.
- 1:26:56.84|1:27:00.61 → 1:26:59.09–1:27:00.61: recomputed E17 rank 58.6% (position 395 of 952), overlap integral 0.255 s.

## By segment

| Segment | Cues | Medium | Unsure | Overlap flags |
|---|---|---|---|---|
| zenza_intro | 5 | 2 | 3 | 0 |
| kage_ana | 2 | 0 | 2 | 0 |
| intro | 542 | 406 | 136 | 9 |
| mc2 | 47 | 29 | 18 | 2 |
| mc3 | 234 | 163 | 71 | 14 |
| encore_tail | 1 | 0 | 1 | 0 |
| encore_mc | 1 | 0 | 1 | 0 |
| mc4 | 65 | 55 | 10 | 0 |
| end_greetings | 55 | 20 | 35 | 0 |

## All retimed and added cues

| Type | Pass D time | v01 time | v01 tag | Pass D hint (cos / margin) | v01 hint | Top candidate | Cos | Margin | Runner-up | Gate | Change |
|---|---|---|---|---|---|---|---|---|---|---|---|
| start_shifted | 0:30:01.37–0:30:01.69 | 0:30:03.25–0:30:04.31 | Member | unsure (0.115 / 0.002) | unsure | Fuchigami Mai | 0.547 | 0.193 | Kurihara Sae | promotion | same |
| start_shifted | 0:32:27.92–0:32:28.28 | 0:32:31.69–0:32:33.06 | Member | unsure (0.131 / 0.009) | unsure | Toyonaga Aki | 0.635 | 0.276 | Matsunaga Yui | promotion | same |
| start_shifted | 0:34:32.96–0:34:33.32 | 0:34:34.62–0:34:36.25 | Member | unsure (0.113 / 0.011) | unsure | Kurihara Sae | 0.362 | 0.039 | Toyonaga Aki | promotion | same |
| start_shifted | 0:39:54.58–0:39:54.98 | 0:39:58.03–0:39:58.90 | Member | unsure (0.123 / 0.037) | unsure | Kurihara Sae | 0.471 | 0.047 | Yamauchi Yuna | promotion | same |
| start_shifted | 1:25:43.42–1:25:47.26 | 1:25:45.36–1:25:47.26 | Member | unsure (0.477 / 0.042) | unsure | Kurihara Sae | 0.527 | 0.092 | Fuchigami Mai | promotion | same |
| start_shifted | 1:26:56.84–1:27:00.61 | 1:26:59.09–1:27:00.61 | Kitagawa Hiiro | Kitagawa Hiiro (0.691 / 0.148) | Kitagawa Hiiro | Kitagawa Hiiro | 0.718 | 0.191 | Ishikawa Amiyu | pass_d | same |
| added |  | 2:06:07.82–2:06:10.52 | Member |  | unsure | Toyonaga Aki | 0.270 | 0.061 | Ryuto Ayane | promotion | same |
| added |  | 2:06:11.36–2:06:12.50 | Member |  | unsure | Yoshida Mei | 0.298 | 0.005 | Ryuto Ayane | promotion | same |
| start_shifted | 2:06:20.00–2:06:23.06 | 2:06:19.50–2:06:23.06 | Ichimura Airi | Ichimura Airi (0.560 / 0.284) | Ichimura Airi | Ichimura Airi | 0.599 | 0.292 | Ikuno Rina | pass_d | same |

## Input integrity

Start and end SHA-256 values match for 167 input, model and existing Pass D files and 61 voice-bank files. Full manifests are in remap_v01_work/.

```
38e53e771f63104f80b21914c08d61fdaaff940710308d261895c5d12061d5e8  /workspace/work/hkt48_20261229_h6_mokugekisha_1230/versions/v01.ass
5a8cfbf73a1282fbc07235fc3f1fdee14a8122b2b46a0d82c1cf776aed0a3e70  /workspace/work/hkt48_20261229_h6_mokugekisha_1230/versions/v01_cues.json
83d19335673be0d6e08f9eedb9a93ae06cc00ee3bc6ddd58e31e46b5178eef81  /workspace/work/hkt48_20261229_h6_mokugekisha_1230/versions/v01_pre_diar_cues.json
78a0cd69489d670d2c81ecbb4c6a59e3ebd79cc3103266356146f1beb1ae4ed3  /workspace/work/hkt48_20261229_h6_mokugekisha_1230/diarization/centroids.npz
a9c09bf28ef6b062bc6a910b430836d939846ef11791e2d6827f3c34d5888271  /workspace/work/hkt48_20261229_h6_mokugekisha_1230/original.wav
```
