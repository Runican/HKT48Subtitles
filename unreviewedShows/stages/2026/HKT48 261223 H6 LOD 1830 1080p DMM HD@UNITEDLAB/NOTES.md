# HKT48 261223 H6 Mokugekisha — Working Notes

- **Title:** `HKT48 261223 H6 LOD 1830 1080p DMM HD@UNITEDLAB`
- **Audio:** `source/261223.wav` (16 kHz mono pcm_s16le, 7891.50 s / 2:11:31.50, sha256 `3d162e0a9ce0d83d0338bedf6747b2a7d8e1f6a2898e7480f1a08dbbd2908230`)
- **United Labs audio notes:** Clean recording (peak -0.02 dB, 0% clipping, only one 0.39 s flat run at 2:08:56.14 at the backstage outro cut). Very sharp low-band rolloff (40–250 Hz near 0) during normal talk segments, while Toyonaga Aki's graduation announcement (1:59–2:04) is quieter (~-40 dB) with higher low-band energy (~0.60). Raw `faster-whisper large-v3` handled all segments cleanly; no `htdemucs` or `Qwen3-ASR` fallback was needed.
- **Segments (blind template + energy + 35 base probes):**
  - `zenza_intro` (0:00:12–0:00:42) — Zenza Girls (Yamakawa Maria, Tsurukawa Nacchi)
  - `intro` (0:22:18–0:43:10) — post-M04 welcome, photo, 16-member intros, unit intro
  - `mc2` (1:04:05–1:08:10) — post-unit MC
  - `mc3` (1:19:45–1:30:48) — MC3 (two halves + Inochi no Imi intro)
  - `mc4` (1:50:48–1:55:25) — post-encore MC + Pioneer intro + Team H ikuzo
  - `grad_announce` (1:58:45–2:05:45) — post-Pioneer close, sendoff notice, Toyonaga Aki graduation announcement, member response, final bow
  - `post_sendoff` (2:08:13–2:08:58) — Toyonaga Aki solo parting words after sendoff
  - `outro` (2:08:58–2:11:31.5) — LOD backstage comment
  - Skipped: `encore_call` (1:36:02–1:42:54, pure crowd chant), `end_greetings` (2:05:45–2:08:13, screened with `subs endscan --investigate`, 2 deviant lines inserted: 2:06:14.94 Mei-mei congrats and 2:07:49.84).
- **Pass D:** 10 dropout crops + 3 spot crops + `endscan --investigate`. 15 inserts, 1 edit (`intro:400` Ishikawa Amiyu self-intro), 3 Whisper hallucinations dropped (`intro:315`, `mc2:87`, `grad_announce:67`).
- **v01:** Built & gated PASS (`check_cues rc=0`, `LEAD=0`, 964 cues, sha256 `d8aeb8bb546d6a8a3b676322c42ea186642b3bf8715e3544efeef0ea24058f56`). Speakers are **provisional** (self-identified intro blocks & solo speeches tagged; group MC banter tagged `Member` pending Diarizer hints).
- **JA handoff for Diarizer:** `versions/v01_pre_diar_cues.json` (969 cues, sha256 `4c9530ac198158cdcbd8e3e06451d2e2d9e38de3c9244b12716d6c55906fbfb2`) and `versions/v01_cues.json` (964 cues, sha256 `417c37aecbba56c9c8f09cf4fc039b2afbd9fcad595d88317fdeb2c5da84bab3`).
- **v02 (2026-12-24):** Diarizer v01 remap hints applied with `subs hints` (tag v02). Unsure top-1 recovered from pre-diar `diarization/speaker_hints_full.tsv` via the remap's best-IoU mapping (verified: margin/runner_up/hint/score identical on all 955 mapped rows) → `diarization/speaker_hints_v01_with_top_candidate.tsv`. Skip list: `hints_v02_skip.json` (4 Crowd medium rows, Crowd echo 0:38:44.33, 6 of the 7 named-vs-hint disagreements kept on content). 273 speaker changes (272 Member→named, 1 Fujino Kokoha→Shibui Mina at 1:07:35.82); 121 remain Member. Pronoun pass: 150 lines checked, no EN change needed. v02.ass = v01.ass with only Name fields changed; gate PASS (LEAD 0), no timing moved; promoted to root ASS. sha256 v02.ass `8853c5b4d2b730fff1565e0e60d1aa74d8b3f19e9e59c601d3b0e02278ef2b13`.
