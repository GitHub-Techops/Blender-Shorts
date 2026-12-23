# Shot manifest (Phase 3)

`videos/<topic>/script.json` is both the script and the shot list. Old scripts stay valid: every manifest field
is optional. Schema: `templates/shot_manifest.schema.json`. Asset ids: `assets/catalog.json`.

## Who builds a shot
- A shot with any of `environment`, `assets`, `camera`, `motion` (and no `"custom": true`) is built by
  `scripts/lib/director.py`: no topic code needed.
- Otherwise (or `"custom": true`) `scripts/shots/<topic>.py` builds it, as in videos 1-5. Mix freely: use the
  director for simple studio/prop shots and custom code for complex hero shots (x-ray hands, fluid, faces).
- Timing never lives in the manifest: `tools/timeline.py` cuts shots on the real voice (aligned word times).

## Shot fields
```json
{"text": "Blood rushes to your muscles.",            // exact slice of the beat narration (validated)
 "purpose": "mechanism",                             // hook question explain mechanism reveal payoff close transition
 "environment": "env_studio_neutral",                // catalog environments with status available
 "environment_params": {"color": "signature_blue"},  // palette key or concept (config/style_profile.json)
 "lighting": "body_interior",                        // studio_soft dramatic lab_clean macro body_interior nature_day night
 "assets": [{"id": "bio_red_blood_cell", "name": "cells", "location": [0,0,0], "rotation": [0,0,0], "scale": 1,
             "material": "xray"},                    // xray, bone, glow_magenta/red/blue
            {"id": "human_female_adult", "name": "woman", "action": "stand", "expression": "surprised"}],
 "subject": "cells",                                 // what the camera frames (default: first asset; "*" = all)
 "camera": {"move": "push_in", "start": "medium", "end": "close_up", "easing": "in_out",
            "ramp": "fast_then_slow", "overshoot": 0.05, "static": false, "dof": 2.8, "lens": 50,
            "direction": [0, -1, 0.12], "params": {}}, // moves + params: docs/CAMERA_AND_ANIMATION.md
 "motion": [{"target": "cells", "preset": "hover", "start": 0, "end": 1, "params": {"amplitude": 0.03}}],
 "sfx": [{"sfx": "pop", "word": "rushes"}, {"sfx": "shimmer", "at": 0.3, "offset": -0.1, "gain_db": -10}],
 "caption_highlight": ["muscles"],                   // 1-2 words drawn in the highlight colour
 "transition_out": "whip_pan",                       // whoosh only on whip_pan / push_through / scale_match
 "render_profile": "hero", "simplified": true, "notes": "", "status": "draft"}
```
Characters: shot sizes are body regions (wide = full body, medium = waist up, close_up = head and
shoulders, extreme_close_up = face); default camera direction per environment (catalog `camera_direction`).
`action` stand (arms hanging) | sit (living room seat) | pose:<MPFB pose>; `expression` neutral surprised scared
confused happy pain (ARKit face units, subtle by design).

## Sound and captions (tools/assemble.py)
- `sfx` cues land on the aligned start of `word` (or `at` a fraction of the shot), added to `sfx.json` cues.
- If any shot has `transition_out`, whooshes follow the manifest; otherwise the legacy whoosh-on-every-cut.
- `caption_highlight` colours those words (captions.highlight_color). Videos without it are byte-identical.

## Commands
```
python tools/validate_manifest.py videos/<topic> [--strict]   # before voice and before rendering
blender.exe -b --python scripts/render_shots.py -- <topic> [shots...]   # director or custom, per shot
python tests/manifest_smoke.py                                 # end-to-end test (renders/tests/manifest_smoke)
```
The director writes camera/framing check results per shot to `videos/<topic>/checks.json`.

## Adding to the library
- New prop: add an entry to `assets/catalog.json` (`loader: gltf`, `path`, `size_m`, `rotation_fix`,
  `license_key`) and its row in `assets/ASSETS.md`. Procedural: a function in `director.PROCEDURAL`.
- New environment: a function in `director.ENVIRONMENTS` + catalog entry with `license_key`.
- New lighting: a preset in `config/style_profile.json` `lighting`.

## Watch and sound fields (2026-12-23, required for new Shorts)

| Field | Where | Meaning |
|---|---|---|
| `face` | shot | true when a readable face is on screen (one needed within 3 s) |
| `view` | shot | `action` (default) or `cutaway` (diagram, x-ray, macro) |
| `pause_after` | beat | seconds of silence after the line; the last shot of the beat runs on |
| `story.rising`, `story.loop`, `story.no_face` | script | danger steps; last picture into frame 1; why there is no face |
| `sound` | script | `{"bed": "tension", "stops": [{"word": "Rude", "seconds": 1.1}], "bed_end": "freed"}`; `word#2` = second use |
| `sfx[].gain_db` | shot | with a `sound` block: relative to the voice (0 = as loud) |
| `renderer`, `frames_dir`, `thumbnail` | script | Three.js videos only |

Sounds made for this: squelch, suction, suction_pop, water_rush, bubbles, impact, riser, mud_step, grind, lock.
