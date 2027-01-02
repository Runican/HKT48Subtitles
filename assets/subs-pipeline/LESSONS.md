# Lessons — JA→EN idol-show ASS (consolidated 2026-12-07)

The *why* behind the rules in `japanese-audio-to-english-subs`, grouped by failure pattern, not by show.
Only patterns that recurred or were promoted by the user are here; one-off hears stay in each show's
`POSTMORTEM.md`. No member facts: names, nicks, catchphrases and name-confusion traps live in the repo
glossary (`assets/hkt48/glossary.json`, locked/reject win). Show tags in brackets are the evidence.

## 1. Missing speech (the main failure mode)
- **Speech holes.** Minutes with no cues while silence-detect shows little real quiet. Gate: gap ≥ 8 s with < ~55 % silence fails `check_cues`; re-ASR the span (Pass D). Empty ASR windows of ~8 s+ on non-quiet audio are dropouts, not songs.
- **Ghost wipes of hot audio.** Delete polite filler "ghosts" only when ear and silence/energy agree there is no speech; hot RMS / low silence cover → re-ASR, never mass-delete.
- **Real quiet exists.** Birthday, photo, candle and tear stretches have genuine silence; subtitle only clear speech there and never invent over true silence or song beds.
- **Short replies in gaps < 3 s** and **ballooned segments** (Whisper pins an early word, stretches one segment over a burst; the missing lines sit in the word hole). The ≥ 3 s gap re-ASR never looks there. [250320: 15 of 25 user-inserted lines; tight crops recovered 9 of 11] → TRIAL `subs rescan`.
- **Fast-turn fragments are not noise.** Keep short rescan fragments in fast MC exchanges and verify with tight crops; a 4-speaker exchange had collapsed to 2 cues. [250320]
- **Omission through exclusion.** An allow-gap / non-talk exclusion that contains a recognisable sentence must go back to dialogue review; a gap list is not proof of no speech. [261030, 261031]
- **Skipped end-greeting span hides impromptu talk.** The end of a show is usually members walking the stage saying ありがとう, so the finder marks `end_greetings` "skip" — but now and then there is impromptu talk in there. [250318: 19 user inserts at 2:04:50–2:05:38, the "partner" bit; the allow-gaps entry 1:56:28.9–2:05:57.5 called the whole tail non-talk] → TRIAL `subs endscan`: cheap faster-whisper **base** screener as a *filter only* (its text never reaches cues), deviant = leftover after stripping ありがとう/thanks/fillers ≥ 4 JA chars; `--investigate` runs large-v3 crops on hits. Screener settings that mattered on 250318: 20 s chunks (30 s swallowed the talk start in a thank-you loop, 15 s returned nothing), VAD off (Silero dropped the soft talk). Normalise 相方 mishearings (あいこと/あいかた) as content, not as ありがとう.
- **End-span false hits are mostly other content, not noise:** on 250318 the screener made 8 hits; 1 was the partner talk, 1 the already-transcribed outro, and 6 were the tail of the finale song (lyrics), the venue send-off announcement (2:01:39–2:02:08), a せーの and a バイバイ inside the ありがとう wall. The large-v3 investigation tells these apart; expect a few hits per show to check.
- **Stub beside a hole.** A hole under 8 s next to a stub, one-beat thanks, or a reaction with no setup still needs re-ASR; the silence gate won't catch it. Setup jumping straight to payoff = missing line.
- **Chat-ASR block times** are hints only. **Wide ASR windows** blur polarity, nicks and retorts — use tight clips.
- **Cue-build hard cuts.** Balloons cut at the max duration without re-anchoring drop the real tail (the actual line). [250320]

## 2. Timing
- **Long-parking.** Cues far longer than their speech queue later lines into a void. Cap ≈ 5.5–6.5 s, prefer 2–5 s phrase units; speech past the cap → tail cue, never a mid-clause ellipsis or leftover parked in the JA field.
- **Early first word.** Whisper pins a line start on a breath/cheer. `onset_gate` LEAD (first word orphaned ≥ 1.5 s from the next in the same ASR segment) is a hard gate with an automatic fix. It misses early starts when the ASR has no same-segment gap: 36 of 122 user retimes on 250320 moved starts > 1 s later (max 8.9 s). TRIAL `subs earlystart` (F1 ≥ 3 s & < 2 JA chars/s; F4b in-cue word gap ≥ 1.5 s) caught 12 of 35 at 67 % precision, ~8 flags/show-hour. Post-gap ≥ 4 s (63 flags, 2 hits) and first-cue-of-segment (0 hits) were dropped. Its suggested start was off ~1.2 s on average and would move correct cues 3–4 s → review-only.
- **STUB** (one long word squeezed to ~0.4 s, typically ありがとうございます after an intro): real timing is often 1–3 s later; ear-check or VAD-off crop (~20 % precision, so it's a list, not a fix). [250416]
- **Stock phrases beside a Crowd cue.** Whisper parks them on the cheer and a tight re-ASR invents them on noise. Time them with `voicing.py` (single-voice run after the cheer); no single-voice run → drop. This is a hard gate on every intro/thank-you beside a Crowd cue, not only where noticed. [250427]
- **Cue start on applause:** if the first word is > 1 s before the rest, check with `voicing.py` and start at the single voice.
- **Cheer-gap phantoms:** sub-~0.4 s cues whose JA is a whole clause parked on applause → delete.
- **After any retime/re-ASR** re-run glossary locks and Pass G.

## 3. Overlap and crosstalk
- Never merge overlapping speech into one cue; split by ear into separate cues.
- User-timed overlaps are intentional: show them at once, the later one on Layer 1 with MarginV 105 (user-confirmed 2026-12-07). Default otherwise: no visual overlap, de-collide 60–80 ms.
- A crop word that disagrees with the user's romaji may be a **second voice** saying it at the same time. [250320]
- A hesitation-plus-comment line tagged Multiple is often two speakers; confirm the speaker before choosing between similar verbs. [250320]
- When a spot re-ASR glues two breaths, check neighbours before expanding the EN so a beat isn't doubled.

## 4. ASR evidence
- large-v3 only. Full-pass VAD on is fine (cuts cheer mush); if VAD empties non-quiet spans, re-ASR those spans VAD-off. Never whole-show VAD off — use tight VAD-off crops at T0.0 and T0.4 (`subs crops`). Both temps agreeing = strong evidence; disagreement = doubt list.
- Mid-phrase endings (bare verb/particle), soft lines under cheers, JA shorter than the ear → crop before shipping.
- **Call-and-response games** (acrostics, chants) collapse in Whisper → word-timestamp re-pass on those spans. [250427, 250320]
- **Homophones:** read the 2 cues before; topic beats the kanji guess (投稿/登校, ここ以外/意外). Low-confidence やったー in a thanks burst → test ありがとう. [250320]
- **Long cue with stub EN** or the **same EN on different JA** → re-ASR that window (QC only fails identical EN at 3+).

## 5. Translation
- **Copy-forward / topic paste** is a machine FAIL; themed intros are written per member block.
- **POV** = who is on mic, not who is talked about. **Speaker before pronoun:** JA drops subjects; resolve the speaker first (Diarizer/ear), then choose I/she/you; if still unsure, phrase without a subject. Translation after speaker tags exists because v02 retags left wrong subjects. [250427, 250320]
- **Lore never adds words** (no titles/terms that weren't said). Glossary `en` must be English; translate everyday/category words (コント → Sketch); romaji only for proper names and locked catchphrases.
- **Untranslatable puns / dialect teasing:** keep the sound plus a short on-screen gloss or `{\an8}` note cue; that pun is not a glossary lock.
- **No invented interjections** (Whoa/Wow) unless the JA has them; no raw JA or leftover romaji in EN.
- **Don't ship:** mid-clause EN, a trailing `--…` when the JA is complete, EN that is only "member", a cut-off adjective, placeholder "Mm.", N-song undercounts.
- **In-show running gags / coined words:** once the meaning is clear, walk the exchange for consistency (not a global replace, not a lock). [261031]
- **Callbacks:** a later line naming a known flub is a quote of that flub. [250320]
- **User sure of a word, unsure of a particle** → keep a short cue rather than dropping the line. [250320]
- **No EN phrasebooks or nick↔nick maps** in show scripts; they freeze wrong EN and bypass the glossary.

## 6. Names and lore
- Glossary locked + reject win; never override `locked: true` without the user. Nick/form gate: change an ASR nick only with a glossary lock for that spoken JA, word-level ASR confirmation, or a Loremaster lock — context guesses go on the doubt list.
- First-time intro catches, specialty lines, theatre catches, nick forms → HKT Loremaster second opinion before treating EN as locked. User ear wins timing/POV; Loremaster wins lore/catch canon.
- Name-confusion trap families are glossary `traps`, not skill text.
- ASR often renders the names Mina / Minami as みんな. Where a name fits (birthday congratulations, with さん/ちゃん, someone being addressed), check for Mina/Minami before translating "everyone" (user, 2027-01-02).

## 7. Speakers
- Apply Diarizer high + medium hints; unsure top-1 when margin over runner-up ≥ 0.10. Skip only on explicit content evidence (self-naming, named in 3rd person, one continuous turn). Evidence: 250405 medium 98.1 % (108 fixes); 250322 unsure ≥ 0.10 77 %; 250320 medium 97.9 %, unsure top-1 48.5 % overall. No guest-specific rules (guests are rare).
- Name field = full names exactly as Diarizer writes them. Unknown → soft `Member`.

## 8. Process
- **Flow order:** find and verify lines (incl. missing ones) → Diarizer tags the untranslated JA → translate → speaker-before-pronoun pass. [user, 2026-12-07]
- **VM etiquette:** check RAM/GPU/heavy processes before heavy jobs; if busy, pause (never a smaller model), ask the owning agent for a heads-up, recheck on a timed wait.
- **Long jobs:** detached processes don't wake you. Background helper (or `block_until_ms: 0`, no `nohup`), one segment/batch per command, `DONE <seg>` lines; say what's running before ending a turn; retry an errored tool call once.
- **Partial fixes:** edit only the cited beat; on a named-range redo, diff against the cues you're replacing so a good reading isn't wiped.
- **One pipeline, not per-show plumbing.** 250320 grew six gate scripts and a separate apply script per version; `subs` replaces them.
- **Promotion:** a habit enters the skill/toolkit only when the user agrees it is a repeated process miss; one-off hears stay in the show's POSTMORTEM.

## 9. Talk-segment finder (stage-specific)
- **Ramune no Nomikata:** no opening sketch; photo often starts at the post-block-A settle/greeting and ends at the self-intro handoff; birthday expands the last MC — cut at the title announce or first lyric of the next song (RMS alone can swallow it). [250405/250510 grade]
- **Tenshi (KIV4):** Radio Name and 何度も狙え! can embed a spoken letter in the song bed; Wagamama na Nagareboshi has a short sketch near the end — probe song beds for prose on birthday/letter shows. [250506]
- **Optional post-song sketch** → translate only with VAD/speech-density evidence of talk. [Ramune 2026-09-29 FP]
- **Quiet acoustic shows:** energy map fails → whole-show `base` scan fallback. [250413 ×2]
