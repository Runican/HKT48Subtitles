# Speaker notes — 250301 RESET Revival 12:30 (unreviewed)

Matched to `HKT48 250301 RESET Revival LOD 1230 1080p DMM.ass` (v01, sha256 97a83465…).
Hints and overlap flags were computed on `v01_pre_diar_cues.json` and remapped by cue start
time (all 944 starts unchanged; 7 cue ends trimmed by 0.12–0.71 s). `current_tag` and
`main_speaker` are v01's speaker on every row. Eligible unsure cues were re-embedded at
their v01 bounds from raw `original.wav`; none was promoted.

- `speaker_hints.tsv`: 944 lines. 658 medium, 286 unsure, 0 high.
- Against the v01 speaker: agrees 647, unsure 286, medium disagreements 11 (9 named lines, 2 `Member` lines).
- `possible_overlaps.tsv`: 25 flags, 18-column layout, `second_voice` is `?` on every row.

## Changes from the remap

Three intro lines that v01 tags Crowd carried a medium name hint from before translation.
Crowd is never overridden, so the hint is now unsure (scores kept for reference):
- 0:26:02.77 Crowd, was hint Izawa Miyu
- 0:28:01.38 Crowd, was hint Kitagawa Hiiro
- 0:29:49.86 Crowd, was hint Ishibashi Ibuki

Re-embedding the 199 eligible unsure cues promoted none to medium. Four cues met the
cos ≥ 0.50 and margin ≥ 0.10 thresholds but are shorter than 0.7 s, so they stay unsure:
0:17:47.32, 1:25:44.85, 1:47:12.72, 1:49:25.03.

Of the 7 trimmed cues, none changed hint or confidence. Two were unsure and were
re-embedded at the shorter v01 bounds, and both stay unsure:
- 1:15:22.32 (Member) top Ishibashi Ibuki, cos 0.327 → 0.257
- 1:23:09.61 (Toyonaga Aki) top Toyonaga Aki → Kitagawa Hiiro, cos 0.411 → 0.163; only 0.31 s long
The other five were medium and keep their pre-diar hints and scores.

## Medium hints that disagree with v01

Named lines:
- 0:33:59.78 Akiyoshi Yuka, hint Toyonaga Aki (0.657 / 0.202)
- 0:34:13.76 Akiyoshi Yuka, hint Toyonaga Aki (0.473 / 0.137)
- 1:18:56.88 Sakamoto Rino, hint Ichimura Airi (0.442 / 0.193)
- 1:24:06.41 Akiyoshi Yuka, hint Kitagawa Hiiro (0.606 / 0.071)
- 1:24:11.67 Akiyoshi Yuka, hint Kitagawa Hiiro (0.575 / 0.177)
- 1:24:24.22 Kitagawa Hiiro, hint Toyonaga Aki (0.719 / 0.349)
- 1:24:26.00 Kitagawa Hiiro, hint Toyonaga Aki (0.601 / 0.200)
- 1:24:34.38 Akiyoshi Yuka, hint Ishibashi Ibuki (0.649 / 0.163)
- 1:25:54.19 Akiyoshi Yuka, hint Takemoto Kurumi (0.547 / 0.128)

`Member` lines with a medium hint:
- 1:15:31.12 Member, hint Kuriyama Rina (0.640 / 0.184)
- 1:18:50.68 Member, hint Sakamoto Rino (0.458 / 0.064)

## For a later review

The unsure lines (286) and the 25 overlap flags are the quickest places to check speakers.
This show is not in the voice bank, because it has not been reviewed.
