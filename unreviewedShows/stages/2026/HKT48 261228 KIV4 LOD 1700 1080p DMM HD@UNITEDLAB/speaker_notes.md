# 261228 KIV4 Kokoten — speaker notes v02 (relabel-only remap)

Inputs: `versions/v02.ass` 4fe16b93ac9ffee624cf8950d62fd3dd83194e2994b2bcb0e1f26c85807c4447, `versions/v02_cues.json` 6792086e6e27e342ee22c471741a21e31876556c1b66acc783b58416f7d1a92a (944 cues). Base: signed-off `speaker_hints_v01.tsv` c73734ff…, `possible_overlaps_v01.tsv` efaf6f6d…, `centroids.npz` 12d29491…. Input hashes identical at start and end (`remap_v02_work/hashes_*.json`).

## Method
No cue timing or segment changed, so every voice score, hint and `top_candidate` is carried from v01 unchanged (columns 1–3 and 6–11 byte-identical to v01). Only `current_tag` and `ja_text` were updated from v02.

Note: `versions/v01_cues.json` was re-saved by Subtitleist on 12-29 13:23 after the v01 sign-off (now 3d09995f…), carrying the 1:06:25.32 Member → Nagano Rara tag. The diff below is against the signed-off v01 hints, so that tag shows up here.

## Changes vs signed-off v01
| Cue | Change | Voice hint (carried) |
|---|---|---|
| 0:03:19.78 | JA 「まだまだ、まりたんも一口で美味しい」 → 「まだまだまりたんもお子ちゃまだね」; tag stays Tsurukawa Nachi | unsure; top Tsurukawa Nachi 0.518 / 0.241, runner-up Yamakawa Maria (below the 0.60 guest cutoff; top candidate agrees with the tag) |
| 0:23:34.38 | JA 「ハトレア」 → 「カトレアの花」; tag Eguchi Kokoha → Tsurukawa Nachi (user heard Nachi) | unsure; top Eguchi Kokoha 0.390 / 0.199, runner-up Yasui Hina |
| 1:06:25.32 | tag Member → Nagano Rara (made 12-29 after sign-off) | medium Nagano Rara 0.616 / 0.220 (now agrees) |

### Diagnostic for 0:23:34.38 (intro, 1.78 s)
Re-embedded from the raw `segments/intro/original.wav` and scored against all 18 show centroids, guests included. It reproduces the v01 score exactly (Eguchi Kokoha 0.390). Top six: Eguchi Kokoha 0.390, Yasui Hina 0.190, Imamura Maria 0.188, Eura Yuka 0.182, Izawa Miyu 0.165, Tsurukawa Nachi 0.153. The voice model does not support Nachi on this cue. It is short, and Nachi's centroid comes from the zenza only, so it is weak evidence either way. The cue stays unsure, and the user's ear and context decide.

## Result
944 cues: 665 medium (all 665 agree with v02 tags), 279 unsure, 0 high.

## Overlaps
All 25 flags kept. The only change is at 1:06:25.32, where `main_speaker` goes from Member to Nagano Rara (it follows the tag). That flag is still weak after the v01 retime. Neither text-changed cue is flagged.

Nothing was checked by ear by Diarizer. No bank changes, no commits.
