---
name: Japanese audio to English subs
description: >-
  Use for any JA→EN timed ASS job from idol/show audio (new show, re-ASR, new
  version, delivery, commit). Runs the shared `subs` toolkit through Passes A–H;
  review rounds use idol-show-subtitle-review, segment bounds come from
  idol-show-talk-segment-finder.
---
# Japanese audio → English ASS

Runbook. Do the passes in order; the toolkit does the plumbing, you do the listening and translating.
Toolkit: `assets/subs-pipeline/` in this repo (`bin/subs`, README for every command, `LESSONS.md` for the why). The runnable Python package is the live toolset (same arrangement as `assets/scripts/` ↔ `/workspace/scripts/`).
Never copy or hand-edit per-show pipeline scripts; if something is missing, add it to the toolkit.

**Main failure mode:** speech with no subtitles (holes, short replies, ballooned cues).
**Second:** cues that outlast their speech or start early on a cheer.

## Hard rules
- **ASR model:** faster-whisper **large-v3 only**. Before any heavy job run `subs vmcheck`; if busy, **pause**, ask the owning agent for a heads-up, recheck on a timed wait. Never fall back to a smaller model.
- **Never invent dialogue.** A span with no ASR/crop evidence is cut and re-ASR'd, or left empty with a note. Lore and notes only disambiguate what is heard; they never add words.
- **Glossary wins:** repo `assets/hkt48/glossary.json` `locked` + `reject` beat ASR, context and your taste. This skill never restates member facts. The glossary holds names, nicks, catchphrases, jargon and traps, not everyday slang. No nick↔nick maps or EN phrasebooks in show files. Change an ASR nick only with a lock, word-level ASR confirmation, or Loremaster; otherwise doubt list.
- **Speakers:** apply Diarizer high + medium hints, plus unsure top-1 when its margin over the runner-up is ≥ 0.10; skip a hint only on explicit content evidence (self-naming, named in 3rd person, one continuous turn). Name field = members' **full names** exactly as Diarizer writes them; unknown → `Member`.
- **Speaker before pronoun:** after hints, re-read every changed-speaker line with I/you/she/we before finalising EN; unsure → phrase without a subject.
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

**C — Japanese cleanup.** `subs post-asr`: glossary cleanup (mush → same person / junk only, no meaning or nick rewrites), `cues_ja`, gaps, `ja_lists/`. Collect proper nouns from intros. First-time intro catches go to HKT Loremaster before you lock them.

**D — find every line (before translating).**
1. Dropouts: re-ASR every gap in `gaps.json` (≥ 8 s, low silence cover) with tight crops; flip VAD once if empty; chunk ≤ 45 s; still empty → leave blank + NOTES. Ghost fillers are deleted only when ear and silence agree.
2. **TRIAL — missed-line rescan:** `subs rescan --ver <v>` covers gaps < 3 s and the holes inside ballooned cues, and lists candidates. Verify each one with `subs crops` (T0 + T0.4) and `voicing.py`. Keep real short fast-turn replies, and drop crop hallucinations on cheers.
3. Evidence for any suspect line (cut mid-phrase, stub, soft under cheers, JA shorter than the ear, crosstalk, call-and-response): `subs crops a-b`. Never whole-show VAD off.
4. **End-greeting scan:** if the finder marked a tail `end_greetings`/`sendoff` span "skip" (the gate warns when `logs/endscan_hits.tsv` is missing), run `subs endscan`. Its faster-whisper base screener is a **filter only**; its text never becomes cue text. For each deviant hit outside an existing talk segment, run `subs endscan --investigate` (large-v3 crops; read both T0.0 and T0.4, T0.0 can loop ありがとー over talk; pause if `vmcheck` says busy, never downgrade) and verify the candidates like rescan candidates. Song tails, venue announcements and せーの/バイバイ also flag; short words like 相方 can fall under the deviant threshold, so read the padded window, not just flagged lines.
5. Hand the verified, untranslated JA list to **Diarizer** for speaker hints.

**Speakers.** `subs hints --cues … --hints <Diarizer tsv> [--skip skip.json] -o …` applies the rules above. Its pronoun-pass list feeds Pass E.

**E — translate.** Fill `en_maps/<seg>.tsv` (`idx \t Full Name \t EN`) from the JA, the glossary and the speaker, in phrase units. Each EN covers only its cue: no topic paste or copy-forward, and themed intros are written per member block. Apply a locked glossary hit before guessing a brand or platform. Intro catchphrases and chants must be subtitled whenever they're spoken. Use `subs remap <seg>` after re-ASR and `subs patch-en` for crop fixes.

**F — build.** `subs build vNN` (stitch, tighten, cap, de-collide, write ASS). Inserts go in `inserts.tsv` / `edits.json`. Time stock phrases beside a Crowd cue with `voicing.py` (single-voice run after the cheer; no run → drop). This is a hard check on every intro/thank-you beside a Crowd cue. Keep crowd echoes as their own Crowd cue (translate call words; name calls use the given name).

**G — gate (must PASS).** `subs gate vNN --earlystart --promote`, which runs:
- onset LEAD auto-fix, then LEAD must be 0. STUBs are an ear-check list.
- `check_cues` with glossary, silence and allow-gaps. It hard-fails on: empty EN, unintended overlap, copy-forward, speech hole, ASS empty or placeholder, glossary reject, over-max duration. Repair these; never just doubt them.
- allow-gaps entries must be real non-speech (re-ASR + voicing confirmed). A gap with a recognisable sentence goes back to dialogue.
- **TRIAL early-start flags** (F1: ≥ 3 s and < 2 JA chars/s; F4b: in-cue word gap ≥ 1.5 s). Re-listen to each flagged line and fix by ear. Never auto-fix.
Then watch through 3 random minutes, every former dropout and every member intro catch.

**H — coherence.** Walk the cues with their JA. Repair non sequiturs, truncation stubs, Q/A gaps, setup→payoff jumps (re-ASR the gap), cheer-gap phantoms (< 0.4 s whole-clause cues on applause) and N-song undercounts. In soft zones (cheer, birthday hush, photo) fix structure only; never invent over true silence. After any retime or re-ASR, rerun the glossary check and Pass G.

## Review rounds
Use **idol-show-subtitle-review**. A review-app export becomes the next version with:
`subs apply-review --base vNN --review <review_decisions.jsonl> --resolve review/vMM_resolve.json --ver vMM`, then `subs gate vMM --promote`.
The resolve file holds the JA and EN for timing-only inserts and WIP lines (from crops plus the user's romaji; the user wins), typo fixes, stacking and pronoun-pass edits. User times are never re-snapped.

## Delivery
- Deliver in the show's 1:1 room: say the version is ready and give a short doubt list (show time, gist, why), or say "no doubts".
- Attach the ASS file (`<exact title>.ass`) only when the user asks for it.
- Optimise aggressively. Say early if a task is too big rather than thrashing.

## Commit (HKT48Subtitles repo)
Commit and push only when all three are in:
1. the user's go in the show's 1:1 room,
2. HKT Loremaster's "synced",
3. Diarizer's last word, including its bank and index candidate if it has one.
Then commit the root ASS (to `repo_path` in `subs.json`), plus lore and bank changes that were signed off. Never commit NOTES, doubts, packets, versions/, audio, scratch cues or any other agent's uncommitted batches.

## Long jobs
Any job over ~2 min (ASR, crops, rescan, diarization) runs as a background helper. It starts the command, waits for it, and returns the log summary and output paths. Never use a detached `nohup … &`, because nothing wakes you when it finishes. Run one segment or a small batch per command; each prints `DONE <seg>`. Before ending a turn, say what's running. Retry an errored tool call once instead of ending the turn on it.

## Notes, postmortems, cleanup
- NOTES/doubts are working memory. Log review fixes in the show's `POSTMORTEM.md`. Only a **real recurring pattern** that the user agrees to gets promoted, into this skill, the toolkit or `LESSONS.md`. One-off hears never get promoted.
- When the next clip starts, delete the previous job's heavy audio (`original.wav`, `gaps/`, crops audio). Keep the ASS, cues, ASR JSON, NOTES, doubts and POSTMORTEM. Never touch the repo `assets/hkt48/`.
- TRIAL steps (rescan, early-start) are scored against the user's review on the next show before they become standard.
