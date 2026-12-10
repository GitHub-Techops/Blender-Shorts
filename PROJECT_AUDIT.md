# Project audit against `improvement.md` (2026-12-10)

> Status 2026-12-10: Phase 1 (steps 1-4) done and committed; decisions in section 4 taken as recommended
> (music undecided). Phases 2 (camera + motion), 3 (manifest-driven shots) and 4 (asset library, no downloads) done the same day. All phases complete.

Scope: read-only audit. Nothing was changed, downloaded or installed. Everything below was checked on this machine.

## 1. Environment (verified)

| Item | Found |
|---|---|
| Blender | 5.2.0 LTS portable, `D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe`, Cycles OptiX, MPFB 2 extension installed |
| GPU | RTX 4070 SUPER, 12 282 MiB VRAM, driver 621.40 |
| FFmpeg | 8.1 full build (gyan.dev), on PATH |
| Python | 3.11.9 (system) with Pillow 12.2, numpy, librosa, soundfile, jsonschema, PyYAML, torch 2.6 cu124, **faster-whisper 1.2.1 + openai-whisper** |
| Voice | VoxCPM2 in `D:\nanovllm-env` (Python 3.11.9), reference `voice/reference.wav` |
| Model cache | `D:\hf-cache\hub`: VoxCPM2, **faster-whisper-small** (already cached), Kokoro-82M, wavlm |
| Disk | D: 194 GB free of 1.4 TB (86 % used). `videos/` = 23 GB (goosebumps 12 GB incl. `old_frames/`) |
| Version control | **None** (not a git repository) |

## 2. Current architecture (end to end)

```
idea -> videos/<topic>/script.json (beats -> shots: text, visual_prompt, sound_prompt; user approves)
     -> tools/make.py voice  -> tools/voice.py (VoxCPM2 worker, one model load, cleaned to -16 LUFS, atempo 0.85)
                              -> tools/timeline.py (shot + word times, 24 fps; word times ESTIMATED by word length)
     -> scripts/shots/<topic>.py  build(n, frames, quality)  (hand-written, 330-840 lines per topic)
          uses scripts/lib/: common (paths, render setup, camera, lights, asset() credit tracking), anim (keys,
          dolly, shake, render presets), character (MPFB cast, poses, face units, arm IK, finger curl),
          room (living-room set, daylight), stage (light-blue cyclorama, key/fill/rim), xray, hand, joint,
          skin (procedural skin/fingertip/tubes), fx (chevrons, pain burst, skin flush, 3D text, mist)
     -> scripts/render_shots.py (headless, resumable per frame, per-shot render_log.jsonl, assets_used.json)
     -> [optional] tools/ltx_i2v.py (LTX-2.5 image-to-video via local ComfyUI for face/organic shots)
     -> tools/make.py final -> render + tools/assemble.py (shot clips, voice+synth SFX+room tone, sidechain,
          2-pass loudnorm -14 LUFS, bloom/grade/vignette/grain, ASS captions, x264 CRF 18)
          -> "<YouTube title>.mp4" + upload.txt (credits from tools/credits.py) -> QC (duration, LUFS, black, size)
Live mode: scripts/live_bridge.py + tools/send.sh (visible Blender, step scripts via live/inbox).
```

Five videos built: knuckles, wrinkles, goosebumps, papercut (finished), **brainfreeze in progress**
(7 of 13 shots have final frames, shot 5 partial 23/85; LTX clips swapped into shots 1, 2, 7, 13).

## 3. What already exists (keep, do not rebuild)

- Voice stage (VoxCPM2, batch, resumable, cleaned/levelled). Narration already drives shot timing.
- Resumable single-shot rendering, per-shot timing log, automatic credit tracking that **stops the build on an
  unknown licence**; `ASSETS.md` + `licenses.json` + per-folder `license.txt`.
- FFmpeg finishing: loudness, sidechain ducking, synth SFX library (16 effects + room tone), captions with
  safe placement, grade, upload notes. Intermediate `work/picture.mp4` (CRF 12) + `work/mix.wav` act as a master.
- MPFB character system (CC0): a woman (custom tee) and an older man; poses, ARKit-style face units, arm IK.
- Science visuals: x-ray skin/bone/glow materials, light-blue cyclorama + 3-point studio lights, procedural skin
  cross-section, fingertip with wrinkles, nerves, chevrons, pain burst, skin flush, 3D text, mist.
- Anatomy/props (CC BY): hand skeleton+skin, textured hand, finger cross-section, skin diagrams x2, follicle,
  skull, brain, living room, wall clock, cat. HDRI noon_grass (CC0). Montserrat (OFL).
- Render presets in one place (`anim.QUALITY`), colour management chosen (Khronos PBR Neutral, documented).
- Process discipline: review-last-video notes in PLAN.md, genre studies, per-video build notes.

## 4. Conflicts between `improvement.md` and the current project rules (need your decision)

| # | improvement.md | Current rule (CLAUDE.md / your past decisions) | My recommendation |
|---|---|---|---|
| C1 | 45-50 s Shorts | Scripts 25-45 s; finished videos 33-39 s | Move the target to 45-50 s for new scripts |
| C2 | 30 fps | 24 fps everywhere | Keep 24 (cinematic, 20 % fewer frames to render); make it a profile value |
| C3 | `preview` render profile, "keep previews lightweight" | **No low-quality preview stage; never show low-quality renders** (you, 2026-12-09) | Keep your rule. Profiles = `standard` + `hero`; a tiny `smoke` profile only for automated tests, never shown |
| C4 | Start with EEVEE, Cycles selectively | Cycles chosen after a benchmark (4-8 s vs EEVEE 14 s per still) | Keep Cycles; EEVEE stays an option in the profile |
| C5 | 12 camera moves incl. orbit, truck, pan | Genre look: straight dolly, no orbit, no sideways drift | Build all moves as a library, but the style profile defaults to dolly-first; orbit only for "show a mechanism" shots |
| C6 | Separate master + upload encode | One full-quality file, no separate upload copy (you) | Keep one file; keep `work/picture.mp4` + `mix.wav` as the master (already there) |
| C7 | Background music | None today | Add a quiet music bed only if you want it (needs a CC0 source = a download, or a synthesized pad) |
| C8 | Captions: highlight key words | Small white sentence-case, 2-3 words | Add an optional highlight colour for 1-2 words per video, off by default |

## 5. Gap report

### Already exists (meets the spec)
Narration-first timing; resumable single-shot render; licence tracking + credit gate; loudness normalization;
captions with safe area; SFX on key words + room tone; x-ray/anatomy material kit; 3-point studio lighting;
colour-management choice; one-GPU-job-at-a-time discipline; review notes per video.

### Needs improvement
| Area | Issue found | Fix (small) |
|---|---|---|
| Word timing | `timeline.py` spreads words by length (no aligner) -> captions/SFX can drift | Align with **faster-whisper small (already cached, no download)**; keep the estimate as fallback |
| Style | Colours, light presets, grade, caption style hard-coded in 5+ files (`stage.LIGHT_BLUE`, `papercut.BLUE`, `assemble.GRADE`...) | `config/style_profile.json`, read by the libs with today's values as defaults (zero visual change) |
| Render profiles | `anim.QUALITY` in code; stale comments (PLAN/assemble still say "75 %", code is 100 %) | `config/render_profiles.json` + `--profile`/`--samples` override; fix stale comments |
| Camera | Only `dolly` + `shake`; per-shot code builds cameras by hand | `scripts/lib/camera.py` with the move set, easing, overshoot, static option, speed ramp |
| Object motion | Scattered (fx chevrons, skin grow/shrink, per-shot code) | `scripts/lib/motion.py` presets with duration/intensity/direction/easing |
| Reuse across topics | brainfreeze imports `shots/knuckles.py` and `shots/papercut.py` | Promote shared pieces (woman setup, BLUE, key light) into `lib/` |
| QC | duration, LUFS, black frames, size only | + resolution/fps/audio stream, true-peak/clipping, silence, missing frames, caption overflow, decode check, **full-quality contact sheet** of the final |
| Recoverable scene | Shots rebuilt from code (deterministic) but no .blend saved | Save `videos/<topic>/blend/shotNN.blend` after each build (cheap) |
| Asset metadata | ASSETS.md is a log; no per-asset scale/axis/rig/limitations | `assets/catalog.json` + generated `docs/ASSET_CATALOG.md` |
| Automatic whoosh | assemble adds a whoosh on **every** cut | Only on motivated transitions (manifest `transition`) |

### Missing
| Area | Spec section | Note |
|---|---|---|
| Structured shot manifest + schema + validator | §11 | Extend the existing `script.json` (no new format): optional per-shot `environment, assets, character_action, expression, camera, motion, lighting, transition, speed_ramp, sfx, caption_highlight, notes, status` |
| Manifest-driven shot builder | §12 | `lib/director.py`: builds standard shots from the fields; topic `.py` overrides only custom shots (hybrid, so old videos keep working) |
| Research / fact-check record | §15 | `videos/<topic>/research.md` (claims, sources, "simplified" flags); `script.json.sources`; final stage warns if absent |
| Test scene | §12 | One character + one environment + one prop + one camera move + export, run as a smoke test |
| Production metrics | §16 Phase 5 | `videos/<topic>/metrics.json` from logs (voice/build/render/assemble time, reused vs new assets, manual fixes) |
| No-caption review render | §10 | Flag on assemble (one extra encode) |
| Characters: male adult, child, scientist, anatomy body, silhouette | §3 | Male/child: **MPFB, CC0, no download**. Scientist: no lab coat in MPFB packs -> procedural coat or a CC0 download (ask). Silhouette: procedural |
| Action library / mocap | §3 | `assets/mocap/` empty. CMU mocap is free incl. commercial (download, ask later). Meanwhile: posed key libraries via IK |
| Environments: kitchen, lab, bedroom, body interior, bloodstream, cellular, nature, space | §4 | Body interior / bloodstream / cellular / space / studio can be **procedural**; kitchen/lab/bedroom need CC0 models (Poly Haven) later |
| Organs: heart, lungs, stomach, liver, kidneys, skeleton; cells, bacteria, virus, DNA | §5 | Cells/bacteria/virus/DNA/molecules: procedural. Organs/skeleton: downloads (BodyParts3D, CC BY, 136 MB, was approved-then-deferred) |
| Version control | §12 safety | No git; one bad edit to a lib can silently break old videos |

### Not currently worth implementing
- Restructuring into `projects/<id>/research|script|audio|...` (the `videos/<topic>/` layout works; only add `research.md`, `blend/`, `metrics.json`).
- A Blender MCP server or second control path (headless scripts + live bridge are reliable).
- Switching to EEVEE, H.265 or 30 fps (see C2/C4).
- Downloading a large asset catalog up front: add per topic.
- Rewriting the five existing shot files into manifests.

## 6. Risks spotted
- **No git**: high risk now that libs are shared by 5 videos.
- **Disk**: frames are uncompressed PNG (~6 MB each). 194 GB free. Finished videos keep `frames/`, `old_frames/`,
  `frames_preview/`, `work/` (about 20 GB reclaimable once you confirm the finals are safe). Not deleted.
- **LTX-2.5 licence for monetized use is still unchecked** (PLAN.md note). Should be verified before brainfreeze ships.
- Dead code paths: `render_shots.py --preview` and `assemble.py --preview` remain although the stage was removed.
- Older `render_log.jsonl` rows (knuckles, wrinkles) lack `mode`; metrics tooling must tolerate that.

## 7. Proposed implementation order (smallest safe steps, each tested before the next)

Phase 1: foundation, no downloads, no visual change to existing videos
1. `git init` + `.gitignore` (frames, renders, work, audio, `_downloads`, large assets). Commit the current state.
2. `config/style_profile.json` + `config/render_profiles.json`; libs and assemble read them, defaults = today's values.
   Test: re-render one existing frame, pixel-diff against the old frame (must be identical).
3. Word alignment with cached faster-whisper in `timeline.py` (fallback to estimate). Test on papercut audio,
   compare caption timings.
4. QC upgrade in `make.py` + full-quality contact sheet of the final + per-shot `.blend` save + `metrics.json`.
   Test on the papercut final.

Phase 2: camera and motion toolkit
5. `lib/camera.py` (push-in, pull-back, optical zoom, orbit/arc, truck, pedestal, tilt, follow, top-down, POV,
   macro dive, reveal-around-occluder; easing, overshoot, static fallback, speed ramp) + `lib/motion.py` presets.
   Test: one short full-quality clip per move on the cyclorama, shown as a contact sheet.

Phase 3: manifest-driven shots
6. Manifest fields in `script.json` + `templates/shot_manifest.schema.json` + validator; `lib/director.py` builds
   standard shots; topic `.py` keeps custom shots. `research.md` template.
7. Smoke test scene (woman + cyclorama + procedural prop + push-in + export).
   Then make video 6 (45-50 s) with it and log metrics.

Phase 4: assets, per topic and with your approval
8. MPFB male adult + child (no download). Procedural: cells, bacteria, virus (labelled illustrative), DNA,
   silhouette, bloodstream, cellular world, space. Downloads only when a topic needs them (asked each time).

Docs at the end of each phase: README (setup/run), `docs/ASSET_CATALOG.md`, `docs/CAMERA_AND_ANIMATION.md`,
`docs/PRODUCTION_WORKFLOW.md`, CLAUDE.md updated.

## 8. Decisions needed before starting
1. C1-C8 above (especially duration 45-50 s, keep 24 fps, keep the no-preview rule, music yes/no).
2. OK to `git init` this folder (frames/assets ignored)?
3. Finish brainfreeze first with the current pipeline, or start Phase 1 now and finish it afterwards?
