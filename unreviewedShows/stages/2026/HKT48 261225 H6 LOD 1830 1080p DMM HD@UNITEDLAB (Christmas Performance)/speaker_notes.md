# Speaker notes — 261225 H6 Mokugekisha Christmas Performance (unreviewed)

Matched to `HKT48 261225 H6 LOD 1830 1080p DMM HD@UNITEDLAB (Christmas Performance).ass` (v01, sha256 4ac2e48c…).
Hints and overlap flags were computed on `v01_pre_diar_cues.json` (1,069 cues) and remapped onto v01 (1,070 cues).
`current_tag` and `main_speaker` are v01's speaker on every row. Added/split cues, timing-shifted cues and
eligible unsure cues were re-embedded at their v01 bounds from raw `original.wav` (WeSpeaker ResNet293-LM).

## Cast and references

- Main cast (16): Ikuno Rina, Ishikawa Amiyu, Ichimura Airi, Kitagawa Hiiro, Kurihara Sae, Shibui Mina, Toyonaga Aki, Nakano Minami, Fujino Kokoha, Fuchigami Mai, Matsunaga Yui, Yanase Reia, Yamauchi Yuna, Yoshida Mei, Ryuto Ayane, Izawa Miyu (subbing for Ishimatsu Yuina).
- Zenza guests (2, only in `zenza_intro`, 0:00:08–0:00:36): Yamakawa Maria, Tsurukawa Nachi.
- Same-show seeds: 255 intro self-intro cues, all 16 main cast seeded (10–22 seeds each). All seeds are from the intro only, so high is capped at medium.
- Bank check: every main-cast seed centroid matches its own committed-bank voice best (cos 0.810–0.971). Leave-one-out on seed cues: 99.6% agreement on medium (243/244).
- `zenza_intro` is scored only against the 2 guests, using committed-bank prototypes (Yamakawa Maria 54 bank lines, Tsurukawa Nachi 44), with the bank cutoff cos ≥ 0.60. The 16 main cast are never candidates there, and the guests are never candidates outside `zenza_intro`.
- Rebuilt centroids reproduce the pre-diar scores on all 1068 scored pre-diar rows.

## v01 diff (pre-diar → v01)

- Cues: 1069 → 1070. Unchanged bounds: 840. Deleted: 0.
- End-shifted, same start: 224 cues, all end extensions (+0.01 s to +2.84 s), mostly reading-time extensions from the v01 build. None runs past the next cue's start.
- Start-shifted: 4 cues (the LEAD / early-start moves):
  - 0:38:27.96–0:38:32.62 → 0:38:30.18–0:38:32.62 (intro) Fujino Kokoha 「はい、私がせーのって言ったココハとお願いします」
  - 1:23:27.37–1:23:33.17 → 1:23:29.73–1:23:33.17 (mc3) Ichimura Airi 「コラボさせていただいてるからとかではなく」
  - 1:27:27.48–1:27:31.82 → 1:27:28.50–1:27:29.90 (mc3) Member 「ただた」
  - 2:12:09.33–2:12:13.61 → 2:12:12.13–2:12:13.61 (outro) Shibui Mina 「楽しい3ヶ月だもん、みんな」
- Split: 1 pre-diar cue became 2 v01 cues (1 added cue):
  - 2:03:12.26–2:03:16.73 「ないからもうぴったり」 → 2:03:12.26–2:03:15.07 Ichimura Airi 「あきちゃん前髪がないから」 + 2:03:15.07–2:03:16.73 Ichimura Airi 「ないからもうぴったり」
- JA text changed on 66 cues with the same start (wording/spelling fixes). Speaker changed on 826 cues (v01 assigned names after translation).

Carried unchanged: the 840 cues with unchanged bounds keep their pre-diar hint, confidence and scores (only `current_tag`/`ja_text` refreshed), except eligible unsure ones, which were re-embedded (below).
Rule for end-extended cues (revised 2026-12-26): the 135 end-extended cues that were medium in pre-diar keep their pre-diar medium hint and scores, which were scored on the actual speech window before the reading-time padding. Only `end`, `current_tag` and `ja_text` are updated to v01; they are not re-embedded over the padded tail.
Re-embedded from raw `original.wav` at their v01 bounds: the 89 end-extended cues that were unsure in pre-diar, plus the 4 start-shifted, 1 split first half and 1 added cue. They are scored with the promotion gates: medium iff cos ≥ 0.50, margin ≥ 0.10, duration ≥ 0.7 s, not Crowd/Fan/All/Multiple, not a pure JA cheer/acknowledgement, and (in `zenza_intro`) guest cos ≥ 0.60.

### End-extended cues that were medium in pre-diar (kept)

135 cues, all still medium with the pre-diar hint and scores. By segment: zenza_intro 1, intro 54, mc2 4, mc3 33, mc4 5, christmas_mc 26, sendoff 5, end_greetings 1, outro 6.

### Raw-WAV re-embed of added/split/shifted cues and end-extended unsure cues

| kind | medium | unsure |
|---|---|---|
| end_shifted | 2 | 87 |
| start_shifted | 3 | 1 |
| split | 0 | 1 |
| added | 1 | 0 |

Changes against the pre-diar hint on these cues:

- medium → unsure: 1 (the split first half). No end-extended medium cue was demoted or flipped, because those keep their pre-diar hint:
  - 2:03:12.26–2:03:15.07 christmas_mc Ichimura Airi 「あきちゃん前髪がないから」: was medium Ichimura Airi (0.519 / 0.21); now top Ryuto Ayane (0.200 / 0.019), cos<0.50, margin<0.10
- unsure → medium: 2:
  - 0:00:27.85–0:00:28.99 zenza_intro Yamakawa Maria 「それでは聴いてください」: was unsure (top Yamakawa Maria 0.562 / 0.292); now medium Yamakawa Maria (0.650 / 0.328)
  - 0:33:54.51–0:33:55.39 intro Member 「無理無理」: was unsure (top Yamauchi Yuna 0.284 / 0.076); now medium Yamauchi Yuna (0.524 / 0.190)
- medium name changed: 0:
- added 2:03:15.07–2:03:16.73 (second half of the split): medium Ichimura Airi, same as v01.

Full table (scores at v01 bounds; pre = pre-diar hint):

| kind | start | end | dur | seg | v01 speaker | JA | pre hint | top-1 | top-2 | cos | margin | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| end_shifted | 0:00:23.37 | 0:00:24.55 | 1.18 | zenza_intro | Tsurukawa Nachi | 靏川なちです | unsure (top Tsurukawa Nachi 0.53/0.178) | Tsurukawa Nachi | Yamakawa Maria | 0.557 | 0.151 | unsure (guest_bank_cutoff) |
| end_shifted | 0:00:27.85 | 0:00:28.99 | 1.14 | zenza_intro | Yamakawa Maria | それでは聴いてください | unsure (top Yamakawa Maria 0.562/0.292) | Yamakawa Maria | Tsurukawa Nachi | 0.650 | 0.328 | medium Yamakawa Maria |
| end_shifted | 0:22:50.14 | 0:22:50.73 | 0.59 | intro | Member | ありがとうございます | unsure (top Ryuto Ayane 0.091/0.001) | Ichimura Airi | Yoshida Mei | 0.112 | 0.009 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:23:21.10 | 0:23:21.86 | 0.76 | intro | Member | むずい | unsure (top Toyonaga Aki 0.252/0.026) | Toyonaga Aki | Yanase Reia | 0.232 | 0.081 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 0:23:32.12 | 0:23:32.71 | 0.59 | intro | Member | ありがとうございます | unsure (top Yanase Reia 0.266/0.052) | Fuchigami Mai | Nakano Minami | 0.429 | 0.017 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:23:52.18 | 0:23:52.77 | 0.59 | intro | Member | ゆうなさん | unsure (top Toyonaga Aki 0.272/0.042) | Toyonaga Aki | Kurihara Sae | 0.374 | 0.085 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 0:24:25.88 | 0:24:26.47 | 0.59 | intro | Member | ありがとうございます | unsure (top Ryuto Ayane 0.15/0.004) | Ryuto Ayane | Izawa Miyu | 0.277 | 0.125 | unsure (cos<0.50, dur<0.7s, pure_cheer) |
| end_shifted | 0:26:05.81 | 0:26:06.58 | 0.77 | intro | Member | ごめんごめん | unsure (top Yanase Reia 0.259/0.008) | Yanase Reia | Kurihara Sae | 0.277 | 0.028 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 0:27:10.80 | 0:27:11.39 | 0.59 | intro | Member | ありがとうございます | unsure (top Izawa Miyu 0.333/0.057) | Ryuto Ayane | Izawa Miyu | 0.447 | 0.049 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:27:15.34 | 0:27:15.58 | 0.24 | intro | Member | え? | unsure (top Kitagawa Hiiro 0.13/0.0) | Ryuto Ayane | Izawa Miyu | 0.231 | 0.103 | unsure (cos<0.50, dur<0.7s) |
| end_shifted | 0:27:22.78 | 0:27:23.54 | 0.76 | intro | Member | 本当か? | unsure (top Kurihara Sae 0.194/0.064) | Kurihara Sae | Fujino Kokoha | 0.186 | 0.072 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 0:28:15.00 | 0:28:16.06 | 1.06 | intro | Member | お願いします | unsure (top  /) | Ryuto Ayane | Ishikawa Amiyu | 0.424 | 0.080 | unsure (cos<0.50, margin<0.10, pure_cheer) |
| end_shifted | 0:29:15.20 | 0:29:15.79 | 0.59 | intro | Member | ありがとうございます | unsure (top Ryuto Ayane 0.248/0.086) | Ryuto Ayane | Ichimura Airi | 0.287 | 0.087 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:29:30.80 | 0:29:32.45 | 1.65 | intro | Member | 一緒じゃない? | unsure (top Ishikawa Amiyu 0.401/0.012) | Fuchigami Mai | Kitagawa Hiiro | 0.429 | 0.094 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 0:29:52.20 | 0:29:53.26 | 1.06 | intro | Member | お願いします | unsure (top Kurihara Sae 0.192/0.058) | Kurihara Sae | Ishikawa Amiyu | 0.272 | 0.100 | unsure (cos<0.50, margin<0.10, pure_cheer) |
| end_shifted | 0:30:01.67 | 0:30:02.26 | 0.59 | intro | Ichimura Airi | ありがとうございます | unsure (top Ichimura Airi 0.311/0.133) | Ichimura Airi | Ishikawa Amiyu | 0.361 | 0.084 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:30:27.18 | 0:30:28.47 | 1.29 | intro | Member | あーそういえば、 | unsure (top Ichimura Airi 0.265/0.016) | Ichimura Airi | Matsunaga Yui | 0.302 | 0.038 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 0:30:34.07 | 0:30:35.95 | 1.88 | intro | Member | 一昨日聞いたぞ。 | unsure (top Yamauchi Yuna 0.265/0.027) | Yamauchi Yuna | Kitagawa Hiiro | 0.439 | 0.088 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 0:32:41.39 | 0:32:41.98 | 0.59 | intro | Member | ありがとうございます | unsure (top Ichimura Airi 0.191/0.051) | Izawa Miyu | Ishikawa Amiyu | 0.334 | 0.065 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:32:47.15 | 0:32:48.21 | 1.06 | intro | Member | お願いします | unsure (top Nakano Minami 0.159/0.004) | Izawa Miyu | Ishikawa Amiyu | 0.387 | 0.031 | unsure (cos<0.50, margin<0.10, pure_cheer) |
| end_shifted | 0:32:53.69 | 0:32:54.28 | 0.59 | intro | Member | ありがとうございます | unsure (top Toyonaga Aki 0.307/0.008) | Izawa Miyu | Shibui Mina | 0.239 | 0.006 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:33:32.11 | 0:33:33.17 | 1.06 | intro | Izawa Miyu | よろしくお願いします | unsure (top Izawa Miyu 0.587/0.215) | Izawa Miyu | Ryuto Ayane | 0.647 | 0.201 | unsure (pure_cheer) |
| end_shifted | 0:33:43.59 | 0:33:44.18 | 0.59 | intro | Member | ありがとうございます | unsure (top Ichimura Airi 0.134/0.021) | Ishikawa Amiyu | Yanase Reia | 0.322 | 0.009 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:33:54.51 | 0:33:55.39 | 0.88 | intro | Member | 無理無理 | unsure (top Yamauchi Yuna 0.284/0.076) | Yamauchi Yuna | Kurihara Sae | 0.524 | 0.190 | medium Yamauchi Yuna |
| end_shifted | 0:34:33.09 | 0:34:33.68 | 0.59 | intro | Member | ありがとうございます | unsure (top Ichimura Airi 0.168/0.02) | Yoshida Mei | Ichimura Airi | 0.181 | 0.026 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:34:37.57 | 0:34:38.63 | 1.06 | intro | Yoshida Mei | よろしくお願いします | unsure (top Yoshida Mei 0.767/0.381) | Yoshida Mei | Ishikawa Amiyu | 0.756 | 0.371 | unsure (pure_cheer) |
| end_shifted | 0:35:45.20 | 0:35:47.02 | 1.82 | intro | Member | 唐揚げと一緒だね | unsure (top Yamauchi Yuna 0.331/0.06) | Yamauchi Yuna | Kitagawa Hiiro | 0.304 | 0.041 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 0:37:07.91 | 0:37:08.56 | 0.65 | intro | Member | それから | unsure (top Matsunaga Yui 0.17/0.008) | Matsunaga Yui | Ichimura Airi | 0.244 | 0.047 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 0:37:51.48 | 0:37:52.07 | 0.59 | intro | Member | ありがとうございます | unsure (top Nakano Minami 0.047/0.007) | Kurihara Sae | Nakano Minami | 0.540 | 0.021 | unsure (margin<0.10, dur<0.7s, pure_cheer) |
| start_shifted | 0:38:30.18 | 0:38:32.62 | 2.44 | intro | Fujino Kokoha | はい、私がせーのって言ったココハとお願いします | medium Fujino Kokoha | Fujino Kokoha | Nakano Minami | 0.790 | 0.287 | medium Fujino Kokoha |
| end_shifted | 0:38:38.94 | 0:38:39.53 | 0.59 | intro | Member | ありがとうございます | unsure (top Ishikawa Amiyu 0.307/0.015) | Fujino Kokoha | Ikuno Rina | 0.516 | 0.099 | unsure (margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:38:48.04 | 0:38:48.63 | 0.59 | intro | Member | ありがとうございます | unsure (top Fujino Kokoha 0.357/0.058) | Fujino Kokoha | Ishikawa Amiyu | 0.418 | 0.055 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:40:27.19 | 0:40:27.78 | 0.59 | intro | Member | ありがとうございます | unsure (top Fujino Kokoha 0.083/0.011) | Shibui Mina | Ishikawa Amiyu | 0.258 | 0.010 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:41:27.09 | 0:41:27.86 | 0.77 | intro | Crowd | 南向き! | unsure (top Ichimura Airi 0.108/0.005) | Ishikawa Amiyu | Ichimura Airi | 0.105 | 0.002 | unsure (cos<0.50, margin<0.10, v01_speaker_Crowd) |
| end_shifted | 0:41:30.93 | 0:41:31.52 | 0.59 | intro | Member | ありがとうございます | unsure (top Nakano Minami 0.389/0.094) | Nakano Minami | Fuchigami Mai | 0.513 | 0.100 | unsure (dur<0.7s, pure_cheer) |
| end_shifted | 0:41:36.39 | 0:41:37.45 | 1.06 | intro | Nakano Minami | よろしくお願いします | unsure (top Nakano Minami 0.526/0.158) | Nakano Minami | Kitagawa Hiiro | 0.614 | 0.145 | unsure (pure_cheer) |
| end_shifted | 0:41:41.87 | 0:41:42.46 | 0.59 | intro | Member | ありがとうございます | unsure (top Ryuto Ayane 0.231/0.004) | Nakano Minami | Fuchigami Mai | 0.316 | 0.022 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 0:42:34.75 | 0:42:36.10 | 1.35 | intro | Member | もっと届けれますか | unsure (top Nakano Minami 0.326/0.034) | Nakano Minami | Yamauchi Yuna | 0.323 | 0.004 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:03:57.80 | 1:03:58.39 | 0.59 | mc2 | Member | ありがとうございます | unsure (top Fujino Kokoha 0.398/0.028) | Fujino Kokoha | Nakano Minami | 0.539 | 0.058 | unsure (margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 1:05:19.14 | 1:05:20.24 | 1.1 | mc2 | Member | おそそけってこと? | unsure (top Fuchigami Mai 0.276/0.007) | Ichimura Airi | Fujino Kokoha | 0.371 | 0.032 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:05:39.52 | 1:05:39.76 | 0.24 | mc2 | Member | え? | unsure (top Kitagawa Hiiro 0.131/0.0) | Ichimura Airi | Ryuto Ayane | 0.193 | 0.000 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 1:06:02.48 | 1:06:03.66 | 1.18 | mc2 | Member | 盛り上がれますか? | unsure (top Fujino Kokoha 0.531/0.043) | Fujino Kokoha | Nakano Minami | 0.568 | 0.044 | unsure (margin<0.10) |
| end_shifted | 1:19:03.16 | 1:19:04.40 | 1.24 | mc3 | Member | だって怖いよ。 | unsure (top Shibui Mina 0.407/0.044) | Shibui Mina | Matsunaga Yui | 0.406 | 0.085 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:19:08.88 | 1:19:09.53 | 0.65 | mc3 | Member | そうなんだ。 | unsure (top Ishikawa Amiyu 0.109/0.042) | Ishikawa Amiyu | Yoshida Mei | 0.070 | 0.028 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 1:19:10.58 | 1:19:11.52 | 0.94 | mc3 | Toyonaga Aki | 言っていいかな? | unsure (top Toyonaga Aki 0.468/0.136) | Toyonaga Aki | Izawa Miyu | 0.478 | 0.179 | unsure (cos<0.50) |
| end_shifted | 1:19:34.00 | 1:19:34.77 | 0.77 | mc3 | Member | そうだよね | unsure (top Nakano Minami 0.319/0.005) | Toyonaga Aki | Ryuto Ayane | 0.405 | 0.059 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:19:38.92 | 1:19:40.51 | 1.59 | mc3 | Member | サンタさん来た人? | unsure (top Kurihara Sae 0.275/0.013) | Kurihara Sae | Ishikawa Amiyu | 0.320 | 0.035 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:20:19.08 | 1:20:20.55 | 1.47 | mc3 | Member | あ ごめんミスった | unsure (top Ikuno Rina 0.483/0.069) | Yoshida Mei | Ikuno Rina | 0.503 | 0.037 | unsure (margin<0.10) |
| end_shifted | 1:20:27.02 | 1:20:27.78 | 0.76 | mc3 | Member | コンコン | unsure (top Toyonaga Aki 0.092/0.022) | Toyonaga Aki | Ryuto Ayane | 0.227 | 0.066 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:21:44.70 | 1:21:46.17 | 1.47 | mc3 | Member | 言われちゃって | unsure (top Shibui Mina 0.277/0.046) | Shibui Mina | Ishikawa Amiyu | 0.399 | 0.054 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:22:50.99 | 1:22:51.58 | 0.59 | mc3 | Member | よろしくお願いします | unsure (top Yanase Reia 0.252/0.038) | Yanase Reia | Ryuto Ayane | 0.279 | 0.081 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| start_shifted | 1:23:29.73 | 1:23:33.17 | 3.44 | mc3 | Ichimura Airi | コラボさせていただいてるからとかではなく | medium Ichimura Airi | Ichimura Airi | Fujino Kokoha | 0.795 | 0.263 | medium Ichimura Airi |
| end_shifted | 1:25:14.78 | 1:25:16.84 | 2.06 | mc3 | Member | 三回くらい言ってました | unsure (top Kitagawa Hiiro 0.386/0.022) | Kitagawa Hiiro | Fujino Kokoha | 0.409 | 0.034 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:26:06.78 | 1:26:09.90 | 3.12 | mc3 | Yamauchi Yuna | なんか裏で台本渡されてる | unsure (top Yamauchi Yuna 0.381/0.13) | Yamauchi Yuna | Yanase Reia | 0.408 | 0.108 | unsure (cos<0.50) |
| start_shifted | 1:27:28.50 | 1:27:29.90 | 1.4 | mc3 | Member | ただた | unsure (top Ryuto Ayane 0.313/0.019) | Ryuto Ayane | Kurihara Sae | 0.155 | 0.069 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:49:12.50 | 1:49:13.97 | 1.47 | mc4 | Member | アンコールありがとうございます | unsure (top Toyonaga Aki 0.337/0.055) | Toyonaga Aki | Yamauchi Yuna | 0.340 | 0.063 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:50:08.42 | 1:50:09.89 | 1.47 | mc4 | Izawa Miyu | はいありがとうございました | unsure (top Izawa Miyu 0.546/0.223) | Izawa Miyu | Ryuto Ayane | 0.704 | 0.239 | unsure (pure_cheer) |
| end_shifted | 1:51:16.94 | 1:51:18.70 | 1.76 | mc4 | Toyonaga Aki | 代謝上げれますか? | unsure (top Toyonaga Aki 0.333/0.02) | Toyonaga Aki | Ryuto Ayane | 0.348 | 0.027 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:51:19.72 | 1:51:20.31 | 0.59 | mc4 | Member | ありがとうございます | unsure (top Kitagawa Hiiro 0.039/0.017) | Ryuto Ayane | Izawa Miyu | 0.073 | 0.019 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 1:51:28.54 | 1:51:29.13 | 0.59 | mc4 | Member | パイオニア | unsure (top Ryuto Ayane 0.309/0.01) | Izawa Miyu | Toyonaga Aki | 0.258 | 0.021 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 1:55:24.37 | 1:55:25.55 | 1.18 | christmas_mc | Member | ありがとうございました。 | unsure (top Toyonaga Aki 0.101/0.003) | Ryuto Ayane | Izawa Miyu | 0.308 | 0.058 | unsure (cos<0.50, margin<0.10, pure_cheer) |
| end_shifted | 1:56:07.82 | 1:56:08.58 | 0.76 | christmas_mc | Member | そうや。 | unsure (top Toyonaga Aki 0.173/0.03) | Toyonaga Aki | Ryuto Ayane | 0.196 | 0.034 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:56:09.24 | 1:56:09.83 | 0.59 | christmas_mc | Member | やったね。 | unsure (top Nakano Minami 0.235/0.018) | Nakano Minami | Kitagawa Hiiro | 0.269 | 0.007 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 1:56:43.62 | 1:56:45.33 | 1.71 | christmas_mc | Member | 起きれないよ | unsure (top Toyonaga Aki 0.229/0.01) | Shibui Mina | Toyonaga Aki | 0.313 | 0.012 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:57:20.06 | 1:57:21.00 | 0.94 | christmas_mc | Member | 見せかけて | unsure (top Fuchigami Mai 0.337/0.069) | Fuchigami Mai | Nakano Minami | 0.486 | 0.135 | unsure (cos<0.50) |
| end_shifted | 1:57:25.92 | 1:57:26.51 | 0.59 | christmas_mc | Member | まさかの? | unsure (top Shibui Mina 0.103/0.056) | Ishikawa Amiyu | Ichimura Airi | 0.203 | 0.030 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 1:57:26.98 | 1:57:27.69 | 0.71 | christmas_mc | Member | なにこれ | unsure (top Kitagawa Hiiro 0.169/0.009) | Toyonaga Aki | Ryuto Ayane | 0.196 | 0.008 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:57:35.24 | 1:57:38.06 | 2.82 | christmas_mc | Member | 先取りトナカイしてたからさ | unsure (top Nakano Minami 0.67/0.011) | Fuchigami Mai | Nakano Minami | 0.642 | 0.004 | unsure (margin<0.10) |
| end_shifted | 1:57:38.92 | 1:57:40.21 | 1.29 | christmas_mc | Member | 楽しみですね | unsure (top Ichimura Airi 0.396/0.063) | Ichimura Airi | Kitagawa Hiiro | 0.423 | 0.073 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:58:18.91 | 1:58:20.50 | 1.59 | christmas_mc | Member | 名義嫌です | unsure (top Matsunaga Yui 0.44/0.013) | Matsunaga Yui | Fujino Kokoha | 0.519 | 0.072 | unsure (margin<0.10) |
| end_shifted | 1:58:49.81 | 1:58:50.97 | 1.16 | christmas_mc | Member | どういうこと? | unsure (top Shibui Mina 0.217/0.029) | Ryuto Ayane | Izawa Miyu | 0.278 | 0.063 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 1:59:04.69 | 1:59:05.98 | 1.29 | christmas_mc | Member | ではそうですね皆さん | unsure (top Matsunaga Yui 0.511/0.012) | Ryuto Ayane | Ishikawa Amiyu | 0.547 | 0.027 | unsure (margin<0.10) |
| end_shifted | 1:59:43.44 | 1:59:45.28 | 1.84 | christmas_mc | Member | 高校1年生です | unsure (top Ryuto Ayane 0.413/0.025) | Ryuto Ayane | Ishikawa Amiyu | 0.507 | 0.036 | unsure (margin<0.10) |
| end_shifted | 2:00:23.34 | 2:00:25.22 | 1.88 | christmas_mc | Member | ハマチになりました | unsure (top Ryuto Ayane 0.533/0.028) | Ryuto Ayane | Ishikawa Amiyu | 0.553 | 0.091 | unsure (margin<0.10) |
| end_shifted | 2:00:38.46 | 2:00:40.28 | 1.82 | christmas_mc | Member | お正月持ってきてくれるの? | unsure (top Ichimura Airi 0.444/0.038) | Ichimura Airi | Shibui Mina | 0.454 | 0.043 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 2:00:58.72 | 2:00:59.58 | 0.86 | christmas_mc | Ichimura Airi | 早くない? | unsure (top Ichimura Airi 0.346/0.145) | Ichimura Airi | Izawa Miyu | 0.382 | 0.151 | unsure (cos<0.50) |
| end_shifted | 2:02:20.04 | 2:02:22.04 | 2.0 | christmas_mc | Member | あれくださいって | unsure (top Ryuto Ayane 0.543/0.013) | Ryuto Ayane | Ishikawa Amiyu | 0.544 | 0.042 | unsure (margin<0.10) |
| end_shifted | 2:02:30.36 | 2:02:31.12 | 0.76 | christmas_mc | Member | そうだよ | unsure (top Ikuno Rina 0.11/0.001) | Ikuno Rina | Yamauchi Yuna | 0.142 | 0.013 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 2:02:57.65 | 2:02:58.42 | 0.77 | christmas_mc | Member | 集合! | unsure (top Ichimura Airi 0.258/0.015) | Ishikawa Amiyu | Ichimura Airi | 0.268 | 0.010 | unsure (cos<0.50, margin<0.10) |
| split | 2:03:12.26 | 2:03:15.07 | 2.81 | christmas_mc | Ichimura Airi | あきちゃん前髪がないから | medium Ichimura Airi | Ryuto Ayane | Yamauchi Yuna | 0.200 | 0.019 | unsure (cos<0.50, margin<0.10) |
| added | 2:03:15.07 | 2:03:16.73 | 1.66 | christmas_mc | Ichimura Airi | ないからもうぴったり | — | Ichimura Airi | Fujino Kokoha | 0.617 | 0.269 | medium Ichimura Airi |
| end_shifted | 2:03:46.42 | 2:03:47.18 | 0.76 | christmas_mc | Member | 違う! | unsure (top Nakano Minami 0.203/0.007) | Nakano Minami | Izawa Miyu | 0.172 | 0.012 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 2:04:07.22 | 2:04:09.30 | 2.08 | christmas_mc | Member | さえちゃんも違う | unsure (top Toyonaga Aki 0.298/0.069) | Toyonaga Aki | Ishikawa Amiyu | 0.318 | 0.061 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 2:04:12.01 | 2:04:13.48 | 1.47 | christmas_mc | Member | よーし、やろっかねー | unsure (top Kurihara Sae 0.592/0.014) | Kurihara Sae | Yamauchi Yuna | 0.588 | 0.051 | unsure (margin<0.10) |
| end_shifted | 2:08:16.52 | 2:08:17.11 | 0.59 | sendoff | Member | お願いします。 | unsure (top Ichimura Airi 0.278/0.053) | Shibui Mina | Ichimura Airi | 0.442 | 0.066 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 2:08:28.64 | 2:08:30.10 | 1.46 | sendoff | Member | ありがとうございました。 | unsure (top Ryuto Ayane 0.232/0.032) | Ishikawa Amiyu | Izawa Miyu | 0.272 | 0.061 | unsure (cos<0.50, margin<0.10, pure_cheer) |
| end_shifted | 2:08:38.62 | 2:08:39.12 | 0.5 | sendoff | Ryuto Ayane | ということで、 | unsure (top Kitagawa Hiiro 0.098/0.014) | Nakano Minami | Ryuto Ayane | 0.326 | 0.067 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| end_shifted | 2:12:04.83 | 2:12:05.24 | 0.41 | outro | Member | 渋井 | unsure (top Ikuno Rina 0.23/0.03) | Kurihara Sae | Toyonaga Aki | 0.266 | 0.007 | unsure (cos<0.50, margin<0.10, dur<0.7s) |
| start_shifted | 2:12:12.13 | 2:12:13.61 | 1.48 | outro | Shibui Mina | 楽しい3ヶ月だもん、みんな | medium Shibui Mina | Shibui Mina | Matsunaga Yui | 0.685 | 0.329 | medium Shibui Mina |
| end_shifted | 2:12:28.41 | 2:12:29.00 | 0.59 | outro | Member | ありがとうございます | unsure (top Ikuno Rina 0.076/0.028) | Ikuno Rina | Ryuto Ayane | 0.124 | 0.002 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 2:12:30.73 | 2:12:31.32 | 0.59 | outro | Member | ありがとうございます | unsure (top Ryuto Ayane 0.171/0.021) | Ryuto Ayane | Kitagawa Hiiro | 0.184 | 0.050 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 2:12:36.71 | 2:12:37.48 | 0.77 | outro | Member | そうですね | unsure (top Kitagawa Hiiro 0.368/0.076) | Nakano Minami | Ichimura Airi | 0.335 | 0.035 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 2:13:13.13 | 2:13:13.72 | 0.59 | outro | Member | ありがとう | unsure (top Ryuto Ayane 0.184/0.041) | Izawa Miyu | Ryuto Ayane | 0.189 | 0.019 | unsure (cos<0.50, margin<0.10, dur<0.7s, pure_cheer) |
| end_shifted | 2:13:31.19 | 2:13:33.92 | 2.73 | outro | Member | 気づいたら茶色が置かれてたから | unsure (top Kurihara Sae 0.328/0.078) | Kurihara Sae | Fuchigami Mai | 0.347 | 0.081 | unsure (cos<0.50, margin<0.10) |
| end_shifted | 2:13:53.02 | 2:13:54.08 | 1.06 | outro | Member | めっちゃいいやん | unsure (top Fujino Kokoha 0.295/0.062) | Fujino Kokoha | Ichimura Airi | 0.327 | 0.052 | unsure (cos<0.50, margin<0.10) |

## v01 hint counts

- `speaker_hints.tsv`: 1,070 lines. 747 medium, 323 unsure, 0 high.
- Against the v01 speaker: agrees 742, unsure 323, medium disagreements 5 (3 named lines, 2 `Member` lines).
- By segment (medium/unsure): zenza_intro 3/5, kage_ana 1/3, intro 317/113, mc2 41/19, mc3 173/52, encore_speech 0/1, mc4 33/10, christmas_mc 133/81, sendoff 11/9, end_greetings 1/4, outro 34/26.
- `possible_overlaps.tsv`: 25 flags, 18-column layout, `second_voice` is `?` on every row.

## Non-person rows

- v01 has 34 Crowd/Fan/All/Multiple rows (Crowd 34); all are unsure.
- No carried medium hint sat on a Crowd/Fan/All/Multiple row, so nothing had to be cleaned.

## Raw-WAV re-embedding of unsure cues (unchanged bounds)

- 234 carried unsure rows on unchanged bounds: 57 skipped (24 pure_cheer, 33 current_tag_Crowd) and 177 re-embedded.
- **Promoted to medium: 0.**
- Unsure lines that meet cos ≥ 0.50 and margin ≥ 0.10 but stay unsure:
  - 0:00:12.25 zenza_intro Yamakawa Maria 「チームHさんの公演では」, top Yamakawa Maria (0.570 / 0.231), guest_bank_cutoff
  - 0:00:18.97 zenza_intro Yamakawa Maria 「山川マリアです」, top Yamakawa Maria (0.573 / 0.321), guest_bank_cutoff
  - 0:34:48.07 intro Yoshida Mei 「特になくて」, top Yoshida Mei (0.613 / 0.164), dur<0.7s

## Medium hints that disagree with v01

Named lines:
- 0:25:20.31 intro Fujino Kokoha, hint Ichimura Airi (0.49 / 0.053), runner-up Fujino Kokoha 「持ってきましたー!」
- 1:27:59.57 mc3 Ichimura Airi, hint Ikuno Rina (0.697 / 0.214), runner-up Fujino Kokoha 「けてください はいということで声を受けてください」
- 2:12:24.81 outro Izawa Miyu, hint Ishikawa Amiyu (0.455 / 0.056), runner-up Izawa Miyu 「Hに行けて」

`Member` lines with a medium hint:
- 0:04:27.00 kage_ana Member, hint Ryuto Ayane (0.482 / 0.066), runner-up Ishikawa Amiyu 「チームH目撃者公演始まります」
- 0:33:54.51 intro Member, hint Yamauchi Yuna (0.524 / 0.19), runner-up Kurihara Sae 「無理無理」

## Overlaps

25 pre-diar flags carried to their v01 cue (intro 2, mc2 2, mc3 11, christmas_mc 7, outro 3); none dropped. `text` is now the v01 English ASS text on 25 rows.
- 1:23:22.87 (same cue): ja_text なんか思い出す → なんか自己紹介を思い出す
- 1:23:27.37 (start_shifted cue): cue_start 1:23:27.37 → 1:23:29.73; change_time 1:23:27.37 → 1:23:29.73
- 1:27:07.82 (same cue): ja_text ちょっと帽子貸してくれ、みたいな感じで、沙耶ちゃんにね、ちょっと言ってたのよ。 → ちょっと帽子貸してくれ、みたいな感じで、紗英ちゃんにね、ちょっと言ってたのよ。
- 1:28:23.11 (same cue): main_speaker unsure → Member
- 2:00:59.66 (end_shifted cue): cue_end 2:01:01.96 → 2:01:02.00; ja_text アメンちゃんはまず何歳? → あみゆんちゃんはまず何歳?
- 2:03:12.26 (split cue -> piece holding change_time): cue_end 2:03:16.73 → 2:03:15.07; ja_text ないからもうぴったり → あきちゃん前髪がないから; main_confidence medium → unsure
- 2:03:27.11 (same cue): ja_text 私たち、卒業と仲良いという事なんですけど → 私たち、卒業トナカイという事なんですけど
- 2:12:09.33 (start_shifted cue): cue_start 2:12:09.33 → 2:12:12.13; change_time 2:12:09.67 → 2:12:12.13
- `change_time` is filled and inside the cue on every row. The split cue 2:03:12.26 flag stays on the first half (2:03:12.26–2:03:15.07), which holds its change_time.

## For a later review (Pass E/H)

- Fold candidates: 0:33:54.51 intro `Member` 「無理無理」 is now medium Yamauchi Yuna (0.524 / 0.190) after its end extension. 0:00:27.85 zenza_intro is now medium Yamakawa Maria (0.650 / 0.328), which agrees with v01.
- 1:57:56.93 christmas_mc Toyonaga Aki 「もうない子じゃない?さすがに」: end-extended, kept its pre-diar medium Toyonaga Aki hint (0.489 / 0.06), which agrees with v01.
- 2:12:24.81 outro Izawa Miyu 「Hに行けて」: end-extended, kept its pre-diar medium Ishikawa Amiyu hint (0.455 / 0.056, runner-up Izawa Miyu), a weak disagreement with v01.
- Split at 2:03:12.26: first half 「あきちゃん前髪がないから」 is unsure (top Ryuto Ayane 0.200 / 0.019) although v01 tags Ichimura Airi; second half 「ないからもうぴったり」 is medium Ichimura Airi (0.617 / 0.269).
- The split first half 2:03:12.26 is the only previously medium cue that became unsure (listed above).
- kage_ana 0:04:27.00: weak medium Ryuto Ayane hint (0.482 / 0.066); kage-ana speaker unknown. 0:25:20.31 intro 「持ってきましたー!」: medium Ichimura Airi (0.490 / 0.053) vs v01 Fujino Kokoha.
- `zenza_intro`: guest lines below the 0.60 bank cutoff stay unsure even when the top guest agrees with v01 (0:00:12.25, 0:00:18.97, 0:00:23.37).
- The unsure lines (323) and the 25 overlap flags are the quickest places to check speakers.
- This show is not in the voice bank, because it has not been reviewed.
