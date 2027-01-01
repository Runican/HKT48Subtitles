# 261228 KIV4 Kokoten — notes

- **Title:** HKT48 261228 KIV4 LOD 1700 1080p DMM HD@UNITEDLAB
- **Show:** HKT48 Team KIV 4th stage (Kokoten), Unitedlab, 2026-12-28.
- **Status:** v02, partial user review. 944 English cues. Gate passed with 0 overlaps and 0 early-start LEAD errors.
- **Transcription:** faster-whisper large-v3 throughout, including recovery of missed speech. No separation fallback was used. The talk map was found without a stage template.

## Segments

| Segment | Start | End |
|---|---|---|
| zenza_intro | 0:00:00 | 0:00:45 |
| zenza_song_talk | 0:02:58 | 0:03:35 |
| zenza_outro | 0:03:58 | 0:04:16 |
| kage_ana | 0:04:16 | 0:05:15 |
| radio_name | 0:12:55 | 0:13:45 |
| intro | 0:22:14 | 0:42:48 |
| u1_mc | 0:47:20 | 0:47:58 |
| u2_mc | 0:52:18 | 0:52:50 |
| mc2 | 1:05:05 | 1:11:22 |
| mc3 | 1:23:40 | 1:25:42 |
| encore_break | 1:29:40 | 1:37:35 |
| mc4 | 1:41:03 | 1:48:40 |
| outro | 1:56:40 | 1:57:25 |
| graduation | 1:59:55 | 2:07:30 |
| end_greetings (recovered talk only) | 2:09:24 | 2:09:40 |
| post_show | 2:09:40 | 2:11:35 |

Songs, pure crowd encore chants and repetitive end-greeting thanks from 2:07:30 onward were not subtitled. The end scan found additional talk at 2:09:24–2:09:39, which is included in the narrow `end_greetings` segment. The opening recording begins with the opening act; a separate traditional kage-ana was not confirmed.

## Subtitles and speakers

- Initial transcription produced 864 Japanese cues. Recovery added 92; after other corrections, 950 cues were sent for speaker hints and translated.
- Speaker tags follow Diarizer's voice hints, with context overrides for continuous turns. Unidentified speakers are tagged Member.
- Final editing re-segmented 36 cues into 30, mainly in Akiyoshi Yuka's graduation speech (2:00:55–2:07:21), using large-v3 word timestamps. No dialogue was removed. The graduation subtitles follow the audio.
- Akiyoshi Yuka announced her graduation at 2:01:02.74. Imamura Maria speaks afterward, from 2:05:43.04.
- **2:02:26.96** 「マーキュリーのスタッフさん方や」 is translated as "To the Mercury staff, and". The official HKT48 website signs its announcements as 株式会社 Mercury and carries the Mercury copyright: https://www.hkt48.jp/news/2026/10/11365
- HKT Loremaster confirmed 1:41:13.56 *Jounetsu Highway* and 2:09:30.66 「ありがとうんしゅうみかん」 → "Thank you!", a pun on satsuma mandarin.

## Timing and gaps

- The subtitles were assembled directly from the translated cues, preserving touching boundaries.
- The thank-you at 1:41:17.29 was extended to 1:41:18.40 to cover the speech. The gate moved early starts at 0:34:43.54 → 0:34:44.82, 1:06:23.90 → 1:06:25.32 and 2:06:00.30 → 2:06:02.68, and moved the thank-you at 0:40:35.55 to 0:40:37.63.
- Twenty-six short cues and four early-start flags were checked against existing evidence; see `doubts.md`. No additional transcription was run during final editing.

Approved gaps:

- **0:00:35.08–0:03:00.12** Opening-act song and transitions; crops contain only a stock hallucination and isolated fragments.
- **0:03:34.34–0:04:22.32** Opening-act song and zenza outro; all large-v3 crops returned next-episode or thank-you-for-watching hallucinations.
- **0:04:43.70–0:12:55.00** Transition to the main show and main-show songs; kage-ana tail crops contain only stock phrases or isolated fragments.
- **0:13:44.98–0:22:20.07** Songs before member introductions; early raw 皆さん was a discarded stretched prefix, confirmed by rescan crops.
- **0:42:40.11–0:47:33.60** Song between member introductions and first unit MC; no raw ASR speech, and u1 crop contains no speech before the following cue.
- **0:47:48.96–0:52:24.38** Song between unit MCs; boundary crop returned only a thank-you.
- **0:52:39.40–1:05:25.50** Songs before mc2; boundary crops returned only stock farewell and thank-you-for-watching phrases.
- **1:11:13.86–1:23:54.42** Songs and mc3 opening; mc3 crops returned only アーメン and 雨, mc2 tail only a thank-you.
- **1:25:40.88–1:32:03.57** Transition and beginning of encore break; isolated に入った理由 fragment has no Silero speech, remaining crops are stock hallucinations.
- **1:32:05.81–1:36:35.62** Encore-break crowd chants; large-v3 crops returned crowd cheers, encore chants and repeated congratulations.
- **1:36:40.04–1:36:50.96** Encore-break crowd GO chants; one unconfirmed せーの disagreed with the other decodes.
- **1:36:54.76–1:41:13.56** Crowd chants and encore song lyrics; tail fragments border existing cues.
- **1:41:18.40–1:41:27.53** Pause after the extended thank-you; only a low-probability repeated thank-you remained.
- **1:48:29.18–1:56:41.30** Song between mc4 and outro; boundary crop returned only a thank-you-for-watching hallucination.
- **1:57:20.19–2:00:22.31** Final song and transition; 1:59:55 crops disagree, VAD found no speech there, and no other speech was recovered.
- **2:00:27.65–2:00:37.93** Applause after the thank-you; one crop returned a repeated thank-you.
- **2:01:38.94–2:01:49.31** Applause during graduation speech; crops returned a repeated thank-you and the onset of the following cue.
- **2:07:21.96–2:09:24.74** Final greeting and repetitive end-greeting thanks; endscan checked this span and saved deviant speech separately.
- **2:09:39.00–2:09:47.57** Transition to post-show; endscan crops found no separate speech.

## Pending before publication

The final speaker remap by Diarizer is still required because timings and Japanese text changed after the initial speaker hints.

## Final speaker check
- Diarizer signed off the v01 remap (665 medium). 1:06:25.32 changed from Member to Nagano Rara on its medium hint (0.616/0.220); she also speaks on the next answer. 2:06:23.25 stays Imamura Maria because it sits inside her continuous speech. No timing or text changed.

## v02 — user chat review (2027-01-01)
- Built from v01 with `subs apply-review` using `review/v02_chat.jsonl` and `review/v02_resolve.json`; original v01 metadata and ASS BOM were preserved on unchanged cues.
- Changed 0:03:19.78 to 「まだまだまりたんもお子ちゃまだね」 / "Mari-tan's still just a little kid, huh." (the user heard "okochaba"; お子ちゃま is the likely word).
- Changed 0:23:34.38 to 「カトレアの花」 / "Cattleya flower." and changed its speaker from Eguchi Kokoha to Tsurukawa Nachi. The user identified Nachi, and the preceding cue asks Nacchi for her pose; Diarizer's weak unsure hint was Eguchi Kokoha (0.39). The members' repeated 「カトレア」 has no existing cue and was not added.
- User-confirmed lines were left unchanged. 0:03:23.40 starts the restarted *Tonari no Banana*. 1:06:25.32 stays "Oh, sorry. I got it wrong.": Nagano Rara retracts her self-critical remarks after the other members tell her to stop.
- Root `original.wav` is absent; segment audio remains. No new audio transcription was needed.
- Pregate and `subs gate v02 --earlystart --promote` passed. Local root ASS promoted to v02. `subs cues-diff`: 2 Japanese text changes, 944 → 944 cues; Diarizer remap_v0x is required with both `versions/v02.ass` and `versions/v02_cues.json`. No hand-offs or git actions performed.
