# Production workflow (one Short, idea to upload file)

Rules live in `CLAUDE.md`; this is the order of work with the commands. One GPU job at a time.

**New Shorts render with Three.js (2026-12-23).** Step 2: `three/topics/<topic>.js`, written by `python tools/make.py scene <topic>` after the
voice (step 4), then filled in; no camera/environment manifest needed. Step 5: `python three/stills.py <topic> 1 5@.8`. Steps 6-8 are the same
commands. The Blender commands below are for older Shorts and long videos.

| # | Step | Command / file | Output | Gate |
|---|---|---|---|---|
| 0 | Review the newest finished video and the last "notes for next video" in `PLAN.md` | contact_sheet.png, key frames | fixes for this video | - |
| 1 | Script + research (28-35 s with pauses, 95-120 words, own words, watch rules) | `videos/<topic>/script.json`, `research.md` (`templates/research.md`) | approved script | **user approval** |
| 2 | Shot manifest: environment, assets, camera, motion, sfx, highlights per shot | fields in `script.json` (`docs/SHOT_MANIFEST.md`, ids in `docs/ASSET_CATALOG.md`); custom shots in `scripts/shots/<topic>.py` | | `python tools/validate_manifest.py videos/<topic>` = 0 errors |
| 3 | Missing assets | add to `assets/catalog.json`, `ASSETS.md`; downloads free CC0/CC BY only | catalog entry + preview | download asked or covered by the standing OK |
| 4 | Voice + aligned timing | `python tools/make.py voice <topic>` | `audio/`, `timeline.json` (aligned word times) | listen |
| 5 | Check shots at full quality, one by one | `blender.exe -b --python scripts/render_shots.py -- <topic> <n> [--profile hero]` | `frames/shotNN`, `blend/shotNN.blend`, `checks.json` | look at frames; checks clean or explained |
| 6 | Final render (up to 3 Blenders at once) + assembly + QC | `python tools/make.py final <topic>` | `<YouTube title>.mp4`, `upload.txt`, `qc.json`, `contact_sheet.png`, `metrics.json` | QC passes |
| 7 | Hand-off | path + `upload.txt` (title, CC BY credits) | | user uploads |
| 8 | Notes for next video | `PLAN.md` | | commit |

Re-render a single shot: delete `frames/shotNN/` and run step 5 for it; assembly (step 6) reuses the other shots.
Tests (never shown as videos): `tests/camera_moves.py`, `tests/manifest_smoke.py`, `tests/asset_previews.py`.
