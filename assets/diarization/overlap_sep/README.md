# On-demand overlap splitter (Diarizer)

Repo copy of `/home/box/shared/diarizer/overlap_sep/`. The only change is the default voice bank: this copy reads the committed bank first.

MossFormer2_SS_16K (2-speaker blind separation, 16 kHz) → WeSpeaker ResNet293-LM ID per stream against the voice bank → optional faster-whisper large-v3 (JA) on raw + both streams.

## One command
```
assets/diarization/overlap_sep/run_split.sh \
  --wav <show>/source/<show>.wav \
  --tsv <show>/diarization/possible_overlaps_v01.tsv   # or: --start 0:33:22.0 --end 0:33:28.0
  --roster <show>/diarization/roster.json              # or "Name A,Name B,..." (canonical bank names)
  --out-dir <scratch dir> --whisper --make-mp3
```
run_split.sh runs at nice 15 and picks the venvs itself (separation: `/workspace/work/_research/overlap_sep/.venv_sep`; embedding + Whisper: `/workspace/work/diarization_lab/.venv_fbank`; override with OVS_VENV_SEP / OVS_VENV_SCORE, threads with OVS_THREADS=4).
Other flags: `--bank-index` (default: the committed bank index, `assets/diarization/bank/index.json`), `--exclude` bank file ids (blind tests), `--pad` s, `--cos`/`--margin` (default 0.40/0.05).

Outputs in --out-dir: `clips/rNN.wav`, `streams/rNN_s1|s2.wav`, `results.tsv/json` (raw/s1/s2: spk, cos, runner-up, margin, rms, ja), `mp3/rNN.mp3` (Original → 0.6 s silence → Stream 1 → Stream 2). Inputs are only read.

## Validated rules (70-flag benchmark, 250322/261031H/261031K4, blind)
- **On demand, on human-confirmed overlaps only.** NO-GO for blind auto-tagging `second_voice` on raw `possible_overlaps.tsv` (4/6 = 67% at 0.45/0.08; solo lines hallucinate a 2nd voice) and NO-GO for filtering out false-positive flags (67% P, 19% R). Keep `second_voice = ?` unless a human confirms.
- On confirmed overlaps, speaker ID per stream: 100% precision at **cos ≥ 0.40, margin ≥ 0.05** (5/5 at 0.35/0.05 on 250322).
- Whisper large-v3 on separated streams recovered dropped 2nd-speaker JA words in **5/6** clips, **0 hallucinations**. Use as a suggestion for the reviewer, never auto-insert.
- Failure modes: on solo lines the one voice is split across both streams (same speaker twice / low cos); quiet interjections collapse onto the louder member in both streams.
- Cost (CPU): ~17 s/clip separation + ~14 s/clip Whisper (3 decodes). ~25 flags ≈ 12–15 min.
- Speaker embeddings always on raw (non-dns64) audio.
