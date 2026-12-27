# Speaker notes — 261226 KIV4 Kokoten, remap onto v01

HKT48 261226 KIV4 LOD 1700 1080p DMM HD@UNITEDLAB — *Koko ni Datte Tenshi wa Iru* (unreviewed show; nothing added to the voice bank).
Remap of the pre-diar Pass D hints (`speaker_hints_review_fullname.tsv`) and E17 flags (`possible_overlaps.tsv`) onto `versions/v01.ass` / `versions/v01_cues.json` (903 cues).
Written only in this `diarization/` folder; nothing staged or committed in HKT48Subtitles.
`speaker_hints_v01.tsv` is a byte-identical copy of `speaker_hints_review_fullname_v01.tsv`.

Script: `diarization/remap_v01.py` (adapted from the 261225 H6 Mokugekisha `remap_v01.py`). Work files: `diarization/remap_v01_work/`.

## pre-diar → v01 diff

Both files have 903 cues, aligned 1:1 by index and cue_id. `v01.ass` matches `v01_cues.json` on start, end, speaker and EN text for all 903 cues.

| Change | Count | Cues |
|---|---:|---|
| Unchanged bounds | 899 | hints and scores carried |
| End-extended only | 0 | — |
| Start shifted (end unchanged) | 3 | 0:01:25.53 → 0:01:28.25; 0:02:33.31 → 0:02:34.84; 0:31:02.96 → 0:31:04.46 |
| Start and end both moved | 1 | 1:10:06.38–1:10:06.74 → 1:10:06.89–1:10:08.07 (new window does not overlap the old one, so the matcher lists it as 1 deleted + 1 added; it is the same cue, same JA) |
| Split / truly added / deleted | 0 | — |
| JA text changes | 0 | — |
| Segment changes | 0 | — |
| Speaker tag changes | 666 | v01 speaker tags applied by Subtitleist (pre-diar tags were mostly `Member`) |
| EN text | all | pre-diar EN was empty; v01 is translated |

## Method

- Raw `original.wav` (never denoised), WeSpeaker ResNet293-LM ONNX.
- Centroids rebuilt exactly as in pre-diar: 16 main-cast centroids = normalized mean of same-show intro seeds (279 seeds, 10–30 per member); `zenza_intro`/`zenza_song_talk`/`zenza_outro` scored only against the 2 guest bank prototypes (Yamakawa Maria 54 lines, Tsurukawa Nachi 44) with the 0.60 bank cutoff. Rebuilt centroids reproduce all 902 scored pre-diar rows (top-1, cos, margin, runner-up); 0 mismatches.
- Unchanged-bound cues: pre-diar hint and scores carried; `current_tag` = v01 ASS speaker, `ja_text` = v01 JA.
- The 4 timing-changed cues were re-embedded at their v01 bounds.
- All 188 eligible unchanged-bound `unsure` cues were re-embedded at v01 bounds under the promotion gate (cos ≥ 0.50, margin ≥ 0.10, dur ≥ 0.7 s, guest cutoff 0.60 in zenza, no Crowd/Fan/All/Multiple, no pure JA cheer). 74 unsure cues were skipped: 61 pure cheers, 12 Crowd, 1 too short (0:42:04.84, 0.08 s). **0 promotions.** Re-embedded scores equal the pre-diar scores.
- Non-person cleanup: all 12 v01 `Crowd` cues are `unsure`. Pure-cheer cleanup: no pure-cheer row carried a medium hint. No Fan/All/Multiple tags.

## Re-embedded timing-changed cues (raw WAV, v01 bounds)

| v01 cue | Segment | v01 speaker | JA | Scored against | Top-1 | Top-2 | Cos | Margin | Dur | Gate | Result | Pre-diar |
|---|---|---|---|---|---|---|---:|---:|---:|---|---|---|
| 0:01:28.25–0:01:31.33 | kage_ana | Eguchi Kokoha | いっぱい声出してたくさん楽しみましょう | 16 main cast | Eguchi Kokoha | Imamura Maria | 0.528 | 0.117 | 3.08 s | pass | medium Eguchi Kokoha | medium Eguchi Kokoha 0.558 / 0.117 |
| 0:02:34.84–0:02:37.08 | zenza_intro | Yamakawa Maria | 山川万里愛です。 | 2 zenza guests | Yamakawa Maria | Tsurukawa Nachi | 0.508 | 0.279 | 2.24 s | blocked: guest bank cutoff (0.508 < 0.60) | unsure | unsure, Yamakawa Maria 0.473 / 0.306 |
| 0:31:04.46–0:31:06.52 | intro | Nagano Rara | ララのダンスは100パーセント | 16 main cast | Nagano Rara | Eura Yuka | 0.694 | 0.127 | 2.06 s | pass | medium Nagano Rara | medium Nagano Rara 0.690 / 0.173 |
| 1:10:06.89–1:10:08.07 | mc2 | Member | ありがとうございます | 16 main cast | Yasui Hina | Takemoto Kurumi | 0.226 | 0.018 | 1.18 s | blocked: cos < 0.50, margin < 0.10, pure cheer | unsure | unsure 0.020 / 0.013 |

No hint tier or name changed on any of the 4 cues. 0:02:34.84 stays unsure only because of the 0.60 guest cutoff; its JA text is Yamakawa Maria's self-introduction, and v01 already tags it Yamakawa Maria.

## Hint counts (v01)

**903 cues: 639 medium, 264 unsure, 0 high** — identical to pre-diar.

Against the v01 speaker tags: 637 medium agree, 2 medium disagree, 264 unsure.

Medium disagreements (both unchanged-bound, carried from pre-diar):

| Start | Segment | v01 speaker | JA | Hint | Cos | Margin | Runner-up |
|---|---|---|---|---|---:|---:|---|
| 0:15:35.62 | radio_name | Tanaka Iori | 選手のパフォーマンス楽しみにしているね | Takemoto Kurumi | 0.496 | 0.067 | Tanaka Iori |
| 1:12:12.16 | mc2 | Yasui Hina | そっからひなも親友のこと信じられなくて | Ihara Hanna | 0.551 | 0.050 | Yasui Hina |

Per segment (medium / unsure), same as pre-diar: kage_ana 21/2, zenza_intro 2/5, zenza_song_talk 2/4, zenza_outro 0/3, radio_name 1/6, intro 319/112, u1_mc 4/2, u2_mc 2/0, mc2 90/28, mc3 44/18, encore_announcement_start 0/5, encore_announcement 0/4, encore_call 1/4, mc4 124/45, outro 7/3, sendoff 5/9, post_sendoff 0/1, post_show 17/13.

## Flags for review

- **New medium hints:** none.
- **New unsure with margin ≥ 0.10:** only 0:02:34.84 (zenza_intro, v01 Yamakawa Maria, top Yamakawa Maria 0.508, margin 0.279, blocked by guest cutoff). The other 27 unsure rows with margin ≥ 0.10 are unchanged from pre-diar (zenza cues below the guest cutoff, pure cheers, short cues, low-cos cues).
- The pre-diar watchouts still apply: intro photo return of the two guests around 0:25:20 (0:25:22.60 / 0:25:23.60 unsure), Radio Name 0:15:35.62, all 9 encore-announcement cues unsure.

## Overlaps

`possible_overlaps_v01.tsv`: 25 rows, 18 columns, all 25 flags mapped to the same cue (none of the flagged cues changed timing). `second_voice` = `?` and `change_time` non-blank and inside the cue bounds on every row. `text` = v01 EN on all 25 rows (was JA in pre-diar). `main_speaker` changed on 4 rows where the pre-diar value was the literal `unsure` and v01 tags the cue `Member` (0:41:33.86, 1:14:56.59, 1:54:09.30, 1:54:31.83); `main_speaker` now equals the v01 ASS speaker and `main_confidence` equals the v01 hint confidence on all 25 rows. No other field changed.

## Input integrity

Start and end SHA-256 values match (see `remap_v01_work/input_sha256_start.txt` and `input_sha256_end.txt`):

```
86c2779dd042d5492be8d9d9ab738e2f7abd5496572a723be2f32feae45c3bcd  original.wav
40601a3282e717f0230ad6fc0f6631a7d2f68f1a45d0abac924efe7c8411b0e3  versions/v01.ass
37311d7a9b6ce26ba8bdaf8ac82d9e8aee96ea566fde1ffbe9392dde76a20aa5  versions/v01_cues.json
da1497d68a287903c5d1b88a9bf7b5385decedc9f410bb27c02c19057d524209  versions/v01_pre_diar_cues.json
c84ec4d920ab20c59126462a8e278836129e66df51969863f353839ae707ce9f  diarization/speaker_hints_review_fullname.tsv
fa9c445fcd7f2b219db876c62596c8a93b4f4aa15a501c27de3d37ddd3dcfd92  diarization/possible_overlaps.tsv
d7e17fb80d04ed58ccbf87c4547609fd989beb39bdaade9e8f85e32d922357b5  assets/diarization/bank/index.json
dbb1ccc7754caff552ebc46347a51aaee2669bb24efc740e665d1a1133d20e98  voxceleb_resnet293_LM.onnx
```

HKT48Subtitles `git status` and all `assets/diarization/` file hashes are identical at start and end (`remap_v01_work/repo_state_start.txt`, `repo_state_end.txt`).
