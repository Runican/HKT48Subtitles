---
name: "japanese-audio-to-english-subs"
description: "Use for any JA→EN timed ASS job from idol/show audio (new show, re-ASR, new version, delivery, commit). Runs the shared `subs` toolkit through Passes A–H; review rounds use idol-show-subtitle-review, segment bounds come from idol-show-talk-segment-finder."
---
# Japanese audio → English ASS

Runbook. Do the passes in order; the toolkit does the plumbing, you do the listening and translating.
Toolkit: `assets/subs-pipeline/` in this repo (`bin/subs`, README for every command, `LESSONS.md` for the why). The runnable Python package is the live toolset (same arrangement as `assets/scripts/` ↔ `/workspace/scripts/`).
Never copy or hand-edit per-show pipeline scripts; if something is missing, add it to the toolkit.

**Main failure mode:** speech with no subtitles (holes, short replies, ballooned cues).
**Second:** cues that outlast their speech or start early on a cheer.

## Hard rules
- **ASR model:** faster-whisper **large-v3 only**. Before any heavy job run `subs vmcheck`; if busy, **pause**, ask the owning agent for a heads-up, recheck on a timed wait. Never fall back to a smaller model.
- **On-demand ASR helpers (never automatic):** Qwen3-ASR (`Qwen/Qwen3-ASR-0.6B-hf`) is a second opinion for doubt-list clips. htdemucs vocal separation + large-v3 is a fallback only when raw large-v3 returns empty or garbage over loud BGM/applause. Never auto-apply either; the automated passes stay on raw large-v3.
- **Never invent dialogue.** A span with no ASR/crop evidence is cut and re-ASR'd, or left empty with a note. Lore and notes only disambiguate what is heard; they never add words.
- **Glossary wins:** repo `assets/hkt48/glossary.json` `locked` + `reject` beat ASR, context and your taste. This skill never restates member facts. The glossary holds names, nicks, catchphrases, jargon and traps, not everyday slang. No nick↔nick maps or EN phrasebooks in show files. Keep spoken name forms as heard (surname, given name, or nickname) — do not substitute a member's glossary nickname for a spoken surname or full name (e.g. 栗山 → Kuriyama, not Kurina) unless the ASR transcription itself is uncertain. Change an ASR nick only with a lock, word-level ASR confirmation, or Loremaster; otherwise doubt list. Use `subs glossary-view` (show/segment-filtered) instead of reading the full `glossary.json` into context.
- **Speakers:** apply Diarizer high + medium hints, plus unsure top-1 when its margin over the runner-up is ≥ 0.10; skip a hint only on explicit content evidence (self-naming, named in 3rd person, one continuous turn). Name field = members' **full names** exactly as Diarizer writes them; unknown → `Member`.
- **Speaker before pronoun:** after hints, audit the filtered pronoun list (`logs/hints_<tag>_pronoun_audit.tsv` from `subs hints`) before finalising EN. When subject or object is still ambiguous (especially on `Member` / unsure speakers or dropped-subject JA), check the prior 3–5 turns for who is on topic, prefer subject-neutral phrasing, and doubt-list the line if guessing would flip the meaning.
- **Overlap splitter (on demand only):** `assets/diarization/overlap_sep/run_split.sh` (MossFormer2 + large-v3, from Diarizer; this repo copy defaults to the committed voice bank) is for human-confirmed messy overlaps during review rounds. Never use it to auto-tag `possible_overlaps.tsv`, and never as an automatic outro transcription step. Its suggestions stay suggestions until a person confirms them.
- **Overlaps:** never merge overlapping speech. User-timed overlaps show together: the later cue goes on Layer 1, MarginV 105. Otherwise no visual overlap (60–80 ms de-collide).
- **Timing:** cue ≈ its speech, cap ≈ 5.5–6.5 s, prefer 2–5 s phrases; overflow → tail cue, never a mid-clause ellipsis.
- **EN is English:** no raw JA, leftover romaji or invented interjections. A rare untranslatable pun keeps the sound plus a short gloss (not a glossary lock). POV = who is on the mic.
- **Edits are partial:** fix only the cited beat. User ear and user timing win.
- **ASS only** (no SRT unless asked). WIP marks live only in working files (`TODO:` / `[WIP]` / `idx|DROP`); the gate fails any placeholder in an ASS.

## Layout and versions
Work only in `work/<slug>/`: `subs.json` (show config), `NOTES.md` (checkpoints, so you can resume), `doubts.md`, `POSTMORTEM.md`, `segments/<seg>/`, `en_maps/`, `review/`, `logs/`.
Every build is a numbered version: `versions/vNN.ass` + `vNN_cues.json` (never overwrite an old one). The root file `<exact title>.ass` = the current version (`subs gate vNN --promote`); only that file goes to the repo.

## Passes
**A — ingest.** `subs init <workdir> --title "<exact title>"`, get segment bounds (user/ear bounds win; else the finder skill, whole-show blind), then `subs prep --src <media>`. This gives the 16 kHz wav, sha, silence map and segment cuts.

**B — ASR.** `subs asr` (large-v3, word timestamps, VAD on, resumable). It's a long job, so run it as a background helper (see Long jobs).

**C — Japanese cleanup.** `subs post-asr`, then `subs init-allow-gaps --workdir <workdir>`: glossary cleanup (mush → same person / junk only, no meaning or nick rewrites), `cues_ja`, gaps, `ja_lists/`, and initial non-talk `allow_gaps.json`. Collect proper nouns from intros. Batch first-time intro catches and any show lore questions into one consolidated message to HKT Loremaster before locking them.

**D — find every line (before translating).**
Start with one background command, `subs recover --workdir <workdir> --ver v01_raw`. It runs the dropout crops, grouped rescan (including 3–8 s gaps), endscan and its large-v3 investigation, and thankyou-audit, sharing one large-v3 model with JSONL checkpointing. If interrupted, rerun the same command. Then run `subs review-pack --workdir <workdir> --ver v01_raw`: it auto-drops only clear duplicates, stock hallucinations and pure chants (each logged with a reason) and writes the unresolved items as small batches (`review/pack_v01_raw*`, about 40 items each). Verify those batches only, never the raw 40–90 KB candidate dumps, fill the decisions file, and merge with `subs review-apply` (no per-show merge scripts). Nothing is inserted automatically. The individual commands below remain available for targeted follow-up:
1. Dropouts: re-ASR every gap in `gaps.json` (≥ 8 s, low silence cover) with tight crops; flip VAD once if empty; chunk ≤ 45 s; still empty → leave blank + NOTES. Ghost fillers are deleted only when ear and silence agree.
2. **TRIAL — missed-line rescan:** `subs rescan --ver <v>` covers gaps < 3 s and the holes inside ballooned cues, grouping nearby windows within talk segments and pre-filtering obvious silence, adjacent-cue duplicates, and pure crowd-cheer noise by default (`--no-filter` for raw, `--no-group` to disable grouping). Verify kept candidates with batched `subs crops` (T0 + T0.4) and `voicing.py`. Keep real short fast-turn replies, and drop crop hallucinations on cheers.
3. **Intro thank-you audit (report-only):** run `subs thankyou-audit` to flag only cheer-pinned or missing intro thank-yous (catchphrase → crowd cheer → brief applause → "arigatou gozaimasu" right before today's topic). Ear/crop-check only the flagged lines; never write per-show manual audit scripts.
4. Evidence for any suspect line (cut mid-phrase, stub, soft under cheers, JA shorter than the ear, crosstalk, call-and-response): batch windows into `subs crops a-b ...` rather than one-off per-line scripts. Never whole-show VAD off.
5. **End-greeting scan:** if the finder marked a tail `end_greetings`/`sendoff` span "skip" (the gate warns when `logs/endscan_hits.tsv` is missing), run `subs endscan`. Its faster-whisper base screener is a **filter only**; its text never becomes cue text. For each deviant hit outside an existing talk segment, run `subs endscan --investigate` (large-v3 crops; read both T0.0 and T0.4, T0.0 can loop ありがとー over talk; pause if `vmcheck` says busy, never downgrade) and verify the candidates like rescan candidates. Song tails, venue announcements and せーの/バイバイ also flag; short words like 相方 can fall under the deviant threshold, so read the padded window, not just flagged lines.
6. Hand the verified, untranslated JA list to **Diarizer** for speaker hints. Do this before translating; do not wait to be asked.

**Talk coverage.** Translate spoken Japanese wherever it appears, including spoken encore hype calls at the tail of an encore break, song-bed spoken lines and spoken graduation announcements. Still skip pure crowd-only chants and repetitive ありがとう end-greeting rounds (`endscan` catches deviant speech there).

**Speakers.** `subs hints --cues … --hints <Diarizer tsv> [--skip skip.json] -o …` applies the rules above and writes a compact filtered pronoun audit (`logs/hints_<tag>_pronoun_audit.tsv`) that feeds Pass E. It also tags pure JA-cheer `intro` `unsure` cues as `Crowd` (no name-call auto-tag); an unsure top-1 never overrides that.

**Intro thank-you timing.** `thankyou-fix` is timing-only. A `FLAG_ZERO_SPEECH` line is an ear-check, never a blind auto-promotion. `subs thankyou-audit` is report-only and never edits cues. After the gate, run `subs thankyou-retime --ver vNN --apply` (about 2 min, large-v3 on short crops; `--remote REL` when no local audio). It applies only MOVE proposals from where ありがと is actually heard (user-approved 2027-01-02: misses are ~0.6–1.6 s, versus the usual 5+ s drift); re-gate afterwards. List every moved cue in the doubt list under a low-priority "thank-you retimes" line, and list DELETE / second-thank-you INSERT / ear-check proposals there as suggestions, never applied.

**Remaps (since 2027-01-01, agreed by the user with Diarizer).** Pass D still goes to Diarizer. For every later version, once it passes the gate, run the remap yourself with `subs diar-remap --ver vN` (a thin wrapper for `work/.venv_diar/bin/python assets/diarization/tools/remap/remap.py --show work/<show> --to vN`) (add `--from passd` for the first remap after Pass D; guide in the `README.md` beside it). It writes `speaker_hints_vN.tsv`, `speaker_hints_review_fullname_vN.tsv`, `possible_overlaps_vN.tsv` and `speaker_notes_vN.md` in `diarization/`. Act on its last line: `NEEDS DIARIZER: no` means use the outputs and put the hashes from its `outputs:` line in the Stage Manager packet, with no message to Diarizer; `NEEDS DIARIZER: yes: <reasons>` means send Diarizer the show, the version and `remap_vN_work/summary.json`; `NEEDS AUDIO` means ask Stage Manager for the listed ranges, then rerun with `--audio-dir`; exit 2 means outputs exist (`--out` or `--force`); any `STOP:` line goes to Diarizer. Keep `original.wav` or the segment WAVs until the remap is done.

**Scripted glue (since 2027-01-01).** Start every worker with `subs status` (where the show is and the next step) instead of reading logs. Make post-gate speaker/JA/EN fixes with `subs set --ver vNN --at <time> ...` (or `--file TSV`), which updates stitched, cues and both ASS files together and keeps the BOM; never hand-patch those files. Write every Diarizer, Loremaster and Stage Manager message from `subs handoff passd|lore|publish|remap-diarizer --ver vNN` output instead of composing paths and checksums by hand.

**E — translate.** Run `subs tl-pack --ver vNN` to get per-segment batches (`tl/vNN/<seg>_<nn>.tsv`: key, start, speaker with hints applied, JA, previous JA, empty EN, note) with a matching glossary slice each; fill only the EN column (and the note column for `speaker=<Full Name>` or `ja=<corrected JA>`, or `SKIP:<reason>` for chants and greeting rounds), then `subs tl-apply --ver vNN`, which refuses blanks, key changes, unknown speakers and glossary rejects and writes `versions/vNN_translated_cues.json`. Never write per-show extraction or merge scripts. Load only show/segment-relevant glossary hits via `subs glossary-view --seg <seg>` (never the whole `glossary.json`). Read each talk/MC exchange in story-beat windows (10–15 lines at a time with speakers) before writing any EN, tracking who is telling the story and who is being talked about. If a literal ASR string clashes with the local topic (e.g., an absurd near-homophone), treat it as a likely ASR mishearing — run a crop or flag it in the doubt list rather than translating it literally. Fill `en_maps/<seg>.tsv` (`idx \t Full Name \t EN`) from the JA, the glossary and the speaker, in phrase units. Each EN covers only its cue: no topic paste or copy-forward, and themed intros are written per member block. Apply a locked glossary hit before guessing a brand or platform. Intro catchphrases and chants must be subtitled whenever they're spoken. Use `subs remap <seg>` after re-ASR and `subs patch-en` for crop fixes.

**F — build.** `subs build vNN` (stitch, tighten, cap, de-collide, write ASS). Inserts go in `inserts.tsv` / `edits.json`. Time stock phrases beside a Crowd cue with `voicing.py` (single-voice run after the cheer; no run → drop). This is a hard check on every intro/thank-you beside a Crowd cue. Keep crowd echoes as their own Crowd cue (translate call words; name calls use the given name).

**G — gate (must PASS).** Before gate #1, run `subs pregate --workdir <workdir> --ver vNN`: one dry run covering the allow-gaps check, repeated English (mark real spoken repeats `ritual_ok`, fix true copy-forward) and `check_cues`. Fix what it lists so gate #1 passes first time. Recover any real speech; add only verified non-speech holes with `--approve`, so the first gate can pass. Never auto-allow dropouts inside talk segments. Then run `subs gate vNN --earlystart --promote`, which runs:
- onset LEAD auto-fix, then LEAD must be 0. STUBs are an ear-check list.
- `check_cues` with glossary, silence and allow-gaps. It hard-fails on: empty EN, unintended overlap, copy-forward, speech hole, ASS empty or placeholder, glossary reject, over-max duration. Repair these; never just doubt them.
- allow-gaps entries must be real non-speech (re-ASR + voicing confirmed). A gap with a recognisable sentence goes back to dialogue.
- **TRIAL early-start flags** (F1: ≥ 3 s and < 2 JA chars/s; F4b: in-cue word gap ≥ 1.5 s). Re-listen to each flagged line and fix by ear. Never auto-fix.
Then watch through 3 random minutes, every former dropout and every member intro catch.

**H — coherence.** Walk the cues with their JA in story-beat windows. Repair non sequiturs, topic/homophone clashes (lines that make no sense in the surrounding story — re-crop or doubt-list instead of keeping a literal reading), flipped subjects/objects/POV, truncation stubs, Q/A gaps, setup→payoff jumps (re-ASR the gap), cheer-gap phantoms (< 0.4 s whole-clause cues on applause) and N-song undercounts. In soft zones (cheer, birthday hush, photo) fix structure only; never invent over true silence. After any retime or re-ASR, rerun the glossary check and Pass G.

## Review rounds
Use **idol-show-subtitle-review**. A review-app export becomes the next version with:
`subs apply-review --base vNN --review <review_decisions.jsonl> --resolve review/vMM_resolve.json --ver vMM`, then `subs gate vMM --promote`.
The resolve file holds the JA and EN for timing-only inserts and WIP lines (from crops plus the user's romaji; the user wins), typo fixes, stacking and pronoun-pass edits. User times are never re-snapped. Read `review_decisions.jsonl` only; `speaker_decisions.jsonl` notes are for Diarizer, and the user copies any that matter into `review_decisions.jsonl`.

## Delivery
- Deliver in the show's 1:1 room: say the version is ready and give a short doubt list (show time, gist, why), or say "no doubts".
- Attach the ASS file (`<exact title>.ass`) only when the user asks for it.
- Optimise aggressively. Say early if a task is too big rather than thrashing.

## Unreviewed shows
When the user is not reviewing each show, publish it as unreviewed instead of waiting for a review:
- Folder: `unreviewedShows/stages/<year>/<exact title>/` (mirror `shows/` layout; concerts go under `unreviewedShows/concerts/<year>/`).
- Contents: the current `<exact title>.ass`, `doubts.md`, `NOTES.md`, HKT Loremaster's `lore.md`, and Diarizer's `speaker_hints.tsv`, `possible_overlaps.tsv` and `speaker_notes.md`, with the speaker files' subtitle-speaker column matched to the published version.
- Leave out audio and other heavy files. Do not add the show to the voice bank. A durable term from an unreviewed show goes into the shared glossary when official or trusted fan sources back it, the same standard as a lock; anything that rests only on the audio, or is still disputed, stays in that show's `lore.md`. There is no separate unreviewed glossary.
- Commit and push once Subtitleist, HKT Loremaster and Diarizer have all finished their part, without waiting for the user's review. The user takes the ASS from GitHub.
- If the show is reviewed later, move the finished ASS into `shows/`, its lore note into `assets/hkt48/sources`, and add its confirmed lines to the bank then.

## Commit (HKT48Subtitles repo)
For reviewed shows, commit and push only when all three are in:
1. the user's go in the show's 1:1 room,
2. HKT Loremaster's "synced",
3. Diarizer's last word, including its bank and index candidate if it has one.
Then commit the root ASS (to `repo_path` in `subs.json`), plus lore and bank changes that were signed off. Never commit NOTES, doubts, packets, versions/, audio, scratch cues or any other agent's uncommitted batches.

## Long jobs and context hygiene
- Any job over ~2 min (ASR, crops, rescan, diarization) runs as a background helper. It starts the command, waits for it, and returns the log summary and output paths. Never use a detached `nohup … &`, because nothing wakes you when it finishes. Use one checkpointed `subs recover` command for Phase 1B recovery; for other work, run one segment or a small batch per command (`DONE <seg>`). Before ending a turn, say what's running. Retry an errored tool call once instead of ending the turn on it.
- **Phase-isolated workers (4 per full show):** use fresh workers — **Phase 1A (medium):** blind segment map, ingest, initial large-v3 ASR, `subs post-asr`, `subs init-allow-gaps`; write a short `NOTES.md` checkpoint and exit. **Phase 1B (medium), split by size:** one worker runs checkpointed `subs recover` plus `subs review-pack` and exits without verifying (recover alone can take ~50 min). Then verification workers take 1–2 pack batches each, and the last one runs `subs review-apply`, writes `versions/v01_pre_diar_cues.json` and a short lore batch. The parent sends the Diarizer and Loremaster handoffs. **Phase 2 (medium):** apply hints + segment-by-segment translation using `subs glossary-view`. **Phase 3 (low):** assemble/build, `subs pregate`, gate, and `cues-diff`, then stop as soon as the gate passes; keep all Pass H coherence checks and the required speaker-hint remap (run `remap.py` yourself, see **Remaps**) and Loremaster lock. If a non-mechanical translation or coherence problem needs judgment, hand that part to a medium worker. Pass only `NOTES.md` + exact file paths between phases.
- **Size jobs up front:** the written context limit alone did not hold (peaks of 244k), so the parent keeps every worker's job small enough to finish well under 100k: fixed pack batches, one phase per worker, and no open-ended follow-up work after a worker's outputs are written.
- **Hard context checkpoint:** at 100k context, finish the current step, save `NOTES.md` (completed steps, output paths, unresolved items, next command), and exit; by 120k at the latest, hand off to a fresh worker. Do not wait for the 50-minute timeout. Never write ad-hoc per-show Python scripts when a toolkit command exists; if a command is missing, report it or improve the shared toolkit.
- **Waiting:** rely on completion notifications for background jobs. The parent does not check on running workers on a timer or read their transcripts to write progress notes; it reports results when a worker finishes.
- **Compact reads:** never load whole-show 45–138 KB tables (`glossary.json`, full `speaker_hints.tsv`, full `cues_ja.json`) directly into context; read one segment or filtered helper output (`subs glossary-view`, `subs thankyou-audit`, `logs/hints_<tag>_pronoun_audit.tsv`, `subs cues-diff`) at a time.

## Notes, postmortems, cleanup
- NOTES/doubts are working memory. Log review fixes in the show's `POSTMORTEM.md`. Only a **real recurring pattern** that the user agrees to gets promoted, into this skill, the toolkit or `LESSONS.md`. One-off hears never get promoted.
- When the next clip starts, delete the previous job's heavy audio (`original.wav`, `gaps/`, crops audio). Keep the ASS, cues, ASR JSON, NOTES, doubts and POSTMORTEM. Never touch the repo `assets/hkt48/`.
- TRIAL steps (rescan, early-start) are scored against the user's review on the next show before they become standard.
- Keep the public repo's workflow copies current: when this skill, the review or finder skill, or the toolkit docs change, update `assets/skills/`, `assets/subs-pipeline/README.md`, `LESSONS.md` and `bin/subs` in HKT48Subtitles and push. Keep the repo's relative paths in those copies. The runnable `subspipe/` package is not mirrored.
