---
name: "Idol-show talk segment finder"
description: "Use when finding talk/MC/sketch time ranges in a long idol performance audio without human segment timestamps, or when iterating a blind talk-map against a known grade key. Start with the scripted `subs find-segments` first pass (stage template + energy + short VAD + sparse lyric probes), then review its weak spots. For quiet acoustic shows where the energy map shows no song/talk contrast, use the whole-show base-scan fallback."
---
# Idol-show talk segment finder

Find **talk / MC / sketch** ranges in a full-show recording, and only that. Don't translate here. The output feeds `segments` in the show's `subs.json` (`segments_def.json`: `[[name, start, end], ...]`, original timeline).

## Output
Write `work/<slug>/segment_finder/candidates_*.json`:
```json
{"segments": [{"type": "talk|sketch|photo|intro|mc|post_song_sketch|outro|encore_call|end_greetings|unknown",
   "start": 0.0, "end": 0.0, "confidence": "high|med|low", "translate": true, "note": ""}],
 "method": "...", "template_id": "...|null", "limitations": []}
```
- Set `translate: false` on slots the user skips (encore call, end greetings) even when you detect them.
- Also write `song_landmarks.json` when probes ran.

## Hard limits
- Never use full-show large-v3 for finding. Lyric ASR is `tiny`/`base` on short crops only, about 15–20 min of audio in total. The one exception is the quiet-acoustic fallback.
- Run VAD / speech-density on 5–45 s windows after candidate song ends.
- Stay within 1 bounded experiment or ≤ 2 systematic tweaks against a grade key unless the user asks for more. Report **not converging** instead of looping.
- Never invent lyrics. One show's IoU is not proof; iterate across shows.
- User/ear bounds always beat finder output, and finder candidates never replace a human map without review.

## Stage templates
Stage templates live in `assets/hkt48/stage_templates/`. Each holds ordered songs and talk slots, duration ranges, translate/skip flags and finder hints.
- Walk the timeline **in order**.
- After song block A, photo = the **earliest** bursty hush, not the longest hush in the show.
- Stage-specific traps (e.g. a stage with no opening sketch, a birthday stretching the last MC, spoken letters inside song beds) belong in the template's finder hints and in `subs-pipeline/LESSONS.md` §9, not here.

## Scripted first pass
Run `subs find-segments` in the show workdir first (toolkit `assets/subs-pipeline/`, see README). It scripts the default method below plus the quiet fallback, caches RMS/VAD, writes the candidates files and prints a per-slot confidence table. Reuse it; don't write per-show finder scripts.
- It refuses to run without audio (exit 3, LIMITATION line); if the workdir has no `original.wav`, use `--remote <relative-path>` to fetch only the needed crops from the user's PC via `audio-flac-slice`. Never report finder results from a run where VAD/probes did not run.
- Undecided short dips (8-50 s) are kept as low-confidence translate candidates, like the workers did; large-v3 confirms or drops them. Drops only on clear no-speech or sung-lyric evidence.
- Measured 2027-01-01 (with audio): mean IoU 0.90-0.92 on regular H6 stages, 0.73-0.83 on others, 0.45 on the quiet Otonoha show; 261229 matched all 12 worker translate slots.
- Known weak spots to review: short-dip edges are narrower than the true talk, extra low-confidence dips at song transitions, the tail (it may split end greetings into close/outro when base probes come back garbled), Himawari outro, and quiet acoustic shows.
- If you improve a heuristic, change the toolkit code, not a throwaway script, so the public repo stays reproducible.

## Default method (v3)
Reference: Himawarigumi grade, mean IoU ~0.86. Re-grade on new shows.
1. **Template walk + energy:** RMS at ~0.5 s hop. Place song blocks and talk gaps in template order. Detect `encore_call` / `end_greetings` as skip.
2. **Short VAD** (webrtcvad) on 5–45 s crops after song-like ends, to catch thin post-song sketches and refine MC edges against song beds and applause. A `post_song_sketch` gets `translate: true` only with speech-density evidence of talk.
3. **Sparse lyric probes:** tiny/base on energy-guided 20–30 s crops near soft boundaries.
   - Fuzzy-match against setlist lyric/title fingerprints, with a confidence floor.
   - Ignore prompt-hallucinated title dumps.
4. **Landmark refine:** use song hits to cut talk spans. Keep strong template/VAD slots unless a landmark clearly moves a boundary.
5. Emit candidates with confidence and limitations.

Paired MCs (two cast-group halves): one merged span or two adjacent halves are both fine.

## Fallbacks
- **Quiet acoustic shows** (energy map shows no song/talk contrast): run one whole-show faster-whisper `base` scan (int8, VAD on with min_silence ~500 ms, beam 1).
  - Songs show up as long, collapsed or repetitive segments. Talk shows up as dense short segments.
  - Mark talk from the gaps, check each boundary with a short crop, and sanity-check the song count against the setlist.
  - Add spoken lines inside song beds as short extra windows.
- **No template, normal energy:** energy/silence discovery only. Expect false islands, and review before cutting.
- Energy-only is for scaffolding experiments only.

## Blind vs graded
- **Blind:** do not read the human `show.json` segment times until candidates are written. Templates, public setlists and lyric fingerprints are allowed.
- **Graded:** after the blind write, score the translate segments (IoU, Δstart/Δend, misses < 30 s, false positives, skip discipline) into `score_vs_grade_*.json` + `REPORT_*.md`.

## Do not
- Load these heuristics into the JA→EN subtitle skill.
- Run unbounded ASR loops.
- Translate `encore_call` or `end_greetings` unless asked.
