# Fixed HKT speaker-hint remap (`remap.py`)

## Purpose

After Pass D, Subtitleist sends newer subtitle versions (`v01`, `v02`, ...). A remap carries the
previous speaker hints onto the new cues and re-scores only the cues whose audio window changed.
Until now each remap was a hand-adapted copy of a per-show script. This command does the same job
with fixed rules, so a remap is one call and the review is a short summary.

It writes suggestion tables only. It never writes ASS, never changes the voice bank, and never
touches the HKT48Subtitles repo or any existing show file.

## Usage

```
PY=/workspace/work/.venv_diar/bin/python
T=/home/box/shared/diarizer/tools/remap/remap.py

$PY $T --show /workspace/work/<show> --to v02                 # base = latest earlier signed-off hints
$PY $T --show /workspace/work/<show> --to v01 --from passd
$PY $T --show /workspace/work/<show> --to v02 --dry-run       # plan only, writes nothing
$PY $T --show /workspace/work/<show> --to v02 --out /workspace/work/diarizer_remap_regress/<case>
```

| Option | Meaning |
|---|---|
| `--show` | show workdir |
| `--to` | target version, e.g. `v02` |
| `--from` | `passd`, `v01`, ... Default: the latest earlier `speaker_hints_vN.tsv`, else Pass D `speaker_hints.tsv` |
| `--out` | output dir. Default `<show>/diarization` |
| `--audio` | `auto` (default) or a 16 kHz mono whole-show WAV |
| `--audio-dir` | folder of slice WAVs with offsets (see Audio) |
| `--dry-run` | diff, planned actions and audio needs; writes nothing |
| `--force` | overwrite existing outputs (otherwise exit 2) |
| `--overlap-rescore` | `auto` (default) or `never` |
| `--replay-embeddings` | regression only: JSON of saved embeddings used instead of audio |

Exit codes: 0 ok; 2 outputs exist; 3 audio missing (ranges printed); 4 input hash changed during the run; other errors print `STOP: ...`.

## Inputs (read-only)

- `<show>/versions/<to>.ass` and `<to>_cues.json`. They must agree on count, times, speaker and text, or the run stops.
- `<show>/segments_def.json`.
- Base hints: `diarization/speaker_hints_vN.tsv` or `diarization/speaker_hints.tsv`, plus the base version's cues.
- Pass D state: `make_hints_config.json` (cast, guests, `guest_windows`), `centroids.npz`/`centroids.json`
  (rebuilt from seeds and the committed bank if missing, then checked by re-scoring Pass D rows),
  `speaker_hints.json`, `cache/show_emb.json`, `overlap_flags.tsv`, the previous `possible_overlaps*.tsv`.
- Voice bank: `/home/box/shared/repos/HKT48Subtitles/assets/diarization/bank/`.
- Helpers: repo `assets/diarization/scripts/diar_common.py` (imported, not copied). Model: WeSpeaker
  ResNet293-LM ONNX in `/workspace/work/diarization_lab/.cache_models/wespeaker/`, loaded only if a cue needs re-embedding.

SHA-256 of inputs, Pass D files, bank files and `diar_common.py` are written at start and end
(`remap_<to>_work/hashes_start.json`, `hashes_end.json`). A mismatch aborts.

## Outputs

In `--out` (default `<show>/diarization/`):

- `speaker_hints_<to>.tsv`: 11 columns `start, end, segment, current_tag, ja_text, hint_name, confidence, top_cos, margin, runner_up, top_candidate`.
- `speaker_hints_review_fullname_<to>.tsv`: byte-identical copy.
- `possible_overlaps_<to>.tsv`: the 250320 18-column layout.
- `speaker_notes_<to>.md`: method, diff, promotions/demotions/flips, disagreements, changed cues, guest cues, overlaps, per-segment counts, hashes.
- `remap_<to>_work/`: `remap_<to>_detail.json` (every cue: kind, action, gate, previous rows), `summary.json`,
  `reembed_<to>.json` (new embeddings, if any), `overlap_check_<to>.json` (if flags were rescored), hash manifests, `remap_<to>.log`.

stdout is a short summary (about 15–20 lines): diff counts, carried/re-embedded counts, tiers, disagreements,
promotions, demotions, flips, overlap changes and weak flags, guest cues, segment relabels, audio source,
hash status, output hashes, and a final verdict. The verdict and its reasons are also in `summary.json` as
`needs_diarizer` and `needs_diarizer_reasons`. Everything else is in the files.

## Rules encoded

- Alignment is by time and Japanese text (cue ids are renumbered): monotonic DP with 1:1 matches, N:1 merges,
  1:N re-splits, deletions and insertions. A merge needs every old part to overlap the new cue; a re-split needs
  the union to overlap well, each part to lie mostly inside the old cue, and similar text. Otherwise the cues are
  treated as removed plus added.
- Unchanged window, text-only, tag-only, and segment relabel within the same candidate pool: carry hint and scores.
- Reading-time end extension of a previously medium cue: carry the old speech-window scores. A previously unsure
  end-extended cue is re-embedded (promotion gate).
- Start-shifted, end-shortened, added, merged, re-split cues, and cues whose candidate pool changed (segment moved
  into or out of a guest window): re-embed from raw audio, never denoised, against the same show centroids.
  Merged cues use the full new window.
- Previously unsure cues whose window did not change are carried, not re-embedded.
- Gates: previously medium re-embedded cues need cos >= 0.40, margin >= 0.05, duration >= 0.7 s. Previously unsure,
  added, and merged cues whose parts were not all medium for the same speaker need 0.50 / 0.10 / 0.7 s.
  In guest segments (`guest_windows` from the config) guests are candidates and medium also needs cos >= 0.60.
  Elsewhere guest scores are only a diagnostic in the notes. No `high` tier.
- Crowd, Fan, All, Multiple and pure JA cheers (same cheer dictionary as the latest runs) are always unsure.
- `hint_name` reflects the voice only; `current_tag` is the new version's speaker.
- `top_candidate` is blank only when the cue is too short to embed. If the base has 10 columns (older shows),
  it is filled from Pass D `speaker_hints.json` or earlier
  remap detail files with the same window, else the carried medium hint, else blank. The notes say which.
- Overlaps: existing flags are moved to the new cue times and text, never reselected. `main_speaker` is the new tag,
  `main_confidence` the hint confidence, `second_voice` is `?`, `change_time` is inside the cue. A flag whose cue
  window changed is rescored with the localized E17 method of the 261228/261229 remaps and marked weak if it drops
  out of the top 25. This runs `overlap_rescore.py` with `/workspace/work/.venv_osd/bin/python` (pyannote).
  If that is unavailable, or `--overlap-rescore never`, the old rank values are kept and the notes say so.

## Audio

`--audio auto` uses `<show>/original.wav` if present, otherwise `<show>/segments/<seg>/original.wav` placed by
`meta.json` `offset_sec` (or `segments_def.json`). Segment and slice sources are checked by re-embedding up to 12
carried Pass D cues and comparing with `cache/show_emb.json` (expected cosine about 1.0; the notes record the minimum).

If some window that needs re-embedding is not covered, the command stops with exit 3 and prints the show-time ranges.
Ask Stage Manager for slices: give the show's exact filename (or date and stage), the listed ranges (start and
duration in seconds), and a workdir. Put the returned WAVs in one folder with a `manifest.json` listing
`{"file": ..., "start": <seconds>}` (or start times in the file names) and rerun with `--audio-dir <folder>`.

A relabel-only remap (no window changed) never opens audio and never loads the model; it takes under a second.

## Failure modes

- `<to>_cues.json` and `<to>.ass` disagree: stop before any work.
- Outputs already exist: stop (exit 2) unless `--force`, or use `--out`.
- Audio missing for changed windows: exit 3 with ranges.
- Base cues file re-saved after sign-off: a warning lists the cues whose tags differ; the signed-off base hints win.
- Centroids missing and not rebuildable, or centroids that do not reproduce Pass D rows: stop or warn in the notes.
- Alignment ambiguity: added and removed cues within 10 s of each other, with no exactly preserved cue between them, produce a warning; check `remap_<to>_detail.json` kinds.
- pyannote/`.venv_osd` missing: overlap ranks of retimed flags are not rescored (noted).

## What still needs judgement

- Medium hints that disagree with the new tag.
- Promotions, demotions and flips between speakers.
- Overlap flags that were retimed or became weak.
- Guest-segment and guest-tag cues (zenza guests, guests named outside zenza) that were added, re-embedded, retagged or text-changed, or whose hint changed.
- Warnings about the base cues file, centroids, alignment or overlaps, and skipped overlap rescoring.

## Who runs it

Approved by the user on 2027-01-01: Subtitleist runs this command itself after each new version that passed the
gate, and reads the last stdout line.

- `NEEDS DIARIZER: no`: Subtitleist uses the outputs directly. Diarizer does not need a message.
- `NEEDS DIARIZER: yes: ...`: Subtitleist sends Diarizer the show, the version, and the summary (or the path of
  `remap_<to>_work/summary.json`).
- `NEEDS AUDIO: ...`: Subtitleist asks Stage Manager for the listed slices and reruns with `--audio-dir`.

A changed guest cue does not need Diarizer when only its tag and/or Japanese text changed, its window and hint are unchanged, and its tag equals its non-blank top_candidate and was not moved away from a guest.
A base-cues warning about tags is only an info note when every differing base-cues tag equals that cue's non-blank top_candidate; base-cues count and timing mismatches still need Diarizer.

Paths are box-specific (/workspace/work venvs and model), so this runs only on the shared box.

## Regression

```
/workspace/work/.venv_diar/bin/python /home/box/shared/diarizer/tools/remap/tests/regression.py [--cases 261228_v02,261229_v01]
```

Reruns the finished remaps into `/workspace/work/diarizer_remap_regress/<case>/`, compares hints and overlaps with
the delivered files, labels known differences, checks that show folders are unchanged, and writes
`regression_report.json`. It exits non-zero on any unexplained difference.
