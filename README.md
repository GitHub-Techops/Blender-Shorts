# Blender Shorts

Automated pipeline for original 45-50 s science explainer Shorts: our own script, narration in the user's
cloned voice (VoxCPM2), real 3D shots built with Blender's Python API (Cycles, OptiX), FFmpeg finishing.
Rules and conventions: `CLAUDE.md`. Progress log and video review notes: `PLAN.md`.
Audit and roadmap against `improvement.md`: `PROJECT_AUDIT.md`.

## Setup (this machine, verified 2026-12-10)

| Need | Where |
|---|---|
| Blender 5.2.0 LTS (portable) + MPFB 2 extension | `D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe` |
| VoxCPM2 venv | `D:\nanovllm-env` (model in `D:\hf-cache\hub`) |
| Python 3.11 with Pillow, numpy, faster-whisper | system Python (`faster-whisper-small` cached in `D:\hf-cache\hub`) |
| FFmpeg 8.1 | on PATH |
| GPU | RTX 4070 SUPER 12 GB: run voice and Blender one after the other, never together |

Model files are not in git. `assets/ASSETS.md` + each folder's `license.txt` list every source URL, so the
library can be re-downloaded (done once on 2026-12-10).

## Make a video

```
# 1. write videos/<topic>/script.json + research.md, get approval
python tools/make.py voice <topic> [<topic2> ...]           # voice + timeline (word times aligned to the voice)
# 2. write scripts/shots/<topic>.py (build(n, frames, quality)), check shots at full quality:
D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe -b --python scripts/render_shots.py -- <topic> <shot> [--profile hero]
# 3. render everything, assemble, QC
python tools/make.py final <topic> [<topic2> ...]
python tools/make.py qc <topic>                              # re-run QC / contact sheet / metrics alone
```

Outputs in `videos/<topic>/`: `<YouTube title>.mp4`, `upload.txt`, `qc.json`, `contact_sheet.png`,
`metrics.json`, `blend/shotNN.blend` (re-openable scene of each shot).

## Configuration

- `config/style_profile.json`: palette and concept colours, backdrop, light presets, colour management, camera
  defaults, finish (bloom, grade, vignette, grain), captions, audio targets, encode settings, 1080x1920 @ 24 fps.
- `config/render_profiles.json`: `standard` (default, every video so far), `hero` (key close-ups, not yet
  benchmarked), `smoke` (automated tests only; never shown: no low-quality previews).
- Read in code through `scripts/lib/config.py` (`config.color("light_blue")`, `config.render_profile("hero")`).

## Implemented (Phase 1 of PROJECT_AUDIT.md, 2026-12-10)

Git baseline; central style/render profiles (verified pixel-neutral); word timing aligned to the real voice;
QC with 15 checks + contact sheet from the final file + metrics; per-shot `.blend` saves.

## Limitations / next

- Camera/motion toolkit (Phase 2): `scripts/lib/camera.py`, `motion.py`, `ease.py`; see docs/CAMERA_AND_ANIMATION.md.
- Manifest-driven shots (Phase 3): fields in `script.json`, `scripts/lib/director.py`, `tools/validate_manifest.py`,
  `assets/catalog.json`; see docs/SHOT_MANIFEST.md. Complex hero shots stay custom code.
- Library (Phase 4): 4 people + silhouette, 5 environments, anatomy models, procedural microbes/DNA/neuron;
  organs, skeleton and lab/kitchen sets still missing (docs/ASSET_CATALOG.md). Workflow: docs/PRODUCTION_WORKFLOW.md.
- No music bed (decision pending). Characters: woman + older man only.
