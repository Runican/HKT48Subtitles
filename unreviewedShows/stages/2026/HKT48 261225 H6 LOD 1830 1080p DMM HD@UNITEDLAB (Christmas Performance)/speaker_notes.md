# Speaker notes — 261225 H6 Mokugekisha Christmas Performance (unreviewed, v02)

Matched to `versions/v02.ass` (v02, sha256 14da6bc0…, 1,071 cues).
Hints and overlap flags were remapped from the v01 files (`speaker_hints_review_fullname_v01.tsv`, `possible_overlaps_v01.tsv`) onto v02.
`current_tag` and `main_speaker` are v02's speaker on every row. Added and start-shifted cues were re-embedded at their v02 bounds
from raw `original.wav` (WeSpeaker ResNet293-LM), with the same rebuilt centroids as the v01 remap.

## Cast and references

- Main cast (16): Ikuno Rina, Ishikawa Amiyu, Ichimura Airi, Kitagawa Hiiro, Kurihara Sae, Shibui Mina, Toyonaga Aki, Nakano Minami, Fujino Kokoha, Fuchigami Mai, Matsunaga Yui, Yanase Reia, Yamauchi Yuna, Yoshida Mei, Ryuto Ayane, Izawa Miyu (subbing for Ishimatsu Yuina).
- Zenza guests (2, only in `zenza_intro`, 0:00:08–0:00:36): Yamakawa Maria, Tsurukawa Nachi. Scored only against the 2 guests, committed-bank prototypes, bank cutoff cos ≥ 0.60.
- Same-show seeds: 255 intro self-intro cues, all 16 main cast seeded. All seeds are from the intro only, so high is capped at medium.
- Rebuilt centroids reproduce the pre-diar scores on all 1068 scored pre-diar rows (same check as v01).

## v02 diff (v01 → v02)

- Cues: 1070 → 1071. Unchanged bounds: 1068. End-shifted: 0. Split: 0. Deleted: 0.
- Added: 1 cue, 2:03:05.92–2:03:06.56 (christmas_mc) Shibui Mina 「なんか違う」 / "Something's off."
- Start-shifted: 2 cues:
  - 2:03:06.24–2:03:08.32 → 2:03:06.64–2:03:08.70 (christmas_mc) Ichimura Airi; JA さえちゃんオシャレに効かない → じゃあ、さえちゃん、おしゃれに効かないすぎだね; EN "Sae-chan, don't ask about fashion!" → "Then, Sae-chan, that's really not doing much for your style, is it?"
  - 2:03:08.32–2:03:10.34 → 2:03:08.78–2:03:10.34 (christmas_mc) Member 「ちょっと違う」 (start moved +0.46 s, end unchanged)
- Speaker changed: 1 cue, 2:01:32.34–2:01:34.44 (christmas_mc) Member → Ishikawa Amiyu; EN "You're such a good big sister!" → "I'm such a good big sister!"
- JA + EN text changed on 12 cues with unchanged bounds and speaker:

| start | segment | speaker | v01 JA → v02 JA | v01 EN → v02 EN |
|---|---|---|---|---|
| 0:29:41.54 | intro | Member | デーちゃんもね → 出た、もうね | De-chan too... → There it is! Honestly... |
| 0:30:15.02 | intro | Ichimura Airi | すごい似合い似合いしてる。 → すごいニヤニヤして… | It really suits her. → I'm grinning like crazy... |
| 0:37:15.89 | intro | Member | あー、すごい → あ、渋井！ | Oh, wow! → Oh, Shibui! |
| 0:41:28.17 | intro | Nakano Minami | 早く探しは? → かわいい子探しは? | And if you're looking quickly? → When looking for cute girls? |
| 1:22:45.20 | mc3 | Yamauchi Yuna | わざとらしい出方 → わざとらしいでかっ！ | What an over-the-top entrance! → That's ridiculously over-the-top! |
| 1:35:55.62 | encore_speech | Member | やったー!タイムパーティー行くぞー! → よっしゃー！アンコール行くぞー！ | Yay! Let's go to the time party! → Alright, let's go, encore! |
| 1:55:30.47 | christmas_mc | Member | ちゃんとやりたい → 待って！待って待って | I want to do it properly! → Wait! Wait, wait! |
| 1:55:32.17 | christmas_mc | Member | ちゃんとやりたい → ちょっと待った！ | I want to do it properly! → Hold on! |
| 1:56:50.14 | christmas_mc | Fuchigami Mai | しみきちゃんは寝らい寝の楽しみでね → 新劇場ね、来年楽しみだね | Looking forward to next year too... → The new theater, right? I'm looking forward to next year! |
| 1:56:54.42 | christmas_mc | Fuchigami Mai | ちょっとイカナンバー却下されたんですけど → まあ、ちょっと、いかんわ、却下されるんですけど | My cool idea got rejected, though. → Well, that's a bit much; it'll get rejected, though. |
| 2:01:48.41 | christmas_mc | Ishikawa Amiyu | あのお姉ちゃん私弟弟でその弟の → 私、あの、お姉ちゃん、私、弟、弟で。その弟の… | Um, I have younger brothers, and one of them... → Um, it's my older sister, me, and two younger brothers. And that brother... |
| 2:08:08.80 | sendoff | Toyonaga Aki | 案の定さ、もうこうすれば → ねえ、案の定さ、もうこうしさえの… | Just as I thought, if we do it like this... → See? Just as I thought, even when I do this... |

## Remap

- The 1068 unchanged-bound cues keep their v01 hint, confidence and scores; only `current_tag` and `ja_text` are refreshed to v02 (12 `ja_text` updates, 1 `current_tag` update at 2:01:32.34).
- No end-extended cues in v02.
- No Crowd/Fan/All/Multiple row carries a medium hint (34 Crowd rows, all unsure), and no row became a pure JA cheer, so nothing was cleaned.
- Re-embedded from raw `original.wav` at v02 bounds: the 1 added cue and the 2 start-shifted cues. Promotion gate: medium iff cos ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s, not Crowd/Fan/All/Multiple, not a pure JA cheer/acknowledgement.

| kind | start | end | dur | segment | v02 speaker | JA | v01 hint | top-1 | top-2 | cos | margin | v02 hint | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| added | 2:03:05.92 | 2:03:06.56 | 0.64 | christmas_mc | Shibui Mina | なんか違う | — | Ichimura Airi | Ryuto Ayane | 0.220 | 0.022 | unsure | fail (cos<0.50, margin<0.10, dur<0.7s) |
| start_shifted | 2:03:06.64 | 2:03:08.70 | 2.06 | christmas_mc | Ichimura Airi | じゃあ、さえちゃん、おしゃれに効かないすぎだね | medium Ichimura Airi (0.675 / 0.205) | Ichimura Airi | Ishikawa Amiyu | 0.637 | 0.259 | medium Ichimura Airi | pass (agrees with v02) |
| start_shifted | 2:03:08.78 | 2:03:10.34 | 1.56 | christmas_mc | Member | ちょっと違う | unsure (top cos 0.328 / 0.082) | Ichimura Airi | Nakano Minami | 0.386 | 0.137 | unsure | fail (cos<0.50) |

## v02 hint counts

- `speaker_hints.tsv`: 1,071 lines. 747 medium, 324 unsure, 0 high.
- Against the v02 speaker: agrees 742, unsure 324, medium disagreements 5 (3 named lines, 2 `Member` lines). Same 5 as v01.
- By segment (medium/unsure): zenza_intro 3/5, kage_ana 1/3, intro 317/113, mc2 41/19, mc3 173/52, encore_speech 0/1, mc4 33/10, christmas_mc 133/82, sendoff 11/9, end_greetings 1/4, outro 34/26.
- `possible_overlaps.tsv`: 25 flags, 18-column layout, `second_voice` is `?` on every row.

## Medium hints that disagree with v02

Named lines:
- 0:25:20.31 intro Fujino Kokoha, hint Ichimura Airi (0.49 / 0.053), runner-up Fujino Kokoha 「持ってきましたー!」
- 1:27:59.57 mc3 Ichimura Airi, hint Ikuno Rina (0.697 / 0.214), runner-up Fujino Kokoha 「けてください はいということで声を受けてください」
- 2:12:24.81 outro Izawa Miyu, hint Ishikawa Amiyu (0.455 / 0.056), runner-up Izawa Miyu 「Hに行けて」

`Member` lines with a medium hint:
- 0:04:27.00 kage_ana Member, hint Ryuto Ayane (0.482 / 0.066), runner-up Ishikawa Amiyu 「チームH目撃者公演始まります」
- 0:33:54.51 intro Member, hint Yamauchi Yuna (0.524 / 0.19), runner-up Kurihara Sae 「無理無理」

## Overlaps

- All 25 v01 flags map to unchanged v02 cues, and none of those cues changed text, JA, speaker or hint confidence. `possible_overlaps.tsv` is byte-identical to the v01 file (23 medium, 2 unsure main confidence).
- `change_time` is filled and inside the cue on every row; `text`, `ja_text`, `cue_start`, `cue_end`, `main_speaker` and `main_confidence` match v02 and the v02 hints 1:1.

## For a later review (Pass E/H)

- No new medium hint in v02.
- 2:03:08.78 christmas_mc `Member` 「ちょっと違う」: still unsure, but after the start move its top-1 is Ichimura Airi with margin 0.137 (≥ 0.10) and cos 0.386 (< 0.50). Worth a listen if the speaker matters.
- 2:03:05.92 christmas_mc Shibui Mina 「なんか違う」 (added, 0.64 s): unsure, top Ichimura Airi 0.220 / 0.022; too short and too weak to hint.
- 2:01:32.34 christmas_mc is now Ishikawa Amiyu; its hint stays unsure (top cos 0.396 / 0.088, runner-up Ryuto Ayane).
- Carried from v01: 0:33:54.51 intro `Member` 「無理無理」 medium Yamauchi Yuna (0.524 / 0.190).
- The unsure lines (324) and the 25 overlap flags are the quickest places to check speakers.
- This show is not in the voice bank, because it has not been reviewed.
