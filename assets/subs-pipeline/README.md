# subs-pipeline — shared JA→EN idol-show ASS toolkit

One CLI for the whole job, so a new show is "configure, run, review" instead of copying and editing
per-show scripts. Used by the `japanese-audio-to-english-subs` skill. Durable home:
`assets/subs-pipeline/` (not inside any show workdir). Old per-show scripts are left untouched.

```bash
export PATH="$PWD/assets/subs-pipeline/bin:$PATH"        # from a checkout of this repo, or the live bin
cd work/<slug>                                            # every command takes --workdir (default .)
subs --help ; subs <command> --help
```

## Show config: `<workdir>/subs.json`
Created by `subs init <workdir> --title "<exact title>"` from `templates/subs.json`.

| key | meaning |
|---|---|
| `title` | exact root filename and `[Script Info] Title` |
| `dur` | show length (s); `subs prep` fills it |
| `audio` | 16 kHz mono wav (default `original.wav`) |
| `segments` | talk windows `[[name,start,end],...]` on the original timeline, inline or a file (default `segments_def.json`) |
| `silence` | whole-show silence JSON (default `silence_full.json`) |
| `allow_gaps` | documented non-speech gaps; `allow_gaps_<ver>.json` wins for that version |
| `glossary` | repo glossary (locked/reject win) |
| `max_dur` | optional check_cues max cue duration (user-timed cues can run long) |
| `stock_ok_regex` | optional EN stock phrases allowed beside crowd cues (`ritual_ok`) |
| `repo_path`, `cast`, `stage_template` | bookkeeping for delivery / finder |

Outputs go to the workdir unless `--out DIR` is given (use that for dry runs and smoke tests).

## Commands (in pipeline order)

| command | pass | what it does |
|---|---|---|
| `subs vmcheck` | before any heavy job | RAM/GPU + heavy processes with cwd; exit 1 = busy → pause, never downgrade |
| `subs init` | setup | write `subs.json` |
| `subs prep [--src FILE]` | A | 16 kHz wav + sha, `silence_full.json`, segment cuts + `meta.json` |
| `subs asr [seg..]` | B | large-v3 (fixed; no model flag), word timestamps, VAD on, resumable 120 s chunks; prints `DONE <seg>` |
| `subs post-asr [seg..]` | C/D prep | segment silence → `cleanup_ja.py` → `build_cues_from_asr.py` → `find_gaps.py` → `ja_lists/<seg>.txt` |
| `subs crops a-b ...` | D / evidence | tight VAD-off large-v3 crops at T0.0 + T0.4, resumable JSON |
| `subs rescan --ver V` | D (TRIAL) | missed-line rescan: <3 s gaps + holes inside ballooned cues → T0 screen → candidates + T0.4 confirm |
| `subs hints --cues --hints -o` | speakers | Diarizer hints by the standing rules + pronoun-pass list |
| `subs build V` | E/F | `en_maps/*.tsv` + `edits.json` + `inserts.tsv` → `stitched_V.json`, `versions/V_pre_onset.ass` |
| `subs remap SEG` / `subs patch-en TSV` | E | keep EN when a segment is re-ASR'd / patch EN rows by `seg:idx` |
| `subs apply-review --base B --review JSONL [--resolve R] --ver V` | review | review-app export → `versions/V_pre_onset.ass` (user times kept) |
| `subs gate V [--earlystart] [--promote]` | G | onset fix + onset gate + cue re-sync + check_cues; exit 0 only on PASS and LEAD 0; `--promote` copies to `<title>.ass` |
| `subs earlystart --ver V` | G (TRIAL) | early-start flags F1/F4b, review-only |

Heavy commands (`asr`, `crops`, `rescan`) run `vmcheck` first and refuse when busy (`--force` only if the load is your own).
Run them as a background helper / `block_until_ms: 0` (no `nohup`/`&`).

QC scripts are not copied: `check_cues.py`, `onset_gate.py`, `write_ass.py`, `cleanup_ja.py`,
`build_cues_from_asr.py`, `find_gaps.py`, `voicing.py` are taken from `$SUBS_SCRIPTS`, else `/workspace/scripts/`
(live), else the repo mirror `assets/scripts/`.

## Review-app export → new version
`review_decisions.jsonl` ops: `set_speaker` (name/guest/off_cast), `set_text`, `retime` (+layer/margin_v),
`insert`, `delete`, `merge` (absorbed cue dropped), `split` (parts), `note`. The header's `ass_sha256` must
match the base ASS. Inserts/splits that only carry timing, WIP text, typos and pronoun-pass fixes go in a
**resolve file** (`review/<ver>_resolve.json`, list, applied in order):

```json
[{"at": "0:19:53.12", "ja": "ありがとう", "why": "T0/T0.4 crop + user ear"},
 {"at": "1:01:52.52", "text": "It doesn't have to be here —", "ja": "ここじゃなくても", "stack": true, "why": "..."},
 {"cue_id": ["insert:1:33:37.74"], "ja": "呉優菜生誕祭 2025.03.20", "seg": "encore_movie_caption", "why": "OCR"},
 {"cue_id_endswith": "1:34:00.01", "text": "...", "why_append": " | glossary fix"}]
```
Matchers: `at` (start ±15 ms), `cue_id` (one or a list), `cue_id_endswith`; `multi: true` allows >1 match.
Fields: `text`, `ja`, `seg`, `layer`, `margin_v`, `overlap_ok`, `stack` (= layer 1, MarginV 105, overlap_ok).
Any overlap between user-timed cues left unlayered is auto-stacked (disable with `--no-auto-stack`).
Export refuses while WIP/empty lines remain.

## Smoke test (2026-12-07, 250320 Kure Yuna birthday)
`subs apply-review --base v03` from that show's review-app export, then `subs gate v04`, reproduced
`v04_pre_onset.ass`, `v04.ass`, `v04_cues.json`, `stitched_v04.json` and the onset/check_cues logs
byte-for-byte (auto-stack added nothing). `subs gate v06` re-gated v06 byte-for-byte. `subs build v01_pre_diar`
reproduced the v01 ASS byte-for-byte (cue JSON differs only by 5 extra `ritual_ok` flags from the show regex).
`subs earlystart --ver v03` reproduced the 18 graded flags.

This repo publishes the skill write-ups, `LESSONS.md`, this README, and `bin/subs`. The runnable Python
package (`subspipe/`) is the live toolset and is not mirrored here yet; `bin/subs` needs that package
on `PYTHONPATH` to run.

## Not in the toolkit (on purpose)
- Voice bank / repo index candidates: Diarizer owns them (`assets/diarization/scripts/bank_add.py`, `score_review.py`).
- Talk-segment finder: separate skill (`idol-show-talk-segment-finder`), outputs `segments_def.json`.
- Commit/push: manual, only after the user's go + Loremaster "synced" + Diarizer's last word.

See `LESSONS.md` for the why behind each rule.
