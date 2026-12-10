# Research: <YouTube title>

Topic folder: `videos/<topic>/`. Written with the script (step 1) and shown to the user with it.
QC (`tools/qc.py`) fails a video without this file. One row per claim the narration makes; numbers must
match the script word for word.

## Claims

| # | Claim as narrated (beat / shot) | Source (URL, publisher, date) | Confidence | Simplified? |
|---|---|---|---|---|
| 1 | "..." (beat 0, shot 1) | https://... (NIH / Mayo Clinic / peer-reviewed paper; avoid blogs) | high / medium | no / yes: see below |

Prefer primary or medical sources (NIH, NHS, Mayo Clinic, review papers, university pages). Two sources for any
number. If a claim is contested, say "about", "can", "up to", or drop it.

## Simplifications in the visuals

- Shot N: what the picture shows vs. reality (e.g. "nerve signal drawn as a glowing pulse; real signals are
  electrochemical"; "cells not to scale"). Mark these shots `"simplified": true` in script.json.

## Fiction / speculation

- Hypothetical scenarios ("What if...") are marked "(fiction)" in the title (CLAUDE.md).

## Not said (cut for accuracy)

- Claims considered and dropped, with the reason.
