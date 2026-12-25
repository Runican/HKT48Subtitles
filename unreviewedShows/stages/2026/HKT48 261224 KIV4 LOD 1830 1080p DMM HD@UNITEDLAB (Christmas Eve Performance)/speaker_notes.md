# Speaker notes — 261224 KIV4 Kokoten Christmas Eve (unreviewed)

Matched to `HKT48 261224 KIV4 LOD 1830 1080p DMM HD@UNITEDLAB (Christmas Eve Performance).ass` (v01, sha256 6482d44b…).
Hints and overlap flags were computed on `v01_pre_diar_cues.json` and remapped by cue start
time. v01 has exactly the same timings as pre-diar: 0 start changes, 0 end changes, 0 JA
changes (1,110 cues, 0 overlaps). `current_tag` and `main_speaker` are v01's speaker on
every row. Eligible unsure cues were re-embedded at their v01 bounds from raw
`original.wav` (WeSpeaker ResNet293-LM); none was promoted.

## Cast and references

- Main cast (16): Akiyoshi Yuka, Izawa Miyu, Ishii Ayane, Ijima Riria, Imamura Maria, Eura Yuka, Eguchi Kokoha, Oba Risaki, Kuriyama Rina, Takemoto Kurumi, Tachibana Kokoro, Tanaka Iori, Nagano Rara, Fukui Karen, Morisaki Saaya, Yasui Hina.
- Opening-act guests (2): Yamakawa Maria, Tsurukawa Nachi.
- Same-show seeds: 284 intro self-intro cues, all 16 main cast seeded (10–34 seeds each). All seeds are from the intro only, so high is capped at medium.
- Bank check: every main-cast seed centroid matches its own committed-bank voice best (cos 0.846–0.952). Leave-one-out on seed cues: 98.1% agreement on medium (264/269).
- `opening_act` is scored only against the 2 guests, using committed-bank prototypes (Yamakawa Maria 54 bank lines, Tsurukawa Nachi 44), with the bank cutoff cos ≥ 0.60. The 16 main cast are never candidates there, and the guests are never candidates outside `opening_act`.

## v01 hint counts

- `speaker_hints.tsv`: 1,110 lines. 720 medium, 390 unsure, 0 high.
- Against the v01 speaker: agrees 715, unsure 390, medium disagreements 5 (4 named lines, 1 `Member` line). All 715 agreements are on named lines.
- By segment (medium/unsure): opening_act 7/15, intro 321/118, u1_mc 4/2, u2_sketch 3/0, mc2 92/66, mc3 29/6, mc4 97/38, mc5 140/120, mc6 6/2, close 8/5, end_greetings 0/4, outro 13/14.
- `possible_overlaps.tsv`: 25 flags, 18-column layout, `second_voice` is `?` on every row.

## Changes from the remap

Five lines that v01 tags Crowd carried a medium name hint from before translation.
Crowd is never overridden, so the hint is now unsure (scores kept for reference):
- 0:30:26.78 intro Crowd 「ここっぺ!」, was hint Izawa Miyu
- 0:31:18.65 intro Crowd 「ひなたん」, was hint Izawa Miyu
- 0:34:53.66 intro Crowd 「ララパーセント」, was hint Nagano Rara
- 0:39:06.68 intro Crowd 「美優ちゃーん」, was hint Fukui Karen
- 1:57:47.25 mc5 Crowd 「クリスマス?」, was hint Takemoto Kurumi

No other hint, confidence, or score changed from the pre-diar hints.

## Raw-WAV re-embedding of unsure cues

390 unsure rows: 124 skipped (60 pure JA cheers/acknowledgements, 42 Crowd, 22 All) and
266 re-embedded (40 intro, 13 opening_act, 61 mc2, 36 mc4, 97 mc5, rest elsewhere).
**Promoted to medium: 0**, including 0 in the intro. Nothing needs folding into `v01.ass`.

Five `opening_act` unsure lines meet cos ≥ 0.50, margin ≥ 0.10 and duration ≥ 0.7 s, but
their top guest score is below the 0.60 bank cutoff, so they stay unsure. In each case the
top guest is the speaker v01 already assigned from content:
- 0:00:21.27 Tsurukawa Nachi, top Tsurukawa Nachi (0.514 / 0.232)
- 0:00:24.64 Yamakawa Maria, top Yamakawa Maria (0.580 / 0.292)
- 0:03:00.28 Yamakawa Maria, top Yamakawa Maria (0.557 / 0.264)
- 0:03:08.86 Tsurukawa Nachi, top Tsurukawa Nachi (0.535 / 0.194)
- 0:03:18.50 Yamakawa Maria, top Yamakawa Maria (0.501 / 0.218)

## Medium hints that disagree with v01

Named lines:
- 1:06:35.20 mc2 Yasui Hina, hint Fukui Karen (0.511 / 0.083), runner-up Yasui Hina
- 2:01:40.54 mc5 Imamura Maria, hint Takemoto Kurumi (0.673 / 0.259)
- 2:04:49.07 mc5 Kuriyama Rina, hint Tanaka Iori (0.500 / 0.085)
- 2:07:38.87 mc5 Izawa Miyu, hint Eguchi Kokoha (0.451 / 0.084)

`Member` lines with a medium hint:
- 0:53:06.32 u2_sketch Member, hint Eura Yuka (0.584 / 0.140)

The four named disagreements are lines where v01 set the speaker by content override, so
the v01 speaker is the one to trust unless a review says otherwise.

## Overlaps

25 flags matched to v01 cues by start (intro 8, mc2 9, mc4 2, mc5 3, outro 3). `text` is
now the v01 English ASS text on all 25 rows; `cue_start`/`cue_end`/`ja_text` are unchanged.
`main_speaker` changed on 7 rows to the v01 speaker: 0:24:15.24, 1:06:16.24, 2:01:28.68,
2:04:59.13 (unsure → Member), 0:35:55.59 (unsure → Imamura Maria), 2:21:16.28 (unsure → All),
2:01:40.54 (Takemoto Kurumi → Imamura Maria). `main_confidence` is unchanged on every row
(19 medium, 6 unsure). `change_time` is filled and inside the cue on every row.

## For a later review (Pass E/H)

- Intro group photo 0:22:57–0:24:18, where the two opening-act guests return on stage: hints there are scored against the 16 main cast only, so a guest line could be pulled toward a main-cast voice. v01 found no line clearly spoken by Yamakawa Maria or Tsurukawa Nachi in this stretch; most short lines there are unsure with tiny margins. Worth an ear check.
- `opening_act`: the 5 near-miss guest lines above agree with v01's content-based speaker but stay unsure because of the 0.60 bank cutoff.
- The unsure lines (390) and the 25 overlap flags are the quickest places to check speakers.
- This show is not in the voice bank, because it has not been reviewed.
