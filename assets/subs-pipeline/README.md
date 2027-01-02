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
| `subs find-segments [--template T] [--quiet-fallback auto\|on\|off] [--cue-refine auto\|on\|off] [--grade KEY] [--write]` | before A | blind talk-segment finder: stage template + 0.5 s RMS/low-band energy + short webrtcvad + sparse faster-whisper **base** probes -> `segment_finder/candidates_vN.json`, `song_landmarks.json`; proposes `segments_def.json` (written only with `--write`) |
| `subs prep [--src FILE]` | A | 16 kHz wav + sha, `silence_full.json`, segment cuts + `meta.json` |
| `subs asr [seg..]` | B | large-v3 (fixed; no model flag), word timestamps, VAD on, resumable 120 s chunks; prints `DONE <seg>` |
| `subs post-asr [seg..]` | C/D prep | segment silence → `cleanup_ja.py` → `build_cues_from_asr.py` → `find_gaps.py` → `ja_lists/<seg>.txt` |
| `subs init-allow-gaps [--check --ver V]` | before gate | generate `allow_gaps.json` for non-talk intervals outside the talk map; preserve manual entries; optionally report unresolved speech holes |
| `subs recover [--ver V] [--cues FILE] [--plan-only]` | D | one checkpointed process: endscan → dropout crops → grouped rescan → endscan investigation → thankyou-audit; one large-v3 load |
| `subs crops a-b ... [--grouped] [--quiet]` | D / evidence | tight VAD-off large-v3 crops at T0.0 + T0.4, resumable JSON + JSONL checkpoint |
| `subs rescan --ver V [--no-filter] [--no-group]` | D (TRIAL) | missed-line rescan: <3 s gaps + holes inside ballooned cues → grouped T0 screen → filtered candidates + T0.4 confirm |
| `subs endscan [--investigate] [--from T] [--to T] [--cues versions/V_cues.json]` | D (TRIAL) | end-greeting screener: faster-whisper **base** (filter only, CPU int8, 20 s chunks, VAD off) over the end span (finder `end_greetings`/`sendoff` start → audio end) → `logs/endscan_hits.tsv` (+ `endscan_segments.tsv`, resumable `endscan_screen.json`). A screener segment is deviant when what is left after removing ありがとう/thanks/fillers has ≥ 4 JA chars or ≥ 2 Latin words. `--investigate` = `vmcheck`, then large-v3 VAD-off crops (T0.0 + T0.4, ≤ 20 s windows) on the padded hits → `logs/endscan_candidates.json` (nothing inserted). Screener text never becomes cue text |
| `subs review-pack --ver V [--batch 40]` | D / review | compact batches of unresolved recovery candidates; log automatic resolutions |
| `subs review-apply --ver V` | D / Diarizer | merge filled review decisions into pre-Diarizer Japanese cues |
| `subs ja-cues V` | D / Diarizer | stitch `cues_ja` + `edits.json` + `inserts.tsv` → `versions/V_cues.json` (no EN, no ASS; keeps crop times) |
| `subs hints --cues --hints -o [--pronoun-out TSV]` | speakers | Diarizer hints by the standing rules + full pronoun-pass list + filtered pronoun audit |
| `subs thankyou-audit [--ver V] [--cues FILE]` | D / review | report-only intro thank-you timing and missing thank-you flags |
| `subs thankyou-retime --ver V [--apply] [--remote REL]` | D / review | audio-evidence retime proposals for CHEER_PINNED intro thank-you cues (large-v3 crops); dry run unless `--apply` |
| `subs glossary-view [--seg SEG] [--ver V]` | D / E | compact glossary for this show's cast and cue text (read-only) |
| `subs cues-diff BEFORE AFTER [--tol S]` | before remap | compare cue count, timings and JA; `ZERO_DIFF` means no Diarizer remap is needed |
| `subs build V` | E/F | `en_maps/*.tsv` + `edits.json` + `inserts.tsv` → `stitched_V.json`, `versions/V_pre_onset.ass` |
| `subs remap SEG` / `subs patch-en TSV` | E | keep EN when a segment is re-ASR'd / patch EN rows by `seg:idx` |
| `subs apply-review --base B --review JSONL [--resolve R] --ver V` | review | review-app export → `versions/V_pre_onset.ass` (user times kept) |
| `subs thankyou-fix V [--all-thankyou] [--dry-run]` | G helper | dns64 speech denoiser + Silero VAD (`C_gated_0.5`) on applause-pinned Thank-you/ありがとう `onset_gate` STUBs; moves gated onsets forward (≥+0.5 s when original span <20% denoised speech, scanning up to +6.5 s) and logs `MOVED` / `FLAG_ZERO_SPEECH` to `logs/thankyou_fix_V.tsv` |
| `subs check-deps` | setup | import torch and denoiser through the toolkit wrapper and print their locations |
| `subs pregate --ver V` | before gate | read-only summary of gaps, repeated English and cue checks |
| `subs gate V [--thankyou-fix\|--no-thankyou-fix] [--earlystart] [--promote]` | G | onset fix + auto `thankyou-fix` (pre-review builds only) + onset gate + cue re-sync + check_cues; exit 0 only on PASS and LEAD 0; `--promote` copies to `<title>.ass` |
| `subs earlystart --ver V` | G (TRIAL) | early-start flags F1/F4b, review-only |
| `subs tl-pack --ver V [--seg SEG] [--batch 40]` | E | pre-translation cues -> compact per-segment translation batches + glossary slices in `tl/<ver>/` |
| `subs tl-apply --ver V [--force]` | E | validate filled `tl/<ver>/` batches -> `versions/<ver>_translated_cues.json` + `stitched_<ver>_translated.json` (+ `en_maps/*.tsv` + `edits.json` when they reproduce the cues) |
| `subs set --ver V (--at T \| --key K) [--speaker N] [--ja T] [--en T]` / `--file TSV` | after gate | small edits applied to `stitched_<ver>.json`, `versions/<ver>_cues.json`, `versions/<ver>.ass` and the identical root ASS; ASS BOM/line endings kept |
| `subs handoff passd\|lore\|publish\|remap-diarizer --ver V [-o FILE]` | handoffs | ready-to-send Markdown with paths, sha256s, counts, gate and cues-diff summary; prints only |
| `subs status` | any time | read-only one-screen summary of where the workdir is and the next step |
| `subs plan --workdir DIR [--phase NAME] [-o OUT] [--status]` | dispatch | fixed per-phase worker briefs: `1a`, `1b-pack`, `1b-verify-NN` (1-2 review batches each), `1b-apply`, `2`, `3`; `--status` prints the next phase |
| `subs diar-remap --ver V [--from passd]` | after gate | thin wrapper around Diarizer's `remap.py`; echoes its last line |

## Recovery checkpoints and pre-gate gaps

**Dependencies.** `bin/subs` checks whether torch and denoiser are available. If either is missing, it appends existing compatible dependency directories to `PYTHONPATH`: `/workspace/work/_research/thankyou_onset/pydeps`, then the matching Python version under `/home/box/shared/diarizer/overlap_sep/.venv_sep`, `/workspace/work/_research/overlap_sep/.venv_sep`, and other existing local torch environments. Existing toolkit packages keep priority. Nothing is installed or changed in the venv. Verify with `subs check-deps`.

**Stretched word gaps.** `subs post-asr` automatically splits ASR segments wherever the gap between consecutive word timestamps is at least 2.5 s (`subs post-asr --stretched-gap 3.0` changes the threshold). Longer clusters keep their own word timestamps. A cluster of 1–2 characters before a gap is removed from its early position and its text is joined to the following cluster, preserving words such as 福岡. Each gap is recorded in `logs/stretched_gaps.tsv` with absolute show times in seconds; rerunning selected segments replaces only their rows. `subs recover` (and `subs rescan`) merges these gaps and the vacated prefix windows into its existing grouped large-v3 rescan plan. Raw `asr.json` word timestamps are unchanged.

**Allowed gaps.** Run `subs init-allow-gaps --workdir DIR` after `subs post-asr`, and again if the talk map changes. It reads the talk map configured in `subs.json` (default `segments_def.json`) and `dur`, and writes the complement: opening, songs and other intervals between talk segments, and the tail. Rerunning is idempotent; generated entries are refreshed and manual entries are preserved. Generated entries never overlap a talk segment. `subs gate` creates this file if it is missing and refreshes generated entries, but prepare it before the first gate.

`check_cues` allows a speech hole only when one allowed interval contains the whole hole (0.5 s tolerance). Talk segments often include padded edges, so a hole across a song may extend into the adjacent talk segment. Before gating, run:

```bash
subs init-allow-gaps --workdir DIR --check --ver v01
subs init-allow-gaps --workdir DIR --approve verified_gaps.tsv --check --ver v01
```

`--check` lists unresolved holes as `BOUNDARY` or `INTRA-TALK`, with available crop evidence; `--cues FILE` selects another cue file. Recover any real speech. Only after re-ASR and voicing confirm that a hole is non-speech, add it to a TSV with columns `start`, `end`, `reason` (JSON list also accepted) and pass that file to `--approve`. Use `-o /tmp/test_allow_gaps.json` or `--dry-run` to leave the show's file untouched.

**Recovery.** Phase 1B should run one background command:

```bash
subs recover --workdir DIR --ver v01_raw
```

It uses `versions/<ver>_cues.json` if present, otherwise stitches the post-ASR Japanese cues with existing edits and inserts; `--cues` overrides this. It runs the end-greeting screen first, then tight T0.0 + T0.4 crops for dropouts (including talk-segment edges; empty crops are retried once with VAD on), grouped rescan including 3–8 s gaps, endscan investigation, and the report-only thank-you audit. All crop stages share one faster-whisper **large-v3** model. Nothing is inserted automatically.

Each completed crop window is appended to `crops/<name>.jsonl` before the atomic JSON snapshot is replaced. Rerun the same command after an interruption to reuse completed windows and stages. Stage state is in `logs/recover_<ver>.json`; detailed progress is in `logs/recover_<ver>.log`. Use `subs review-pack` below, or read `logs/recover_<ver>_candidates.tsv`, `logs/recover_<ver>_thankyou_audit.txt`, and the endscan reports. `--plan-only` writes a plan without ASR.

`subs rescan` groups nearby windows within the same talk segment into contiguous spans of at most 28 s (at most 12 s between windows), then maps word timestamps back to the original windows. Both screening and confirmation retain their existing filters and temperatures. Use `--no-group` for separate windows, `--include-long-gaps` to include all longer inter-cue gaps, and `--quiet` for less output. Existing JSON crop caches remain usable. `subs crops` keeps tight individual windows by default for evidence; `--grouped` enables grouping there too. To discard a crop cache completely, remove both its `.json` and `.jsonl` files.

## Compact review helpers

**Recovery review.** After `subs recover`, run `subs review-pack --workdir DIR --ver v01_raw --batch 40`. It logs automatic resolutions and reason codes in `review/auto_<ver>.tsv` and writes unresolved items to `review/pack_<ver>.tsv` and batches `review/pack_<ver>_01.tsv`, etc. In T0.4, `=` means the same text as T0.0, ignoring punctuation. Fill `review/decisions_<ver>_01.tsv`, etc. with **keep**, **drop**, **replace-text** (Japanese in `text`) or **retime** (`start` and/or `end`). Set `target` to an existing cue id (e.g. `c0012`, shown beside neighbouring cues) to edit that cue. Add a row for an existing cue id to edit another cue, or `new1` with `keep`, `text`, `start` and `end` for a line from a follow-up crop. For thank-you and stretched-gap flags, `keep` or `drop` leaves the existing cue unchanged unless `target` is set.

`subs review-apply --workdir DIR --ver v01_raw` reads all decision batches (or `--decisions FILE ...`), refuses incomplete decisions, and writes sorted, non-overlapping, non-empty cues to `versions/<ver>_pre_diar_cues.json` and the matching stitched file. A `_raw` suffix is removed, so `v01_raw` becomes `v01_pre_diar` (`--out-ver` overrides this).

**Pre-gate.** `subs pregate --workdir DIR --ver v01` runs the allow-gaps check, repeated-English check and `check_cues` without changing or promoting anything. It reads `stitched_<ver>.json` first, then `versions/<ver>_cues.json` or `versions/<ver>_translated_cues.json`; `--cues FILE` overrides this. For a verified real spoken repeat, set `"ritual_ok": true` on the listed cues, including the stitched file that the gate reads. Retranslate copy-forward lines; recover speech from holes or approve verified non-speech holes with `subs init-allow-gaps --approve`. The normal gate and all its checks remain unchanged.

- **`subs thankyou-audit`** reads intro cues from `<workdir>/cues_ja.json`, else `segments/intro/cues_ja.json` (falls back to the latest version if neither exists). `--ver V` or `--cues FILE` selects another cue list; `--seg SEG` audits another segment (e.g. `zenza_intro`). `CHEER_PINNED` = a thank-you after a catchphrase/self-introduction/crowd call with ≥ `--gap` s (default 1.2) before the next line and no closer to that line than to the preceding one. `MISSING_TY` = an intro beat followed by a gap ≥ `--missing-gap` s (default 1.0) without a thank-you. Prints a summary and only flagged lines; writes nothing. `thankyou-fix` remains a separate timing-only command.
- **`subs rescan`** filters candidates by default before the T0.4 confirmation crops: ultra-low energy (silence map + audio RMS; default every 100 ms frame below −50 dBFS, see `--silence-db`), duplicates of immediately adjacent cues or overlapping candidates, and pure crowd cheers, applause, interjection loops and thank-you cheer bleed. Prints one `filtered: kept X / Y (...)` line and saves dropped rows to `logs/rescan_<ver>_filtered.tsv`. `--no-filter` (alias `--raw`) disables filtering. `--cached-only` reuses existing crops and fails if any are missing, without running ASR.
- **`subs hints`** keeps its cue JSON, decisions TSV and full `logs/hints_<tag>_pronoun_pass.tsv`, and also writes `logs/hints_<tag>_pronoun_audit.tsv` (or `--pronoun-out TSV`). Read this filtered list: changed-speaker lines with Japanese pronouns or ambiguous dropped subjects, excluding pure greetings, cheers and backchannels. It also works on untranslated JA. Stdout shows counts and the path. `--pronoun-only --cues FILE` writes only this audit from existing `speaker_changed_from` fields without applying hints.
- **`subs glossary-view`** prints one TSV line per glossary entry for the show's cast or matched in the show/segment text, preserving `LOCKED`, reject and avoid values. Defaults to the latest `versions/vNN_cues.json`, else the JA cues. `--matched-only` omits cast entries absent from the selected text; `--no-notes` omits notes; `--glossary FILE` overrides the glossary.
- **`subs cues-diff BEFORE AFTER`** compares cue count, start/end (default tolerance 0.01 s) and JA text, ignoring whitespace and punctuation differences. English and speaker changes are ignored. Exit 0 prints `ZERO_DIFF`; exit 1 prints a compact diff (`--limit N`, default 20, `0` = all); exit 2 = input error. Skip a redundant post-translation Diarizer remap only on `ZERO_DIFF`.

Heavy commands (`asr`, `crops`, `rescan`, `recover`, `endscan --investigate`) run `vmcheck` first and refuse when busy (`--force` only if the load is your own).
Run them as a background helper / `block_until_ms: 0` (no `nohup`/`&`).

QC scripts are not copied: `check_cues.py`, `onset_gate.py`, `write_ass.py`, `cleanup_ja.py`,
`build_cues_from_asr.py`, `find_gaps.py`, `voicing.py` are taken from `$SUBS_SCRIPTS`, else `/workspace/scripts/`
(live), else the repo mirror `assets/scripts/`.

`subs gate` runs `thankyou-fix` automatically on pre-review first builds (right after `onset_gate --fix` and before the final `onset_gate` + `check_cues` pass) when the show wav exists. It skips automatically on `apply-review` builds (detected via `stitched_V.json` `source="apply-review"`, `build/V/apply_log.json`, or user-review cue fields), on re-gates without a `<ver>_pre_onset.ass`, or when the wav is missing — override with `--thankyou-fix` / `--no-thankyou-fix`.

`subs gate` prints a WARNING (never a FAIL) when the finder marked a tail `end_greetings`/`sendoff` span `translate: false` and there is no `logs/endscan_hits.tsv` → run `subs endscan`.
The screener's `base` model lives in `/workspace/models/hf` (downloaded 2026-12-10, 145 MB, next to large-v3); set `HF_HUB_CACHE=/workspace/models/hf` so faster-whisper finds it there. Without that variable it looks in `~/.cache/huggingface` and downloads it again.

## Intro thank-you retime: `subs thankyou-retime`

```bash
subs thankyou-retime --ver v01 [--remote "HKT Stages/2026/<file>.mp4"] [--workdir DIR]   # dry run
subs thankyou-retime --ver v01 --apply                                                   # apply MOVE proposals
```

For each `CHEER_PINNED` intro thank-you found by `thankyou-audit`'s own detection, a crop from the cheer end
(previous cue end) − 0.5 s to the next line's start + 0.5 s is transcribed with faster-whisper **large-v3**
(word timestamps, VAD off, temperatures 0.0 and 0.4; the `subs vmcheck` guard applies, never downgraded). If that crop
hears no ありがと, a second crop starting at the cue end is tried, because the loud cheer tail can hide a quiet
thank-you; a hit pinned to that crop's start (< 0.15 s) has no usable time and is ignored. A ありがと heard only
at temperature 0.4 counts only when 0.0 heard no ありがと at all (0.4 sometimes turns おめでとう cheers into ありがとう).

| action | evidence | applied by `--apply` |
|---|---|---|
| `MOVE` | one ありがと more than 0.4 s from the cue start: cue moved to the heard span − 0.05 s, at least 0.5 s long, ending ≥ 0.08 s before the next line | yes |
| `KEEP` | one ありがと within 0.4 s of the cue start | no change |
| `KEEP+INSERT` / `MOVE+INSERT` | two ありがと: the first stays/moves, a second cue is proposed | no (proposal only) |
| `DELETE` | no ありがと, and the next line itself starts with a thank-you (duplicate over cheers) | no (proposal only) |
| `EAR_CHECK` | no usable evidence: cue kept, check by ear | no |

Dry run prints the TSV and writes `logs/thankyou_retime_V.tsv`. `--apply` retimes only `MOVE` rows, writing
`stitched_V.json`, `versions/V_cues.json`, `versions/V.ass` and the root `<title>.ass` (only if byte-identical to the
version ASS) with the same consistency checks as `subs set`, and logs to `logs/set_edits.jsonl`.
Applied moves are marked in `versions/V_cues.json` (`thankyou_retimed`). Every re-gate carries those cues'
current start and end times into the rebuilt ASS after its automatic timing fixes, along with the current
speaker names, before the final onset report and cue checks. Moves recorded by the older retimer are also
recovered from `logs/set_edits.jsonl` when the stitched cue still holds the recorded move, including moves an
earlier re-gate reverted; the retimer can reapply such a move despite that specific disagreement.
Audio: `original.wav`, else `segments/<seg>/original.wav` with `meta.json` offsets, else remote crops from the user's PC
(`--remote REL` or `subs.json` `remote_media`, `audio-flac-slice`, cached in `crops/thankyou_retime_remote/`).
Other options: `--no-followup`, `--min-prob P`, `--gap` (CHEER_PINNED gap, default 1.2 as in thankyou-audit).
Runtime is about 1.5–2 min per show on CPU (4–6 flagged cues, two temperatures).

Evaluation (start within ±0.4 s of the user's review counts as correct): 261229 H6 v01 3/5 (the two misses proposed
the right direction but landed 0.6–1.0 s off the user's start; one of them is a two-thank-you proposal);
250305 H6 4/6, 250308 H6 1/4 (two EAR_CHECK), 250318 Himawarigumi 3/3. Treat the output as a proposal list.

```bash
python3 tests/test_thankyou_retime.py
```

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
- Talk-segment finder judgement calls: `subs find-segments` proposes the map; a person still confirms short in-song dips and the tail before cutting.
- Commit/push: manual, only after the user's go + Loremaster "synced" + Diarizer's last word.

See `LESSONS.md` for the why behind each rule.
## Translation batches, small edits, handoffs and status

**Translation I/O.** `subs tl-pack --workdir DIR --ver v01` reads the pre-translation cues: `phase2/<ver>_hinted_cues.json` or `versions/<ver>_hinted_cues.json` if present, otherwise `versions/<ver>_pre_diar_cues.json` with the Pass D hints (`diarization/speaker_hints.tsv`, or `--hints FILE`) applied by the `subs hints` rules into `tl/<ver>_hinted_cues.json`. `--cues FILE` overrides this. It writes `tl/<ver>/<seg>_<nn>.tsv`, one segment at a time, split into balanced batches of at most `--batch` lines (default 40), with columns `key` (cue_id), `start`, `speaker`, `ja`, `prev_ja` (previous line's Japanese), `en`, `note`. Each batch gets `tl/<ver>/<seg>_<nn>_glossary.tsv`, the glossary-view entries matched in that batch's text. `tl/<ver>/manifest.json` records the source file and its sha256. `--seg SEG` packs only those segments (repeatable) and keeps the other batches in the manifest.

Fill `en`. To change a speaker, write `speaker=<Full Name>` in `note`; to correct the Japanese, write `ja=<corrected Japanese>` (separate several notes with `;`). To leave a line unsubtitled on purpose (pure chant, repetitive greeting round), write `SKIP:<reason>` in `en`.

`subs tl-apply --workdir DIR --ver v01` refuses (exit 1, nothing written) when a batch is missing, keys or row counts differ from the manifest, an EN is blank without `SKIP:<reason>`, a note speaker is not in the cast (+ Member/Crowd/Unknown), an EN is a placeholder, the source cues changed since packing, or an EN contains a glossary reject/avoid form (same JA-anchored check as `check_cues`). Locked glossary terms missing from the EN are listed as warnings only, because spoken name forms and partial catchphrases legitimately differ. It writes `versions/<ver>_translated_cues.json` and `stitched_<ver>_translated.json` (the Phase 2 output that Phase 3 assembles from), marks stock repeats `ritual_ok` like `subs build`, drops `SKIP` rows (listed in `tl/<ver>/skipped.tsv`), and gives cues whose segment label is not in the current segment map the segment whose window contains their start. When `segments/<seg>/cues_ja.json` exists and `en_maps/` and `edits.json` are absent (or `--force`), it also writes `en_maps/<seg>.tsv` and `edits.json`, but only if replaying the `subs build` stitch reproduces every translated cue. Existing translated files need `--force` to be overwritten.

**Small edits.** `subs set --ver v01 --at 0:00:11.22 --speaker "Yamakawa Maria"` (or `--key <cue_id>`, or `--file edits.tsv` with header `at`/`key`, `speaker`, `ja`, `en`; `=` or empty keeps a value). `--at` matches a cue start within 0.01 s. Missing or ambiguous matches, speakers outside the cast (+ Member/Crowd/Unknown) and empty JA/EN are refused before anything is written. It updates `stitched_<ver>.json`, `versions/<ver>_cues.json`, `versions/<ver>.ass`, and the root `<title>.ass` when that file is byte-identical to `versions/<ver>.ass`. The ASS keeps its BOM and line endings; only the Name and Text fields of the matched lines change. `--dry-run` shows the changes only. Each edit is appended to `logs/set_edits.jsonl`; the output lists old -> new and the new sha256 of each written file. Timings are never changed. Rerun the gate afterwards if JA or EN changed.

**Handoffs.** `subs handoff KIND --ver V [-o FILE]` prints Markdown and never sends anything. `passd`: the pre-Diarizer cues (falls back to the available `*_pre_diar_cues.json`) and the lore batch. `lore`: the lore batch text (`lore/lore_batch_*.md` or `lore_batch.md`). `publish`: version ASS and cues with sha256s, root ASS comparison, tag counts, gate summary (latest `logs/gate_<ver>*.log`, onset gate, check_cues counts, early-start count), cues-diff summary, the version's remap outputs (`diarization/speaker_hints_<ver>.tsv`, `possible_overlaps_<ver>.tsv`, `speaker_notes_<ver>.md`, plus the remap verdict when `remap_<ver>_work/summary.json` has one), and `doubts.md`, `NOTES.md`, `POSTMORTEM.md`, `lore.md` when present. `remap-diarizer`: for when the remap says `NEEDS DIARIZER: yes`, with `remap_<ver>_work/summary.json`. Title, repo path and cast come from `subs.json`, or `show.json` in older workdirs.

**Status.** `subs status [--workdir DIR]` is read-only and prints at most about 10 lines: prep/ASR/post-ASR, recover and review-pack batches filled, pre-Diarizer cues, Diarizer hints, translation batches and translated cues, and per version (latest three) built, gate result and remap outputs, then the latest version, whether the root ASS matches it, and the obvious next step.

**Diarizer remap.** After a version passes the gate, run the remap yourself: `subs diar-remap --ver vN` (add `--from passd` for the first remap after Pass D), which calls `/workspace/work/.venv_diar/bin/python /home/box/shared/diarizer/tools/remap/remap.py --show <workdir> --to vN` and repeats its last line. `NEEDS DIARIZER: no`: use the outputs. `NEEDS DIARIZER: yes: <reasons>`: send Diarizer `subs handoff remap-diarizer --ver vN`. `NEEDS AUDIO`: ask Stage Manager for the listed ranges and rerun with `--audio-dir DIR`. Exit 2: outputs already exist (`--force` overwrites). `STOP:` lines go to Diarizer. `--dry-run` plans only. `subs status` and `subs handoff publish` recognise the remap outputs.

## Install

```bash
sudo apt install ffmpeg            # ffmpeg + ffprobe
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt    # torch + denoiser are only needed for thankyou-fix
export PATH=$PWD/bin:$PATH
subs check-deps
```

`bin/subs` uses `$SUBS_PYTHON`, else `/workspace/.venv/bin/python3` if it exists, else `python3`. The ASR model is fixed to faster-whisper **large-v3** (`subspipe/common.py`); the finder and endscan screener use **base** only as a filter, never as cue text. Models download from Hugging Face on first use (`HF_HOME`, here `/workspace/models/hf`). Stage templates and the glossary live in the HKT48Subtitles repo under `assets/hkt48/`.

Other workflow helpers in the HKT48Subtitles repo:
- `assets/scripts/`: the older per-step scripts the toolkit wraps or calls (`asr_all.py`, `cleanup_ja.py`, `build_cues_from_asr.py`, `find_gaps.py`, `check_cues.py`, `write_ass.py`, `voicing.py`, ...).
- `assets/diarization/`: speaker-hint playbook, voice bank scripts and `requirements.txt`; `tools/remap/` is the post-gate speaker remap (`subs diar-remap`); `overlap_sep/` is the on-demand MossFormer2 overlap splitter.
- `assets/skills/`: the three workflow skills.
- `assets/subs-pipeline/`: mirror of this toolkit.

## Talk-segment finder: `subs find-segments`

```bash
cd /workspace/work/<slug>          # needs original.wav (16 kHz mono) or cached segment_finder/rms_0p5.json
subs find-segments                 # template from subs.json "stage_template" (path or name)
subs find-segments --template mokugekisha --grade segments_def.json
subs find-segments --write         # also write segments_def.json (refuses to overwrite; --force)
subs find-segments --remote "HKT Stages/2026/<file>.mp4"   # no local audio: fetch only the needed crops
```

**Audio guard.** The VAD and the base probes need audio. If the workdir has no audio (and no `--remote`), the command prints `LIMITATION: ...` as its first line and refuses (exit 3) rather than silently writing a map without them. `--allow-missing-audio` runs anyway from cached features, still with the loud `LIMITATION`. Every run prints an `audio:` line saying whether the audio was local, remote or absent, which VAD was used, and whether the probes ran; the same is stored in `candidates_vN.json` under `audio`.

**Remote audio.** `--remote <relative-path>` (or `subs.json` `remote_media`) reads from the user's PC through the restricted SSH wrapper (host and key from `SUBS_REMOTE_HOST` / `SUBS_REMOTE_KEY`, set in the environment or in a local `KEY=value` file at `$SUBS_REMOTE_CONF`, default `/home/box/shared/ssh/subs_remote.env`, which is never published). Only the crops the probes and the crop VAD need are fetched, with `audio-flac-slice <start_s> <duration_s> <path>`, and cached as FLAC in `segment_finder/remote_crops/` (streamed FLAC has no length header, so it is decoded through ffmpeg). Full-show RMS and VAD come from the cached `rms_0p5.json` and `vad_1s.json`/`vad_10s.json`. Only if no RMS cache exists does it stream `audio-flac` once to `/workspace/tmp/finder_remote_<show>.flac`, compute the features, and delete the file. Remote paths that are absolute, contain `..` or shell characters are refused (exit 2). Find the path with `list <subdir>`, e.g. `list "HKT Stages/2026"`.

Blind by default: it never reads `segments_def.json` or a grade key before writing `segment_finder/candidates_vN.json` (`{segments:[{name,type,start,end,confidence,translate,note}], method, template_id, limitations}`). `--grade KEY` scores afterwards and writes `score_vs_grade_vN.json` + `REPORT_vN.md`. KEY can be a `segments_def.json` list, `{"translate": [...]}`, a candidates file, or a template with `grade_anchor_show`. Each grade segment takes its best IoU against one candidate or up to three consecutive translate candidates (paired MCs, photo+intro); a miss is IoU < 0.3; a translate candidate is a false positive when its best IoU < 0.3 and less than half of it lies inside grade segments.

Method (skill `idol-show-talk-segment-finder`, v3): RMS and low-band (40-250 Hz) share every 0.5 s give a music/talk score; a dynamic-programming walk aligns the template timeline (song-block durations from song counts when the template has none); webrtcvad on 30 ms frames gives speech density; sparse faster-whisper **base** probes (VAD off, budget 20 min of audio) check the opening talk, short dips inside song blocks, boundaries (song landmarks by fuzzy fingerprint match) and the tail. Photo/intro split at the last sustained hush in the first 4 min of the opening talk. Short dips inside song blocks (including `song_block_A` and the zenza block, where the zenza outro and kage-ana sit) are found both from the smoothed music/talk score and from brief bass dropouts (at least 3 s core, at least 6 s after widening) with music on both sides. A dip whose probe text is conversational (>= 3 markers such as です/ます/おめでとう) is `med`; a dip where the VAD and probe are inconclusive is kept as a `confidence: low`, `translate: true` candidate, as the per-show workers did, so the later large-v3 pass can confirm or drop it. A dip is dropped only on clear evidence: VAD < 0.15 with fewer than 4 probed JA characters (no speech), or a probe of at least 12 JA characters with no conversational marker (sung lyrics; kept as `translate:false`). The last 40 s of an encore break longer than 60 s is added as `encore_tail` (low, translate). After the finale, tail islands whose probes are greeting rounds or finale lyrics become `end_greetings` (skip); an outro cue (終わりました / 次回 / 次の公演) starts the outro. `encore_call` and `end_greetings` are always `translate:false`.

Quiet-acoustic shows (low-band contrast IQR < 0.22, or `--quiet-fallback on`) add one whole-show faster-whisper **base** scan (CPU int8, VAD on, min silence 500 ms, beam 1), cached as `segment_finder/finder_basescan.json` (an existing `scan_base.json` is reused). `--quiet-fallback off` disables it. `--no-probes` skips the sparse probes. Features are cached in `segment_finder/rms_0p5.json` and `vad_1s.json`, probes in `finder_probes.json`, so reruns take seconds. Without audio, cached features are used and probes are skipped (noted in `limitations`). Without a template, it falls back to energy talk islands, all low confidence.

**Transcript-cue refinement** (`--cue-refine auto|on|off`, default `auto`): after the template walk, the finder reads transcript text it already has (no extra ASR) and applies a generic JA idol-MC cue lexicon from `templates/finder_cues.json` (`subspipe/finder_cues.py`):
- song lead-in cues (聞いてください, 続いては…, こちらの曲です, 最後の曲…, plus a following どうぞ; post-song 聞いていただきました is excluded) pull a talk end back only when the end clearly runs 20–90 s past the cue into the song; ends are never extended and never moved by a few seconds, because grade ends include the title call;
- song spans from a whole-show base scan (segments ≥ 60 s, segments starting right after a lead-in, or gaps ≥ 60 s with no transcribed segment) split an over-wide talk block into the talk before and the talk after the song, and trim a talk start that sits inside a song span;
- setlist order: title/lyric fingerprint matches kept in setlist order label the song that follows a talk block in its note.

`auto` applies it only on the quiet-acoustic fallback, where the whole-show base scan exists. On regular stages only sparse probe text exists, and forcing it with `--cue-refine on` gave no gain there (the probe-text boundaries already sit within a few seconds of the lead-in cues), so it stays off by default for them. Changes are printed as `cue:` lines and recorded in the segment notes and the method string. `--cue-refine off` disables it.

Tests: `python3 tests/test_finder.py` (copies with cached features under `/workspace/tmp/finder-test/tests/`).

## Phase briefs: `subs plan`

`subs plan --workdir DIR [--phase NAME] [-o OUT] [--ver v01]` writes one ready-to-dispatch worker brief per phase from a fixed plan, filled from `subs.json` (title, slug = workdir name, cast, repo path) and the files present. Default `OUT` is `<workdir>/plan`. Without `--phase` it writes every brief; `--phase NAME` writes one. Phases:

- `1a`: segment map, prep, `subs vmcheck`, large-v3 ASR only (pause if the VM is busy, never downgrade), `post-asr`, `init-allow-gaps`. Stops there.
- `1b-pack`: `subs recover` + `subs review-pack`, exits as soon as the pack is written.
- `1b-verify-NN`: one brief per 1-2 review-pack batches, computed from the actual `review/pack_v01_raw_NN.tsv` files (pairs 01-02, 03-04, ...; a lone last batch gets its own brief). `--phase 1b-verify` writes all of them; `--phase 1b-verify-04` writes the brief that contains batch 04. Never more than 2 batches per brief.
- `1b-apply`: `subs review-apply`, empty-segment check, and `subs handoff passd` / `subs handoff lore` written to files. No messaging.
- `2`: translation only (`tl-pack`, translate, `tl-apply`), stops after `tl-apply`.
- `3`: build, `subs pregate` before gate #1, `subs gate --earlystart --promote`, `subs thankyou-retime --apply`, re-gate, then stop and report. No remap, no messaging.

Every brief states its exact stop point, forbids per-show scripts (use toolkit commands; if one is missing or broken, stop and report), forbids messaging agents, and says what to report. Briefs are short (about 1.5-2 KB). `subs plan --workdir DIR --status` prints the next phase from the files present (`1a`, `1b-pack`, `1b-verify-NN` for the first unfilled pair, `1b-apply`, `2`, `3`, or `done`). `subs plan` only writes brief files.

Dispatch: the parent gives each worker exactly one brief, verbatim, and starts the next brief only after the previous worker reports. Do not merge phases or give a verify worker more than its listed batches.

## tl-apply key drift

`subs tl-apply --ver V [--realign] [--draft FILE ...]` never shifts lines by position. It compares each batch row's JA (and start) with the cue its key names:

- A row deleted with its key kept: refused, and every missing key is listed, so only those lines are re-translated and added back with their own key.
- Rows deleted and later keys renumbered: the rows' JA no longer matches their keys. tl-apply refuses and reports the drift plus the keys that have no row once the rows are matched back by JA (+ start; repeated lines are separated by start, then by neighbours). `--realign` applies that mapping in memory (batch files are not rewritten) and regroups rows into their packed batches; it still refuses if keys remain missing.
- A drifted row whose JA matches several cues, or none, is refused as unsafe rather than guessed.
- `--draft FILE ...` takes separate translation drafts (`key`, `en`[, `note`], or `key`, `start`, `ja`, `en`[, `note`]) and maps them onto the packed batches in memory. With `ja`/`start` columns, shifted keys are matched by JA and the missing keys are named exactly (on 261229 KIV4: 659 and 939). Without JA, a draft whose keys run consecutively but has fewer rows than cues is refused with a warning that lines were omitted and later keys renumbered, because the missing lines cannot be identified from keys alone.

If only the EN column was shifted while keys, JA and start stayed in place, the rows still match their cues and the drift cannot be detected; the tail rows then show blank EN.

## Gate speaker carry-over

A (re-)gate rebuilds `versions/<ver>.ass` from `versions/<ver>_pre_onset.ass`, which predates speaker tagging. When `versions/<ver>_cues.json` already exists, the gate now carries each cue's speaker from it onto the rebuilt ASS Name field and onto the cues written back, matching by position when the Dialogue text equals the cue EN, otherwise by unique EN text. The check runs before the rebuild, so if named cues cannot be matched (count mismatch or ambiguous text) the gate stops with `STOP speaker carry-over` and leaves `<ver>.ass` unchanged. A first gate with no previous `<ver>_cues.json` behaves as before. BOM and line endings are kept.

