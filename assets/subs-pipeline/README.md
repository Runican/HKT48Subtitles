# subs-pipeline — shared JA→EN idol-show ASS toolkit

One CLI for the whole job, so a new show is "configure, run, review" instead of copying and editing
per-show scripts. Used by the `japanese-audio-to-english-subs` skill. Durable home:
`/home/box/shared/subs-pipeline/` (not inside any show workdir). Old per-show scripts are left untouched.

```bash
export PATH=/home/box/shared/subs-pipeline/bin:$PATH     # or call bin/subs by full path
cd /workspace/work/<slug>                                # every command takes --workdir (default .)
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
| `subs rescan --ver V [--no-filter]` | D (TRIAL) | missed-line rescan: <3 s gaps + holes inside ballooned cues → T0 screen → filtered candidates + T0.4 confirm |
| `subs endscan [--investigate] [--from T] [--to T] [--cues versions/V_cues.json]` | D (TRIAL) | end-greeting screener: faster-whisper **base** (filter only, CPU int8, 20 s chunks, VAD off) over the end span (finder `end_greetings`/`sendoff` start → audio end) → `logs/endscan_hits.tsv` (+ `endscan_segments.tsv`, resumable `endscan_screen.json`). A screener segment is deviant when what is left after removing ありがとう/thanks/fillers has ≥ 4 JA chars or ≥ 2 Latin words. `--investigate` = `vmcheck`, then large-v3 VAD-off crops (T0.0 + T0.4, ≤ 20 s windows) on the padded hits → `logs/endscan_candidates.json` (nothing inserted). Screener text never becomes cue text |
| `subs ja-cues V` | D / Diarizer | stitch `cues_ja` + `edits.json` + `inserts.tsv` → `versions/V_cues.json` (no EN, no ASS; keeps crop times) |
| `subs hints --cues --hints -o [--pronoun-out TSV]` | speakers | Diarizer hints by the standing rules + full pronoun-pass list + filtered pronoun audit |
| `subs thankyou-audit [--ver V] [--cues FILE]` | D / review | report-only intro thank-you timing and missing thank-you flags |
| `subs glossary-view [--seg SEG] [--ver V]` | D / E | compact glossary for this show's cast and cue text (read-only) |
| `subs cues-diff BEFORE AFTER [--tol S]` | before remap | compare cue count, timings and JA; `ZERO_DIFF` means no Diarizer remap is needed |
| `subs build V` | E/F | `en_maps/*.tsv` + `edits.json` + `inserts.tsv` → `stitched_V.json`, `versions/V_pre_onset.ass` |
| `subs remap SEG` / `subs patch-en TSV` | E | keep EN when a segment is re-ASR'd / patch EN rows by `seg:idx` |
| `subs apply-review --base B --review JSONL [--resolve R] --ver V` | review | review-app export → `versions/V_pre_onset.ass` (user times kept) |
| `subs thankyou-fix V [--all-thankyou] [--dry-run]` | G helper | dns64 speech denoiser + Silero VAD (`C_gated_0.5`) on applause-pinned Thank-you/ありがとう `onset_gate` STUBs; moves gated onsets forward (≥+0.5 s when original span <20% denoised speech, scanning up to +6.5 s) and logs `MOVED` / `FLAG_ZERO_SPEECH` to `logs/thankyou_fix_V.tsv` |
| `subs gate V [--thankyou-fix\|--no-thankyou-fix] [--earlystart] [--promote]` | G | onset fix + auto `thankyou-fix` (pre-review builds only) + onset gate + cue re-sync + check_cues; exit 0 only on PASS and LEAD 0; `--promote` copies to `<title>.ass` |
| `subs earlystart --ver V` | G (TRIAL) | early-start flags F1/F4b, review-only |

## Compact review helpers

- **`subs thankyou-audit`** reads intro cues from `<workdir>/cues_ja.json`, else `segments/intro/cues_ja.json` (falls back to the latest version if neither exists). `--ver V` or `--cues FILE` selects another cue list; `--seg SEG` audits another segment (e.g. `zenza_intro`). `CHEER_PINNED` = a thank-you after a catchphrase/self-introduction/crowd call with ≥ `--gap` s (default 1.2) before the next line and no closer to that line than to the preceding one. `MISSING_TY` = an intro beat followed by a gap ≥ `--missing-gap` s (default 1.0) without a thank-you. Prints a summary and only flagged lines; writes nothing. `thankyou-fix` remains a separate timing-only command.
- **`subs rescan`** filters candidates by default before the T0.4 confirmation crops: ultra-low energy (silence map + audio RMS; default every 100 ms frame below −50 dBFS, see `--silence-db`), duplicates of immediately adjacent cues or overlapping candidates, and pure crowd cheers, applause, interjection loops and thank-you cheer bleed. Prints one `filtered: kept X / Y (...)` line and saves dropped rows to `logs/rescan_<ver>_filtered.tsv`. `--no-filter` (alias `--raw`) disables filtering. `--cached-only` reuses existing crops and fails if any are missing, without running ASR.
- **`subs hints`** keeps its cue JSON, decisions TSV and full `logs/hints_<tag>_pronoun_pass.tsv`, and also writes `logs/hints_<tag>_pronoun_audit.tsv` (or `--pronoun-out TSV`). Read this filtered list: changed-speaker lines with Japanese pronouns or ambiguous dropped subjects, excluding pure greetings, cheers and backchannels. It also works on untranslated JA. Stdout shows counts and the path. `--pronoun-only --cues FILE` writes only this audit from existing `speaker_changed_from` fields without applying hints.
- **`subs glossary-view`** prints one TSV line per glossary entry for the show's cast or matched in the show/segment text, preserving `LOCKED`, reject and avoid values. Defaults to the latest `versions/vNN_cues.json`, else the JA cues. `--matched-only` omits cast entries absent from the selected text; `--no-notes` omits notes; `--glossary FILE` overrides the glossary.
- **`subs cues-diff BEFORE AFTER`** compares cue count, start/end (default tolerance 0.01 s) and JA text, ignoring whitespace and punctuation differences. English and speaker changes are ignored. Exit 0 prints `ZERO_DIFF`; exit 1 prints a compact diff (`--limit N`, default 20, `0` = all); exit 2 = input error. Skip a redundant post-translation Diarizer remap only on `ZERO_DIFF`.

Heavy commands (`asr`, `crops`, `rescan`, `endscan --investigate`) run `vmcheck` first and refuse when busy (`--force` only if the load is your own).
Run them as a background helper / `block_until_ms: 0` (no `nohup`/`&`).

QC scripts are not copied: `check_cues.py`, `onset_gate.py`, `write_ass.py`, `cleanup_ja.py`,
`build_cues_from_asr.py`, `find_gaps.py`, `voicing.py` are taken from `$SUBS_SCRIPTS`, else `/workspace/scripts/`
(live), else the repo mirror `assets/scripts/`.

`subs gate` runs `thankyou-fix` automatically on pre-review first builds (right after `onset_gate --fix` and before the final `onset_gate` + `check_cues` pass) when the show wav exists. It skips automatically on `apply-review` builds (detected via `stitched_V.json` `source="apply-review"`, `build/V/apply_log.json`, or user-review cue fields), on re-gates without a `<ver>_pre_onset.ass`, or when the wav is missing — override with `--thankyou-fix` / `--no-thankyou-fix`.

`subs gate` prints a WARNING (never a FAIL) when the finder marked a tail `end_greetings`/`sendoff` span `translate: false` and there is no `logs/endscan_hits.tsv` → run `subs endscan`.
The screener's `base` model lives in `/workspace/models/hf` (downloaded 2026-12-10, 145 MB, next to large-v3); set `HF_HUB_CACHE=/workspace/models/hf` so faster-whisper finds it there. Without that variable it looks in `~/.cache/huggingface` and downloads it again.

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
`subs apply-review --base v03 --review diarization/user_review_v03_20261206/review_decisions.jsonl
--resolve review/v04_resolve.json --ver v04 --out /workspace/work/subs-pipeline-smoke/250320` then
`subs gate v04 --allow-gaps allow_gaps_v04.json --out ...` reproduced `v04_pre_onset.ass`, `v04.ass`,
`v04_cues.json`, `stitched_v04.json`, `onset_v04_fix.json`, `onset_gate_v04.txt` and `check_cues_v04.txt`
byte-for-byte (auto-stack added nothing). `subs gate v06` re-gated v06 byte-for-byte. `subs build v01_pre_diar`
reproduced the v01 ASS byte-for-byte (cue JSON differs only by 5 extra `ritual_ok` flags from the show regex).
`subs earlystart --ver v03` reproduced the 18 graded flags.

## Not in the toolkit (on purpose)
- Voice bank / repo index candidates: Diarizer owns them (`assets/diarization/scripts/bank_add.py`, `score_review.py`).
- Talk-segment finder: separate skill (`idol-show-talk-segment-finder`), outputs `segments_def.json`.
- Commit/push: manual, only after the user's go + Loremaster "synced" + Diarizer's last word.

See `LESSONS.md` for the why behind each rule.
