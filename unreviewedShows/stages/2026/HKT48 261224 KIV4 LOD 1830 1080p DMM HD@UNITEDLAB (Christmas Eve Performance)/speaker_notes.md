# Speaker notes — 261224 KIV4 Kokoten Christmas Eve, v03 remap (unreviewed)

Matched to `versions/v03.ass` (sha256 1d01d023…) and `versions/v03_cues.json` (sha256 ec14e13a…), 1,119 cues. Only change from v02: cue 88 (Akiyoshi's thank-you after "Wonderful!") restored from `0:25:19.51–0:25:19.95` to `0:25:20.79–0:25:21.75` (0.96 s, `Member`), re-embedded from raw `original.wav` (top-1 Akiyoshi Yuka, top-2 Ishii Ayane, cos 0.420, margin 0.052, stays `unsure` — pure cheer).
Hints were carried from `speaker_hints_review_fullname_v01.tsv` (v01, 1,110 cues) and the new or
re-timed cues were re-embedded from raw `original.wav` (never dns64) with WeSpeaker ResNet293-LM.
Centroids are the same as in the v01 remap: 16 main-cast same-show intro seeds, reproduced exactly
(1,110/1,110 pre-diar scores). `opening_act` is still scored only against the 2 guests
(Yamakawa Maria, Tsurukawa Nachi) with the 0.60 bank cutoff. Nothing in `v02.ass` was changed.

## v01 → v02 diff

- Added (10): 6 *Radio Name* lines 0:13:13.44–0:13:32.52 (Takemoto Kurumi, segment `radio_name`);
  2 *Jounetsu Highway* lines 1:37:54.66–1:37:59.82 (1:37:54.66 folded to Takemoto Kurumi, 1:37:59.14 Member, segment `jounetsu_highway`);
  2 outro echoes 2:22:20.50–2:22:21.12 (「H?」, 「Hが」, Member).
- Deleted (1): 2:17:36.32–2:17:37.46 close, All, 「ありがとうございました」 (was unsure).
- Timing-shifted (9):
  - 6 intro thank-you cues (「ありがとうございます」, Member), across the 4 spots Subtitleist named:
    Akiyoshi 0:25:07.22 → 0:25:11.15 and 0:25:20.79 → 0:25:19.51; Kuriyama 0:26:04.84 → 0:26:08.35;
    Eguchi 0:32:17.98 → 0:32:21.00; Nagano 0:34:54.74 → 0:34:55.55 and 0:35:02.42 → 0:35:01.55.
  - 1:42:38.98 → 1:42:37.80 mc4 Yasui Hina, JA 「聞いていただきました。」 → 「情熱ハイウェイを聞いていただきました。」
  - 2:22:19.79 Member 「1月」 → 2:22:19.95 Izawa Miyu 「ない、Hが」 (re-timed and re-texted).
  - 2:22:20.75 → 2:22:21.12 outro Eguchi Kokoha 「目撃者公演もぜひ見てください」 (start moved later).
- Text/speaker changed, same bounds (3): 0:28:46.52 Member 「ありがとうございます」 → Crowd 「りさき!」;
  0:32:15.00 Eguchi Kokoha JA 29歳 → 19歳; 2:05:32.80 Member 「昨日のパトゥー」 → Akiyoshi Yuka 「キラーパス」.
- 1,100 cues unchanged in bounds and carried over as-is.

## Raw-WAV re-embedding (19 cues: 10 added + 9 shifted)

Rule: medium iff cos ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s, and not Crowd/Fan/All/Multiple and not a
pure JA cheer/acknowledgement; otherwise unsure. `radio_name` falls inside the opening_act time window
but is Takemoto Kurumi (main cast), and `jounetsu_highway` falls between mc3 and mc4, so both were
scored against the 16 main cast, not the guests.

| start | end | dur | kind | v02 speaker | JA | top-1 | top-2 | cos | margin | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 0:13:13.44 | 0:13:16.80 | 3.36 | added | Takemoto Kurumi | はーい、今日の担当は竹本くるみでーす | Takemoto Kurumi | Yasui Hina | 0.625 | 0.241 | medium Takemoto Kurumi |
| 0:13:17.64 | 0:13:19.34 | 1.70 | added | Takemoto Kurumi | ラジオネーム、マシャさん | Takemoto Kurumi | Yasui Hina | 0.405 | 0.086 | unsure |
| 0:13:19.34 | 0:13:23.88 | 4.54 | added | Takemoto Kurumi | 久しぶりのココテン、楽しいココテン公演が最高のプレゼントです | Takemoto Kurumi | Imamura Maria | 0.733 | 0.289 | medium Takemoto Kurumi |
| 0:13:24.28 | 0:13:26.36 | 2.08 | added | Takemoto Kurumi | 今日も最高に盛り上がっていきましょう | Takemoto Kurumi | Imamura Maria | 0.513 | 0.156 | medium Takemoto Kurumi |
| 0:13:26.68 | 0:13:30.72 | 4.04 | added | Takemoto Kurumi | 私たちが最高のプレゼントになれるように一生懸命頑張ります | Takemoto Kurumi | Imamura Maria | 0.607 | 0.239 | medium Takemoto Kurumi |
| 0:13:30.72 | 0:13:32.52 | 1.80 | added | Takemoto Kurumi | メリークリスマス | Ishii Ayane | Takemoto Kurumi | 0.277 | 0.009 | unsure |
| 0:25:11.15 | 0:25:12.15 | 1.00 | shifted | Member | ありがとうございます | Ishii Ayane | Imamura Maria | 0.355 | 0.014 | unsure (cheer) |
| 0:25:20.79 | 0:25:21.75 | 0.96 | shifted (v03) | Member | ありがとうございます | Akiyoshi Yuka | Ishii Ayane | 0.420 | 0.052 | unsure (cheer) |
| 0:26:08.35 | 0:26:08.90 | 0.55 | shifted | Member | ありがとうございます | Kuriyama Rina | Yasui Hina | 0.512 | 0.138 | unsure (cheer, short) |
| 0:32:21.00 | 0:32:21.90 | 0.90 | shifted | Member | ありがとうございます | Eguchi Kokoha | Izawa Miyu | 0.539 | 0.084 | unsure (cheer) |
| 0:34:55.55 | 0:34:56.60 | 1.05 | shifted | Member | ありがとうございます | Nagano Rara | Eura Yuka | 0.217 | 0.016 | unsure (cheer) |
| 0:35:01.55 | 0:35:01.92 | 0.37 | shifted | Member | ありがとうございます | Nagano Rara | Takemoto Kurumi | 0.099 | 0.008 | unsure (cheer, short) |
| 1:37:54.66 | 1:37:58.64 | 3.98 | added | Takemoto Kurumi | プレゼントが欲しい人はメリクリとコールしてください | Takemoto Kurumi | Yasui Hina | 0.610 | 0.253 | medium Takemoto Kurumi |
| 1:37:59.14 | 1:37:59.82 | 0.68 | added | Member | いきますよ | Ijima Riria | Takemoto Kurumi | 0.234 | 0.009 | unsure (short) |
| 1:42:37.80 | 1:42:39.96 | 2.16 | shifted | Yasui Hina | 情熱ハイウェイを聞いていただきました。 | Yasui Hina | Eura Yuka | 0.809 | 0.141 | medium Yasui Hina |
| 2:22:19.95 | 2:22:20.42 | 0.47 | shifted/retexted | Izawa Miyu | ない、Hが | Ishii Ayane | Ijima Riria | 0.149 | 0.011 | unsure (short) |
| 2:22:20.50 | 2:22:20.70 | 0.20 | added | Member | H? | Nagano Rara | Takemoto Kurumi | 0.099 | 0.006 | unsure (short) |
| 2:22:20.75 | 2:22:21.12 | 0.37 | added | Member | Hが | Imamura Maria | Fukui Karen | 0.098 | 0.016 | unsure (short) |
| 2:22:21.12 | 2:22:23.33 | 2.21 | shifted | Eguchi Kokoha | 目撃者公演もぜひ見てください | Eguchi Kokoha | Izawa Miyu | 0.728 | 0.160 | medium Eguchi Kokoha |

Lines Subtitleist asked about:
- *Jounetsu Highway* 1:37:54.66: **medium Takemoto Kurumi** (0.610 / 0.253), folded into `v02.ass`.
- *Jounetsu Highway* 1:37:59.14 (Member): unsure, margin 0.009, and 0.68 s (under 0.7 s).
- Outro echoes 2:22:20.50 「H?」 and 2:22:20.75 「Hが」: both unsure, margins 0.006 and 0.016, both under 0.7 s.
  Neither is medium and neither has margin ≥ 0.10.

## v02 hint counts

- `speaker_hints_review_fullname_v03.tsv`: 1,119 rows, 10 columns. 725 medium, 394 unsure, 0 high.
- Against the v02 speaker: agrees 720, unsure 394, medium disagreements 5 (4 named lines, 1 `Member` line).
- By segment (medium/unsure): opening_act 7/15, radio_name 4/2, intro 321/118, u1_mc 4/2, u2_sketch 3/0,
  mc2 92/66, mc3 29/6, jounetsu_highway 1/1, mc4 97/38, mc5 140/120, mc6 6/2, close 8/4,
  end_greetings 0/4, outro 13/16.

## Crowd / All cleanup

No row needed cleaning. 0:28:46.52 is now Crowd 「りさき!」, but its v01 hint was already unsure, so it stays
unsure (scores 0.117 / 0.028 kept). All Crowd/Fan/All/Multiple rows in v02 are unsure.

## Medium hints that disagree with v02

Named lines:
- 1:06:35.20 mc2 Yasui Hina, hint Fukui Karen (0.511 / 0.083), runner-up Yasui Hina
- 2:01:40.54 mc5 Imamura Maria, hint Takemoto Kurumi (0.673 / 0.259)
- 2:04:49.07 mc5 Kuriyama Rina, hint Tanaka Iori (0.500 / 0.085)
- 2:07:38.87 mc5 Izawa Miyu, hint Eguchi Kokoha (0.451 / 0.084)

`Member` line with a medium hint:
- 0:53:06.32 u2_sketch Member, hint Eura Yuka (0.584 / 0.140)

The four named disagreements are the same as in v01 (content overrides there), so the v02 speaker is the
one to trust unless a review says otherwise.

## Overlaps

`possible_overlaps_v03.tsv`: 25 flags, 18-column layout, `second_voice` = `?` and `change_time` filled and
inside the cue on every row. No flagged cue was deleted, shifted, or re-texted in v02, so the file is
byte-identical to `possible_overlaps_v01.tsv` (sha256 e199755d…).

## Carried over from v01 notes

- Intro group photo 0:22:57–0:24:18, where the two opening-act guests return: hints there are scored
  against the 16 main cast only, so worth an ear check.
- This show is not in the voice bank, because it has not been reviewed.
