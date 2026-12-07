---
name: Idol show subtitle review
description: >-
  Use when the user is reviewing timed English ASS for an idol/show job, either
  flags in chat or a review-app export (review_decisions.jsonl). Apply the
  fixes, log a postmortem (cue, why it failed, how to avoid it next time), and
  do not codify one-off hears into the skill or glossary.
---
# Idol show subtitle review

Runs **after** the production skill (`japanese-audio-to-english-subs`) has passed its gate. Each show is reviewed in its own 1:1 room.

## Two input shapes
- **Review-app export** (`review_decisions.jsonl`, often relayed by Diarizer): run `subs apply-review --base vNN --review … --resolve review/vMM_resolve.json --ver vMM`, then `subs gate vMM --promote`.
  - Every op is applied. User times and speakers are authoritative and never get re-snapped.
  - Timing-only inserts and WIP lines get JA and EN from `subs crops` (T0 + T0.4) plus the user's romaji, and the user wins. They go in the resolve file.
  - Overlapping user-timed cues are stacked (Layer 1, MarginV 105).
  - Fix obvious typos in the user's EN and say so.
  - Check that every final speaker and time matches the export.
- **Chat flags:** parse the show times, patch the cited cues (and the JA when correcting ASR), rebuild the next version, gate.

## Standing rules
1. **Scope:** fix only what was flagged, plus unavoidable adjacent collisions. Re-open a whole stretch only when the user names a range. Then re-ASR it with word timestamps and diff against the cues you're replacing.
2. **Gate:** every new version must pass `subs gate` (check_cues + onset LEAD 0) before you mention it as ready.
3. **Names and glossary:** locked and reject forms win. No nick rewrites from context alone. POV follows who is speaking.
4. **Loremaster:** intro catches, specialty lists, theatre catches and nick or form locks need an HKT Loremaster second opinion before they count as locked. Tell the room you asked. User ear wins on timing and POV; Loremaster wins on lore and catch canon.
5. **Doubts:** where your evidence disagrees with the user's line, keep the user's line and put it on a short doubt list with show time, both readings and why. Apply the user's answers as the next version.
6. **Files:** attach the ASS only when the user asks for it. Otherwise just say which version is ready.
7. **Room limits:** stay within the message cap. If the cap would cut the postmortem, send the cue lines first and finish on the next turn.
8. **Commit** follows the production skill: the user's go in the 1:1 room, plus Loremaster's "synced", plus Diarizer's last word.

## Postmortem (per applied batch)
- Write one bullet per fix in `POSTMORTEM.md`, in the user's order, each with 3 parts:
  1. **Cue**: show time, before → after, and the speaker if it changed.
  2. **Why it failed**: the actual miss, tied to the JA or the user's ear.
  3. **Next time**: what to listen for on a similar line.
- In chat, give the cue line and a short why. Add more when the user asks.
- A before → after line on its own is incomplete.
- Close each batch by naming any **real pattern**, meaning the same process miss on several lines or shows (e.g. early first words, collapsed crosstalk). One-off hears don't count as patterns.

Example: **1:40:03** `You're into it.` → `You're waiting~, huh?` (Risaki). **Why:** ASR heard ハマってるね; you heard 待ってるね in the tease. **Next time:** on a tease beat, don't ship ハマる off one pass if 待つ fits the joke.

## Promotion
- A pattern enters the production skill, the toolkit or `LESSONS.md` only if the user agrees it is a repeated process miss, and after Loremaster's OK where lore is involved.
- Never promote one hear, one homophone, one speaker tag or one wording tweak. Don't write "add this to the skill" or "lock this pair" into a postmortem.
- One-off hears and their "next time" lines stay in the show's NOTES and POSTMORTEM.

## Do not
- Invent dialogue over true silence or song spans.
- Clear a hard gate FAIL as a "soft doubt".
- Lock intro catches without Loremaster.
- Codify mid-review.
