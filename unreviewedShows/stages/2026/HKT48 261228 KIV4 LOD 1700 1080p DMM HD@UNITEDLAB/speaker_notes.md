# Speaker notes — 261228 KIV4 Kokoten, remap onto v01

HKT48 261228 KIV4 LOD 1700 1080p DMM HD@UNITEDLAB. Unreviewed show; no voice-bank changes. Pass D hints and E17 flags remapped onto versions/v01.ass and versions/v01_cues.json (944 cues).
speaker_hints_v01.tsv and speaker_hints_review_fullname_v01.tsv are byte-identical. Both append top_candidate as column 11: the best-scoring full name on every scored row, including unsure rows. current_tag is Subtitleist's v01 tag; hint_name comes only from the voice.

**944 cues: 665 medium, 279 unsure, 0 high.** Of the medium hints, 664 agree with v01 tags and 1 disagree (1 tagged Member, 0 tagged as another speaker).

## Cue differences

Matched by time and Japanese text, because v01 cue IDs were renumbered after merges. Confirmed: 4 timing only, 36 Japanese text only, 28 both timing and Japanese text, and 6 old cues removed. That is 74 differences. The other 876 cues have the same time and Japanese text. The merged cues themselves are included in the count of cues with both changes; 4 merged v01 cues absorbed the removed cues. No added cues and no fully split cues were found.

| Pass D cues | Merged v01 cue | Segment | JA | Pass D hints (cos / margin) | v01 hint (cos / margin) |
|---|---|---|---|---|---|
| 0:42:12.47–0:42:13.63; 0:42:14.00–0:42:16.40 | 0:42:12.47–0:42:16.40 | intro | 「ここにだって天使はここにいる公園をお届けします」 | Akiyoshi Yuka (0.602 / 0.101); Akiyoshi Yuka (0.781 / 0.228) | Akiyoshi Yuka (0.827 / 0.205) |
| 2:03:50.94–2:03:53.78; 2:03:54.46–2:03:54.98; 2:03:55.00–2:03:56.22 | 2:03:50.94–2:03:56.22 | graduation | 「この今ユナイテッドラボさんをお借りしている期間に卒業を発表させていただきました」 | Akiyoshi Yuka (0.809 / 0.239); unsure (0.333 / 0.040); Akiyoshi Yuka (0.711 / 0.201) | Akiyoshi Yuka (0.855 / 0.248) |
| 2:04:10.46–2:04:10.86; 2:04:11.74–2:04:13.64; 2:04:13.64–2:04:15.14 | 2:04:10.46–2:04:15.14 | graduation | 「それは劇場公演に1000回出演することです」 | unsure (0.224 / 0.041); Akiyoshi Yuka (0.693 / 0.249); Akiyoshi Yuka (0.596 / 0.120) | Akiyoshi Yuka (0.769 / 0.250) |
| 2:04:30.66–2:04:31.06; 2:04:31.06–2:04:35.02 | 2:04:30.66–2:04:34.54 | graduation | 「でもでもいろんな苦境をコロナ禍とか」 | unsure (0.239 / 0.017); Akiyoshi Yuka (0.790 / 0.252) | Akiyoshi Yuka (0.746 / 0.248) |

## Method

- Saved 261228 centroids reproduce all 948 scored Pass D rows. Zenza segments are scored only against Yamakawa Maria and Tsurukawa Nachi; all other segments, including end_greetings, use the 16 main members.
- Carried 638 previously medium cues with unchanged audio windows or reading-time end extensions (2 end extensions). Text-only edits do not change the audio window.
- Re-embedded 306 cues from raw original.wav with WeSpeaker ResNet293-LM: start-shifted, shortened or re-split, merged, added, and previously unsure cues, including unsure cues whose window did not change. No denoised audio was used.
- Previously medium cues whose start shifted or whose end was shortened keep the Pass D gate: cos ≥ 0.40, margin ≥ 0.05, duration ≥ 0.7 s. This follows the newest template (261227 H6), extended to end-shortened re-splits. The 261226 KIV4 template instead used 0.50/0.10 for every re-embedded cue.
- Merged cues use the full new window. A merged cue uses the Pass D gate if all of its components were medium for the same speaker; otherwise it uses the stricter promotion gate.
- Previously unsure and added cues become medium only at cos ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s. Zenza guests also need cos ≥ 0.60; zenza promotion additionally needs margin ≥ 0.10, with margin ≥ 0.05 for a previously medium re-embedded zenza cue.
- Crowd, Fan, All, Multiple and pure JA cheers remain unsure.

## Promotions, demotions and flips

### Promotions

| v01 time | Type | v01 tag | Pass D hint (cos / margin) | v01 hint | Cos | Margin | Runner-up | JA |
|---|---|---|---|---|---|---|---|---|
| 1:06:25.32–1:06:26.68 | start_shifted | Member | unsure (0.555 / 0.013) | Nagano Rara | 0.616 | 0.220 | Izawa Miyu | 「あ、すいません。間違えました。」 |

### Demotions

| v01 time | Type | v01 tag | Pass D hint (cos / margin) | v01 hint | Cos | Margin | Runner-up | JA |
|---|---|---|---|---|---|---|---|---|
| 2:05:57.51–2:06:00.30 | end_shortened | Imamura Maria | Imamura Maria (0.560 / 0.055) | unsure | 0.552 | 0.009 | Eura Yuka | 「すごく先輩なのに」 |

### Flips between medium speakers

None.

### Non-person and pure-cheer cleanup

None.

All 11 cues tagged Crowd, Fan, All or Multiple ({'Crowd': 11}) and all 73 pure JA cheer cues are unsure.

## Medium disagreements with v01

| v01 time | v01 tag | Hint | Confidence | Top candidate | Cos | Margin | Runner-up | JA |
|---|---|---|---|---|---|---|---|---|
| 1:06:25.32–1:06:26.68 | Member | Nagano Rara | medium | Nagano Rara | 0.616 | 0.220 | Izawa Miyu (0.397) | 「あ、すいません。間違えました。」 |

## Requested tag checks

### Graduation and Radio Name

| Pass D time | v01 time | v01 tag | Hint | Confidence | Top candidate | Cos | Margin | Runner-up | JA | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| 2:01:13.30 | 2:01:13.30–2:01:14.80 | Akiyoshi Yuka | unsure | unsure | Akiyoshi Yuka | 0.569 | 0.002 | Tachibana Kokoro (0.566) | 「AKB48が大好きだった」 | unsure; top candidate matches the tag |
| 2:03:54.46 | 2:03:50.94–2:03:56.22 | Akiyoshi Yuka | Akiyoshi Yuka | medium | Akiyoshi Yuka | 0.855 | 0.248 | Tachibana Kokoro (0.607) | 「この今ユナイテッドラボさんをお借りしている期間に卒業を発表させていただきました」 | agrees |
| 2:04:10.46 | 2:04:10.46–2:04:15.14 | Akiyoshi Yuka | Akiyoshi Yuka | medium | Akiyoshi Yuka | 0.769 | 0.250 | Ihara Hanna (0.520) | 「それは劇場公演に1000回出演することです」 | agrees |
| 2:04:30.66 | 2:04:30.66–2:04:34.54 | Akiyoshi Yuka | Akiyoshi Yuka | medium | Akiyoshi Yuka | 0.746 | 0.248 | Ihara Hanna (0.498) | 「でもでもいろんな苦境をコロナ禍とか」 | agrees |
| 2:06:14.36 | 2:06:14.36–2:06:17.10 | Imamura Maria | unsure | unsure | Imamura Maria | 0.674 | 0.046 | Akiyoshi Yuka (0.628) | 「たくさん教えていただいたものもたくさんあって」 | unsure; top candidate matches the tag |
| 2:06:23.25 | 2:06:23.25–2:06:27.63 | Imamura Maria | unsure | unsure | Akiyoshi Yuka | 0.683 | 0.022 | Imamura Maria (0.661) | 「私たちもすごく楽しく過ごせてたのでいっぱい実ったね」 | unsure; top candidate differs from the tag |
| 0:13:14.24 | 0:13:14.24–0:13:18.84 | Akiyoshi Yuka | Akiyoshi Yuka | medium | Akiyoshi Yuka | 0.553 | 0.064 | Tachibana Kokoro (0.490) | 「はーい、今日のDJは、ゆかちゃんこと、秋吉ゆかでーす！」 | agrees |

Radio Name DJ line: Akiyoshi Yuka 0.553, Eura Yuka 0.289. The voice still favors Akiyoshi Yuka over Eura Yuka, with the same moderate evidence as in Pass D; see the pooled scores in speaker_notes.md.

### Zenza

| v01 time | v01 tag | Hint | Confidence | Top candidate | Cos | Margin | Runner-up | JA | Flag |
|---|---|---|---|---|---|---|---|---|---|
| 0:00:14.29–0:00:15.05 | Member | unsure | unsure | Yamakawa Maria | 0.263 | 0.075 | Tsurukawa Nachi (0.188) | 「これから始まります。」 | below guest cutoff 0.60 |
| 0:00:15.25–0:00:17.63 | Yamakawa Maria | Yamakawa Maria | medium | Yamakawa Maria | 0.620 | 0.192 | Tsurukawa Nachi (0.427) | 「チームKIVさんの公演では、」 |  |
| 0:00:17.63–0:00:22.05 | Yamakawa Maria | Yamakawa Maria | medium | Yamakawa Maria | 0.667 | 0.277 | Tsurukawa Nachi (0.390) | 「公演の前に私たち前座ガールズが一曲披露させていただきます。」 |  |
| 0:00:23.28–0:00:24.32 | Tsurukawa Nachi | unsure | unsure | Tsurukawa Nachi | 0.531 | 0.163 | Yamakawa Maria (0.368) | 「靏川那智です。」 | below guest cutoff 0.60 |
| 0:00:27.35–0:00:28.67 | Yamakawa Maria | unsure | unsure | Yamakawa Maria | 0.425 | 0.250 | Tsurukawa Nachi (0.175) | 「山川万里愛です。」 | below guest cutoff 0.60 |
| 0:00:28.67–0:00:29.54 | Member | unsure | unsure | Yamakawa Maria | 0.182 | 0.032 | Tsurukawa Nachi (0.150) | 「まりあ！」 | below guest cutoff 0.60 |
| 0:00:32.56–0:00:33.44 | Yamakawa Maria | unsure | unsure | Yamakawa Maria | 0.590 | 0.266 | Tsurukawa Nachi (0.324) | 「では聴いてください。」 | below guest cutoff 0.60 |
| 0:00:34.12–0:00:35.08 | Member | unsure | unsure | Yamakawa Maria | 0.396 | 0.013 | Tsurukawa Nachi (0.383) | 「隣のバナナ」 | below guest cutoff 0.60 |
| 0:03:00.12–0:03:01.88 | Member | unsure | unsure | Tsurukawa Nachi | 0.035 | 0.011 | Yamakawa Maria (0.024) | 「ねえねえ、なっちなっち」 | below guest cutoff 0.60 |
| 0:03:01.88–0:03:02.78 | Member | unsure | unsure | Yamakawa Maria | 0.305 | 0.041 | Tsurukawa Nachi (0.264) | 「ちょっと待った」 | below guest cutoff 0.60 |
| 0:03:03.60–0:03:05.14 | Tsurukawa Nachi | unsure | unsure | Tsurukawa Nachi | 0.535 | 0.187 | Yamakawa Maria (0.347) | 「まりたんが、あんたずるいよ」 | below guest cutoff 0.60 |
| 0:03:05.14–0:03:07.54 | Tsurukawa Nachi | Tsurukawa Nachi | medium | Tsurukawa Nachi | 0.617 | 0.297 | Yamakawa Maria (0.320) | 「なっちだっていろんなこと知ってるんだよ」 |  |
| 0:03:07.54–0:03:09.54 | Yamakawa Maria | unsure | unsure | Yamakawa Maria | 0.373 | 0.108 | Tsurukawa Nachi (0.265) | 「えー、じゃあどんなこと知ってるの？」 | below guest cutoff 0.60 |
| 0:03:10.26–0:03:12.92 | Member | unsure | unsure | Tsurukawa Nachi | 0.460 | 0.080 | Yamakawa Maria (0.380) | 「じゃあ、確定申告って知ってる？」 | below guest cutoff 0.60 |
| 0:03:13.44–0:03:16.08 | Member | unsure | unsure | Yamakawa Maria | 0.301 | 0.037 | Tsurukawa Nachi (0.264) | 「ええ？知ってるって言ってる！」 | below guest cutoff 0.60 |
| 0:03:16.30–0:03:17.56 | Yamakawa Maria | unsure | unsure | Yamakawa Maria | 0.497 | 0.176 | Tsurukawa Nachi (0.321) | 「それって美味しいよね」 | below guest cutoff 0.60 |
| 0:03:17.56–0:03:19.78 | Tsurukawa Nachi | Tsurukawa Nachi | medium | Tsurukawa Nachi | 0.644 | 0.304 | Yamakawa Maria (0.339) | 「いやいやいや、食べ物じゃないし」 |  |
| 0:03:19.78–0:03:22.20 | Tsurukawa Nachi | unsure | unsure | Tsurukawa Nachi | 0.518 | 0.241 | Yamakawa Maria (0.278) | 「まだまだ、まりたんも一口で美味しい」 | below guest cutoff 0.60 |
| 0:03:23.40–0:03:27.84 | Member | unsure | unsure | Yamakawa Maria | 0.303 | 0.091 | Tsurukawa Nachi (0.212) | 「隣のバナナは剥きにくい」 | possibly sung; unreliable; below guest cutoff 0.60 |
| 0:03:28.40–0:03:34.34 | Yamakawa Maria | unsure | unsure | Yamakawa Maria | 0.345 | 0.141 | Tsurukawa Nachi (0.204) | 「守っているその皮が硬すぎる」 | possibly sung; unreliable; below guest cutoff 0.60 |

Zenza: 20 cues; 4 medium agree, 0 medium disagree, 16 unsure. Unsure rows remain unreliable even where the top candidate matches the v01 tag.

## Overlaps

possible_overlaps_v01.tsv keeps the same 25 flags in the 18-column layout; no flags were reselected. Text and Japanese text are updated to v01. Following previous remaps, main_speaker is the v01 tag and main_confidence is the confidence of the voice hint. second_voice is ? on every row, and every change_time lies inside its cue.

| Pass D cue | v01 cue | Type | Main speaker | Confidence | Voice hint | Change time | Rank conf: Pass D → v01 | Changed columns |
|---|---|---|---|---|---|---|---|---|
| 0:03:23.40–0:03:27.84 | 0:03:23.40–0:03:27.84 | unchanged | Member | unsure | unsure | 0:03:23.40 | 0.979 → 0.979 | text, main_speaker |
| 0:03:28.40–0:03:34.34 | 0:03:28.40–0:03:34.34 | unchanged | Yamakawa Maria | unsure | unsure | 0:03:28.88 | 0.994 → 0.994 | text, main_speaker |
| 0:25:46.06–0:25:50.40 | 0:25:46.06–0:25:50.40 | unchanged | Eguchi Kokoha | medium | Eguchi Kokoha | 0:25:46.06 | 1.0 → 1.0 | text |
| 0:27:41.41–0:27:47.83 | 0:27:41.41–0:27:47.83 | unchanged | Takemoto Kurumi | medium | Takemoto Kurumi | 0:27:44.77 | 0.985 → 0.985 | text |
| 0:32:41.39–0:32:46.29 | 0:32:41.39–0:32:46.29 | unchanged | Izawa Miyu | medium | Izawa Miyu | 0:32:41.53 | 0.988 → 0.988 | text |
| 0:33:16.15–0:33:18.37 | 0:33:16.15–0:33:18.37 | unchanged | Imamura Maria | medium | Imamura Maria | 0:33:16.15 | 0.991 → 0.991 | text |
| 0:35:23.71–0:35:30.19 | 0:35:23.71–0:35:30.19 | unchanged | Yasui Hina | medium | Yasui Hina | 0:35:23.71 | 0.984 → 0.984 | text |
| 0:35:30.75–0:35:34.63 | 0:35:30.75–0:35:34.63 | unchanged | Yasui Hina | medium | Yasui Hina | 0:35:30.75 | 0.983 → 0.983 | text |
| 0:35:35.37–0:35:37.95 | 0:35:35.37–0:35:37.95 | unchanged | Member | unsure | unsure | 0:35:35.56 | 0.996 → 0.996 | text, main_speaker |
| 0:36:27.36–0:36:31.80 | 0:36:26.24–0:36:31.80 | start_shifted | Morisaki Saaya | medium | Morisaki Saaya | 0:36:30.01 | 0.992 → 0.996 | cue_start, text, ja_text, conf, margin, sl |
| 1:06:23.90–1:06:26.68 | 1:06:25.32–1:06:26.68 | start_shifted | Member | medium | Nagano Rara | 1:06:25.32 | 0.987 → 0.66 | cue_start, text, main_speaker, main_confidence, change_time, conf, margin, sl |
| 1:06:54.60–1:06:59.46 | 1:06:54.60–1:06:59.46 | unchanged | Nagano Rara | medium | Nagano Rara | 1:06:55.45 | 0.993 → 0.993 | text |
| 1:08:32.94–1:08:38.80 | 1:08:32.94–1:08:38.80 | unchanged | Eura Yuka | medium | Eura Yuka | 1:08:32.94 | 0.998 → 0.998 | text |
| 1:08:39.20–1:08:43.82 | 1:08:39.20–1:08:43.82 | unchanged | Nagano Rara | medium | Nagano Rara | 1:08:39.20 | 0.982 → 0.982 | text |
| 1:10:46.35–1:10:49.15 | 1:10:46.35–1:10:49.15 | unchanged | Member | unsure | unsure | 1:10:46.35 | 0.986 → 0.986 | text, main_speaker |
| 1:42:12.81–1:42:16.05 | 1:42:12.81–1:42:16.05 | unchanged | Member | unsure | unsure | 1:42:12.81 | 0.976 → 0.976 | text, main_speaker |
| 1:42:31.33–1:42:36.09 | 1:42:31.33–1:42:36.09 | unchanged | Ishii Ayane | medium | Ishii Ayane | 1:42:31.33 | 0.989 → 0.989 | text |
| 1:42:52.83–1:42:55.99 | 1:42:52.83–1:42:55.99 | unchanged | Takemoto Kurumi | medium | Takemoto Kurumi | 1:42:52.83 | 0.981 → 0.981 | text |
| 1:43:17.36–1:43:21.46 | 1:43:17.36–1:43:21.46 | unchanged | Takemoto Kurumi | medium | Takemoto Kurumi | 1:43:18.09 | 0.975 → 0.975 | text |
| 1:43:24.10–1:43:29.54 | 1:43:24.10–1:43:29.54 | unchanged | Ishii Ayane | medium | Ishii Ayane | 1:43:24.10 | 0.995 → 0.995 | text |
| 1:44:09.42–1:44:12.02 | 1:44:09.42–1:44:12.02 | unchanged | Member | unsure | unsure | 1:44:09.84 | 0.977 → 0.977 | text, main_speaker |
| 1:46:43.44–1:46:49.88 | 1:46:43.44–1:46:49.88 | unchanged | Ihara Hanna | medium | Ihara Hanna | 1:46:43.44 | 0.999 → 0.999 | text |
| 1:46:50.50–1:46:54.40 | 1:46:50.50–1:46:54.40 | unchanged | Ihara Hanna | medium | Ihara Hanna | 1:46:52.71 | 0.997 → 0.997 | text |
| 2:10:55.56–2:10:58.62 | 2:10:55.56–2:10:58.62 | unchanged | Member | unsure | unsure | 2:10:56.12 | 0.98 → 0.98 | text, main_speaker |
| 2:11:18.10–2:11:21.36 | 2:11:18.10–2:11:21.36 | unchanged | Member | unsure | unsure | 2:11:18.10 | 0.978 → 0.978 | text, main_speaker |

Merges affected no overlap flags.
E17 was recomputed on the changed windows of 2 flagged cue(s) and ranked against the existing scores. Weak flags: 1:06:25.32. Weak flags are retained because the remap updates existing flags rather than reselecting them.

- 1:06:25.32–1:06:26.68: recomputed E17 rank 66.0% (position 322 of 944). The retimed cue is shorter than 1.4 s, so E17 has no voice-instability score for it; its overlap integral is 0.823 s. Treat this flag as weak.

## By segment

| Segment | Cues | Medium | Unsure | Overlap flags |
|---|---|---|---|---|
| zenza_intro | 8 | 2 | 6 | 0 |
| zenza_song_talk | 12 | 2 | 10 | 2 |
| kage_ana | 4 | 0 | 4 | 0 |
| radio_name | 11 | 4 | 7 | 0 |
| intro | 394 | 293 | 101 | 8 |
| u1_mc | 6 | 3 | 3 | 0 |
| u2_mc | 4 | 3 | 1 | 0 |
| mc2 | 132 | 93 | 39 | 5 |
| mc3 | 33 | 26 | 7 | 0 |
| encore_break | 6 | 1 | 5 | 0 |
| mc4 | 175 | 116 | 59 | 8 |
| outro | 14 | 10 | 4 | 0 |
| graduation | 106 | 93 | 13 | 0 |
| end_greetings | 4 | 3 | 1 | 0 |
| post_show | 35 | 16 | 19 | 2 |

## All retimed and merged cues

| Type | Pass D time | v01 time | v01 tag | Pass D hint (cos / margin) | v01 hint | Top candidate | Cos | Margin | Runner-up | Gate | Change |
|---|---|---|---|---|---|---|---|---|---|---|---|
| end_shortened | 0:32:14.00–0:32:18.14 | 0:32:14.00–0:32:16.44 | Izawa Miyu | Izawa Miyu (0.871 / 0.302) | Izawa Miyu | Izawa Miyu | 0.865 | 0.302 | Kuriyama Rina | pass_d | same |
| start_shifted | 0:32:18.62–0:32:21.56 | 0:32:16.44–0:32:21.56 | Izawa Miyu | Izawa Miyu (0.897 / 0.334) | Izawa Miyu | Izawa Miyu | 0.890 | 0.352 | Yasui Hina | pass_d | same |
| end_shortened | 0:34:00.08–0:34:04.06 | 0:34:00.08–0:34:03.80 | Imamura Maria | Imamura Maria (0.831 / 0.260) | Imamura Maria | Imamura Maria | 0.824 | 0.274 | Izawa Miyu | pass_d | same |
| start_shifted | 0:34:04.06–0:34:07.06 | 0:34:03.80–0:34:07.06 | Imamura Maria | Imamura Maria (0.826 / 0.235) | Imamura Maria | Imamura Maria | 0.810 | 0.201 | Eguchi Kokoha | pass_d | same |
| start_shifted | 0:34:43.54–0:34:47.36 | 0:34:44.82–0:34:47.36 | Imamura Maria | Imamura Maria (0.812 / 0.255) | Imamura Maria | Imamura Maria | 0.794 | 0.271 | Eguchi Kokoha | pass_d | same |
| end_shortened | 0:36:23.48–0:36:27.36 | 0:36:23.48–0:36:26.24 | Morisaki Saaya | Morisaki Saaya (0.753 / 0.268) | Morisaki Saaya | Morisaki Saaya | 0.770 | 0.215 | Fukui Karen | pass_d | same |
| start_shifted | 0:36:27.36–0:36:31.80 | 0:36:26.24–0:36:31.80 | Morisaki Saaya | Morisaki Saaya (0.867 / 0.237) | Morisaki Saaya | Morisaki Saaya | 0.886 | 0.285 | Fukui Karen | pass_d | same |
| end_shortened | 0:39:54.87–0:39:58.87 | 0:39:54.87–0:39:58.45 | Akiyoshi Yuka | Akiyoshi Yuka (0.828 / 0.229) | Akiyoshi Yuka | Akiyoshi Yuka | 0.817 | 0.207 | Imamura Maria | pass_d | same |
| start_shifted | 0:39:58.87–0:40:02.15 | 0:39:58.45–0:40:02.15 | Akiyoshi Yuka | Akiyoshi Yuka (0.833 / 0.271) | Akiyoshi Yuka | Akiyoshi Yuka | 0.848 | 0.269 | Tachibana Kokoro | pass_d | same |
| start_shifted | 0:40:35.55–0:40:35.91 | 0:40:37.63–0:40:38.15 | Member | unsure (0.068 / 0.020) | unsure | Izawa Miyu | 0.050 | 0.009 | Fukui Karen | promotion | same |
| merged | 0:42:12.47–0:42:13.63; 0:42:14.00–0:42:16.40 | 0:42:12.47–0:42:16.40 | Akiyoshi Yuka | Akiyoshi Yuka (0.602 / 0.101); Akiyoshi Yuka (0.781 / 0.228) | Akiyoshi Yuka | Akiyoshi Yuka | 0.827 | 0.205 | Imamura Maria | pass_d | same |
| start_shifted | 1:06:23.90–1:06:26.68 | 1:06:25.32–1:06:26.68 | Member | unsure (0.555 / 0.013) | Nagano Rara | Nagano Rara | 0.616 | 0.220 | Izawa Miyu | promotion | promoted |
| end_extended | 1:41:17.29–1:41:17.65 | 1:41:17.29–1:41:18.40 | Member | unsure (0.231 / 0.001) | unsure | Fukui Karen | 0.555 | 0.155 | Ihara Hanna | promotion | same |
| end_extended | 2:01:52.56–2:01:54.68 | 2:01:52.56–2:01:55.54 | Akiyoshi Yuka | Akiyoshi Yuka (0.741 / 0.175) | Akiyoshi Yuka | Akiyoshi Yuka | 0.741 | 0.175 | Imamura Maria | carried | same |
| start_shifted | 2:01:55.00–2:02:00.72 | 2:01:55.54–2:02:01.18 | Akiyoshi Yuka | Akiyoshi Yuka (0.835 / 0.260) | Akiyoshi Yuka | Akiyoshi Yuka | 0.842 | 0.281 | Tachibana Kokoro | pass_d | same |
| start_shifted | 2:02:00.72–2:02:06.67 | 2:02:01.18–2:02:03.98 | Akiyoshi Yuka | Akiyoshi Yuka (0.857 / 0.290) | Akiyoshi Yuka | Akiyoshi Yuka | 0.852 | 0.285 | Imamura Maria | pass_d | same |
| start_shifted | 2:02:06.67–2:02:09.67 | 2:02:05.24–2:02:08.53 | Akiyoshi Yuka | Akiyoshi Yuka (0.754 / 0.222) | Akiyoshi Yuka | Akiyoshi Yuka | 0.772 | 0.227 | Ihara Hanna | pass_d | same |
| start_shifted | 2:02:10.15–2:02:13.29 | 2:02:09.67–2:02:13.87 | Akiyoshi Yuka | Akiyoshi Yuka (0.778 / 0.259) | Akiyoshi Yuka | Akiyoshi Yuka | 0.809 | 0.301 | Tachibana Kokoro | pass_d | same |
| start_shifted | 2:02:13.29–2:02:17.25 | 2:02:13.87–2:02:17.95 | Akiyoshi Yuka | Akiyoshi Yuka (0.758 / 0.217) | Akiyoshi Yuka | Akiyoshi Yuka | 0.786 | 0.245 | Ihara Hanna | pass_d | same |
| start_shifted | 2:02:17.25–2:02:20.82 | 2:02:17.95–2:02:23.80 | Akiyoshi Yuka | Akiyoshi Yuka (0.655 / 0.145) | Akiyoshi Yuka | Akiyoshi Yuka | 0.818 | 0.254 | Tachibana Kokoro | pass_d | same |
| start_shifted | 2:02:20.82–2:02:26.20 | 2:02:23.80–2:02:26.20 | Akiyoshi Yuka | Akiyoshi Yuka (0.842 / 0.228) | Akiyoshi Yuka | Akiyoshi Yuka | 0.723 | 0.124 | Tachibana Kokoro | pass_d | same |
| end_extended | 2:03:22.86–2:03:25.36 | 2:03:22.86–2:03:26.73 | Akiyoshi Yuka | Akiyoshi Yuka (0.684 / 0.225) | Akiyoshi Yuka | Akiyoshi Yuka | 0.684 | 0.225 | Tachibana Kokoro | carried | same |
| start_shifted | 2:03:26.35–2:03:29.54 | 2:03:26.73–2:03:29.54 | Akiyoshi Yuka | Akiyoshi Yuka (0.736 / 0.252) | Akiyoshi Yuka | Akiyoshi Yuka | 0.649 | 0.219 | Tachibana Kokoro | pass_d | same |
| merged | 2:03:50.94–2:03:53.78; 2:03:54.46–2:03:54.98; 2:03:55.00–2:03:56.22 | 2:03:50.94–2:03:56.22 | Akiyoshi Yuka | Akiyoshi Yuka (0.809 / 0.239); unsure (0.333 / 0.040); Akiyoshi Yuka (0.711 / 0.201) | Akiyoshi Yuka | Akiyoshi Yuka | 0.855 | 0.248 | Tachibana Kokoro | promotion | same |
| merged | 2:04:10.46–2:04:10.86; 2:04:11.74–2:04:13.64; 2:04:13.64–2:04:15.14 | 2:04:10.46–2:04:15.14 | Akiyoshi Yuka | unsure (0.224 / 0.041); Akiyoshi Yuka (0.693 / 0.249); Akiyoshi Yuka (0.596 / 0.120) | Akiyoshi Yuka | Akiyoshi Yuka | 0.769 | 0.250 | Ihara Hanna | promotion | same |
| merged | 2:04:30.66–2:04:31.06; 2:04:31.06–2:04:35.02 | 2:04:30.66–2:04:34.54 | Akiyoshi Yuka | unsure (0.239 / 0.017); Akiyoshi Yuka (0.790 / 0.252) | Akiyoshi Yuka | Akiyoshi Yuka | 0.746 | 0.248 | Ihara Hanna | promotion | same |
| start_shifted | 2:04:35.02–2:04:38.56 | 2:04:34.54–2:04:38.56 | Akiyoshi Yuka | Akiyoshi Yuka (0.805 / 0.247) | Akiyoshi Yuka | Akiyoshi Yuka | 0.811 | 0.249 | Tachibana Kokoro | pass_d | same |
| end_shortened | 2:04:39.77–2:04:43.87 | 2:04:39.77–2:04:42.19 | Akiyoshi Yuka | Akiyoshi Yuka (0.878 / 0.261) | Akiyoshi Yuka | Akiyoshi Yuka | 0.828 | 0.269 | Tachibana Kokoro | pass_d | same |
| start_shifted | 2:04:43.87–2:04:46.03 | 2:04:42.19–2:04:47.98 | Akiyoshi Yuka | Akiyoshi Yuka (0.770 / 0.233) | Akiyoshi Yuka | Akiyoshi Yuka | 0.883 | 0.290 | Tachibana Kokoro | pass_d | same |
| start_shifted | 2:04:46.16–2:04:51.78 | 2:04:47.98–2:04:51.78 | Akiyoshi Yuka | Akiyoshi Yuka (0.847 / 0.275) | Akiyoshi Yuka | Akiyoshi Yuka | 0.793 | 0.308 | Tachibana Kokoro | pass_d | same |
| end_shortened | 2:05:57.51–2:06:01.42 | 2:05:57.51–2:06:00.30 | Imamura Maria | Imamura Maria (0.560 / 0.055) | unsure | Imamura Maria | 0.552 | 0.009 | Eura Yuka | pass_d | demoted |
| start_shifted | 2:06:03.18–2:06:05.46 | 2:06:02.68–2:06:05.46 | Imamura Maria | Imamura Maria (0.736 / 0.172) | Imamura Maria | Imamura Maria | 0.732 | 0.146 | Akiyoshi Yuka | pass_d | same |

## Input integrity

Start and end SHA-256 values match for 7 input files, 61 voice-bank files and 96 existing Pass D files. Manifests are in remap_v01_work/.

```
6b8a216e397972983bf42f2a534ab92f92fb2bd17b19011a3137198ef0dc186a  versions/v01.ass
b0291128aefed884201e25328059bbd4683314c84817bbadc34caf4c73192d76  versions/v01_cues.json
ad5944912f4d12e4a5aa2330c7ceb15be047f5ba7d538c1d396e4d4ce1114cbf  original.wav
f5d0fba499e9f1ffefbaee937e5489711db2f1eb80c8bef2f83083bb5c9a4597  versions/v01_pre_diar_cues.json
d6702cd5bbb478d678a61638f1d875a20878527c0838a8f83197afd6454380ab  subs.json
d392aa6dbba1929a913508e12c77fc43bd5a2cf252295120cb37cdbabb89deaa  segments_def.json
dbb1ccc7754caff552ebc46347a51aaee2669bb24efc740e665d1a1133d20e98  /workspace/work/diarization_lab/.cache_models/wespeaker/voxceleb_resnet293_LM.onnx
```
