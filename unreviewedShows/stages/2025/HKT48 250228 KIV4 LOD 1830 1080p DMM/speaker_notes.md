# Speaker notes — 250228 KIV4 Kokoten, remap onto v01

HKT48 250228 KIV4 LOD 1830 1080p DMM — *Koko ni Datte Tenshi wa Iru* (unreviewed show; nothing added to the voice bank).
Remap of the pre-diar Pass D hints (`speaker_hints_review_fullname.tsv`) and E17 flags (`possible_overlaps.tsv`) onto `versions/v01.ass` / `versions/v01_cues.json` (929 cues).
Written only in this `diarization/` folder; nothing staged or committed in HKT48Subtitles.
`speaker_hints_v01.tsv` is a byte-identical copy of `speaker_hints_review_fullname_v01.tsv`.

Script: `diarization/remap_v01.py` (adapted from the 261226 KIV4 Kokoten `remap_v01.py`). Work files: `diarization/remap_v01_work/`.

## pre-diar → v01 diff

Both files have 929 cues, aligned 1:1 by index and src_idx. `v01.ass` matches `v01_cues.json` on start, end, speaker and EN text for all 929 cues.

| Change | Count | Cues |
|---|---:|---|
| Unchanged bounds | 927 | hints and scores carried |
| End-extended / end-shortened | 0 | — |
| Start shifted (end unchanged) | 2 | onset-LEAD fixes: 0:37:41.62 → 0:37:44.09 (intro, v01 Tanaka Iori); 1:39:46.28 → 1:39:49.57 (mc4, v01 Eguchi Kokoha) |
| Split / added / deleted | 0 | — |
| JA text changes | 0 | — |
| Segment changes | 0 | — |
| Speaker tag changes | 741 | v01 speaker tags applied by Subtitleist (pre-diar tags were all `Member`); 188 cues stay `Member` |
| EN text | all | pre-diar EN was empty; v01 is translated |

## Method

- Raw `original.wav` (never denoised), WeSpeaker ResNet293-LM ONNX.
- Centroids rebuilt exactly as in pre-diar: 16 main-cast centroids = normalized mean of the 322 same-show intro seeds in `seed_cues.tsv` (10–39 per member, after the 3 LOO drops). No guests; every segment is scored against the 16 main cast. Rebuilt centroids reproduce all 928 scored pre-diar rows (top-1, cos, margin, runner-up); 0 mismatches.
- Unchanged-bound cues: pre-diar hint and scores carried; `current_tag` = v01 ASS speaker, `ja_text` = v01 JA.
- The 2 start-shifted cues were re-embedded at their v01 bounds.
- 162 eligible unchanged-bound `unsure` cues were re-embedded at v01 bounds under the promotion gate (cos ≥ 0.50, margin ≥ 0.10, dur ≥ 0.7 s, no Crowd/Fan/All/Multiple, no pure JA cheer). 104 unsure cues were skipped: 60 pure cheers, 43 Crowd, 1 All. **0 promotions.** Re-embedded scores equal the pre-diar scores on all 162.
- Non-person cleanup: 4 carried medium rows that v01 tags `All`/`Crowd` were reset to `unsure` (scores kept). All 43 v01 `Crowd` cues and the 1 `All` cue are `unsure`. Pure-cheer cleanup: no pure-cheer row carried a medium hint (the 6 pre-diar cheer resets were already `unsure`). No Fan/Multiple tags.

## Re-embedded start-shifted cues (raw WAV, v01 bounds)

| v01 cue | Segment | v01 speaker | JA | Top-1 | Top-2 | Cos | Margin | Dur | Gate | Result | Pre-diar |
|---|---|---|---|---|---|---:|---:|---:|---|---|---|
| 0:37:44.09–0:37:46.89 | intro | Tanaka Iori | はい誕生日は8月31日野菜の日 | Tanaka Iori | Morisaki Saaya | 0.798 | 0.206 | 2.80 s | pass | medium Tanaka Iori | medium Tanaka Iori 0.822 / 0.183 |
| 1:39:49.57–1:39:52.63 | mc4 | Eguchi Kokoha | 後半組はこのメンバーでお話ししていきたいと思います | Eguchi Kokoha | Izawa Miyu | 0.791 | 0.287 | 3.06 s | pass | medium Eguchi Kokoha | medium Eguchi Kokoha 0.793 / 0.296 |

Both stay medium and agree with the v01 speaker tag. No hint tier or name changed.

## Hint counts (v01)

**929 cues: 663 medium, 266 unsure, 0 high** (pre-diar: 667 medium, 262 unsure).

Against the v01 speaker tags: 663 medium agree, **0 medium disagree**, 266 unsure.

The 4 pre-diar medium hints that disagreed with the v01 tag were all on cues v01 tags `All`/`Crowd`, and were cleaned to `unsure`:

| Start | Segment | v01 speaker | JA | Was hint | Cos | Margin | Runner-up |
|---|---|---|---|---|---:|---:|---|
| 0:17:54.25 | intro | All | チームKIVです | Fukui Karen | 0.426 | 0.100 | Morisaki Saaya |
| 0:27:13.32 | intro | Crowd | ひなたーん | Izawa Miyu | 0.461 | 0.066 | Morisaki Saaya |
| 0:30:46.54 | intro | Crowd | 美優ちゃんだ | Fukui Karen | 0.486 | 0.084 | Tanaka Iori |
| 0:32:22.58 | intro | Crowd | りんかー | Izawa Miyu | 0.470 | 0.100 | Fukui Karen |

Per segment (medium / unsure): radio_name 2/4, intro 365/114 (pre-diar 369/110), u1_mc 1/2, u2_mc 3/0, mc2 102/52, mc3 29/11, encore_call 1/2, mc4 118/52, outro 13/8, sendoff 4/1, post_show 25/20.

## Flags for review

- **New medium hints:** none.
- **New unsure with margin ≥ 0.10:** only the two cleaned non-person rows 0:17:54.25 (`All`, margin 0.100) and 0:32:22.58 (`Crowd`, margin 0.100). No new unsure on a `Member` cue and no disagreeing medium cue. v01 has 36 unsure rows with margin ≥ 0.10 (pre-diar 34); the other 34 are unchanged from pre-diar.
- Five short unsure cues meet the cos/margin gates but are under 0.7 s, so they stay unsure: 0:21:38.69 (0.64 s), 0:24:42.83 (0.68 s), 0:28:34.87 (0.64 s), 0:28:35.51 (0.60 s), 1:19:58.77 (0.56 s). Their top candidate matches the v01 tag in each case.
- Pre-diar watchouts still apply: Radio Name 0:08:43.48 (medium Sakamoto Erena, margin 0.065, third-person wording); post-show boundary 1:59:55.98 / 2:00:00.02 split mid-word; intro interjections listed in `speaker_notes.md`. The intro greeting/nickname watchouts (0:17:54.25, 0:27:13.32, 0:30:46.54, 0:32:22.58) are resolved in v01 as `All`/`Crowd` and are now `unsure`.

## Overlaps

`possible_overlaps_v01.tsv`: 25 rows, 18 columns, all 25 flags mapped to the same cue (none of the flagged cues changed timing). 23 medium, 2 unsure main hints; by segment mc2 12, mc4 6, post_show 4, intro 2, mc3 1.
`second_voice` = `?` and `change_time` non-blank and inside the cue bounds on every row. `text` = v01 EN on all 25 rows (was JA in pre-diar). `main_speaker` changed on 2 rows where the pre-diar value was the literal `unsure` and v01 tags the cue `Member` (1:02:32.16, 1:41:22.11); `main_speaker` now equals the v01 ASS speaker and `main_confidence` equals the v01 hint confidence on all 25 rows. `cue_start`, `cue_end`, `ja_text`, `change_time` and the score columns are unchanged. No flags dropped.

## Input integrity

Start and end SHA-256 values match (see `remap_v01_work/input_sha256_start.txt` and `input_sha256_end.txt`):

```
261837a2957fb5e6341ff92c9c1fb84c38fc9e953d91daffd516386307a35f39  original.wav
9f4e4f0f05ae829d26dcf849416a65f2d3dd931490958217fb7d01a87fac615f  versions/v01.ass
534f098c133848de430669d83b00515ba9d60268e21f4cd0152f71334451c998  versions/v01_cues.json
bcb6d90586a65aff5313dc017c290fdc3542da4c5386743d89982aa5d356ee8a  versions/v01_pre_diar_cues.json
184930e9e1e1c110509c3338710f1d24e048e705e336e261043ef91404695a55  diarization/speaker_hints_review_fullname.tsv
2256052cf3cc41adc40e7e6704c02692fcba37d5e1a3e95951bfaf8cec349b03  diarization/possible_overlaps.tsv
4f5932541011fe32d0e4c64fb310725bd392170d28e0314216d267f8b814fc46  assets/diarization/bank/index.json
dbb1ccc7754caff552ebc46347a51aaee2669bb24efc740e665d1a1133d20e98  voxceleb_resnet293_LM.onnx
```

HKT48Subtitles `git status` and all `assets/diarization/` file hashes are identical at start and end (`remap_v01_work/repo_status_start.txt`, `repo_status_end.txt`, `repo_diar_sha_start.txt`, `repo_diar_sha_end.txt`).
