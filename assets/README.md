# Assets

- `hkt48/` — glossary, cast index, stage templates, and curated source notes for HKT48 subtitling
- `skills/` — reusable workflow guides (Japanese-audio→English ASS pipeline; idol-show subtitle review; idol-show talk-segment finder)
- `subs-pipeline/` — lessons, toolkit README, and `bin/subs` for the shared `subs` CLI (the runnable Python package is the live toolset)
- `scripts/` — runnable pipeline primitives (ASR, cue build, QC, ASS write) called by `subs`; public mirror of the live toolset

Published stage ASS files live under `shows/stages/[year]/` at the repo root. Other completed deliverables will use `subs/[type]/[year]/` (year optional when a type has no yearly split). Media is not stored in git.
