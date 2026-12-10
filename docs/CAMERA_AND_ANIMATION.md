# Camera and animation toolkit

Libraries (run inside Blender): `scripts/lib/camera.py`, `scripts/lib/motion.py`, `scripts/lib/ease.py`.
Test reel: `blender.exe -b --python tests/camera_moves.py` then `python tools/test_sheet.py camera`
-> `renders/tests/camera_reel.mp4` + `camera_sheet.png` (one 1.5 s full-quality clip per move).

## Camera rule for this channel
Straight dolly first (push-in, hold, eased pull-out). Orbit/arc only to show a mechanism from several sides.
Every move needs a reason: reveal, follow, compare, emphasise, explain scale, transition. Keep diagrams and
complex mechanisms on a stable camera (`static=True`).

## Rig
```python
from lib import camera
rig = camera.Rig.create(location=(0, -6, 1.2), target=(0, 0, 1.2), lens=50)   # camera + aim empty
camera.frame(rig, subject, size="medium", direction=(0, -1, 0.12))               # place by shot size
rig.dof(fstop=2.0)                                                               # optional depth of field
```
Shot sizes (share of the frame WIDTH filled by the subject's bounding sphere): extreme_wide 0.18, wide 0.35,
medium 0.6, close_up 0.95, extreme_close_up 1.7. Portrait frames: the width is the narrow side.
`measure="extent"` (frame, dolly) uses the longest box side instead of the bounding sphere (tighter for boxy
subjects; the director uses it). People in manifests are framed by body region (docs/SHOT_MANIFEST.md).

## Moves `camera.<move>(rig, f0, f1, ..., easing="in_out", ramp=None, overshoot=0.0, static=None)`

| Move | Key parameters | Use |
|---|---|---|
| `hold` / `static` | none | diagrams, mechanisms, the static option of any shot |
| `push_in` | `end_size`+`subject`, `distance` or `factor` (0.6) | emphasise a detail, lead into a reveal |
| `pull_back` | same, `factor` 1.7 | reveal context after a close-up |
| `zoom` | `lens` or `factor` (2.0), log-interpolated | optical zoom, camera fixed; use sparingly |
| `orbit` | `degrees`, `elevation`, `distance_factor` | show a mechanism from several sides |
| `truck` | `distance` (+ right) | lateral move, framing kept |
| `pedestal` | `height` | rise/sink between layers |
| `tilt` / `pan` | `degrees` (+ up / + right) | reveal height / sweep, camera stays |
| `follow` | `subject`, `offset`, `pan_only` | track a moving subject (constraints, range-limited) |
| `top_down` | `subject`/`point`, `size`, `rotate`, `push` | processes, layouts, comparisons |
| `pov` | `points` (path), `look_ahead`, `lens` | enter a mouth, pipe, vessel, room |
| `macro_dive` | `depth`, `lens_factor`, `through` | normal view -> microscopic/internal |
| `reveal` | `occluder`, `side`, `distance` | slide past a foreground object |
| `move_to` | `loc`, `target`, `lens`, `arc` | generic end pose |

`camera.move(rig, "push_in", f0, f1, **params)` takes a move by name (for manifests).

Options on every move:
- `easing`: linear, in, out, in_out, smooth, smoother, expo_in, expo_out, back_out.
- `ramp`: speed ramp, `fast_then_slow`, `slow_then_fast`, `slow_fast_slow` or (t, u) points. The move keeps its
  frame range, so narration timing stays authoritative; the important moment should land in the slow part.
- `overshoot`: 0.02-0.05 = a weighty stop that settles back.
- `static`: True/"start" or "end" holds that pose. `BS_STATIC_CAMERA=1` makes every move static.
Moves bake one key per frame starting from the pose at f0, so they chain (push-in, then hold, then pull-back).

## Checks `camera.check(rig, subjects, f0, f1, ignore=(...), allow_crop=(...))`
Returns warnings (empty = fine): subject centre behind the camera or outside the safe area, most of the subject
out of frame (close-ups: put the subject in `allow_crop`), **subject occluded** by another object, **frame
corner sees past the set** (edge/backside showing; `set_edges=False` for open skies), camera grazing geometry
(clipping). Verified on the test set: it caught a pillar blocking the subject and a 70-degree orbit that
showed the backdrop's edge.

## Object motion `motion.<preset>(obj, f0, f1, ...)`
turntable, spin (`ramp`), gear (`ratio`), open_close (hinge), hover, bounce (`height`, `bounces`, `decay`),
drop (constant acceleration + squash), orbit_around, wiggle/vibrate, scale_pop (`overshoot`), inflate,
breathe/expand_contract (lungs), pulse/heartbeat (`bpm`, lub-dub), follow_path (curve), flow_along_path
(stream of copies one way along a curve: blood cells; no motion-blur streak on wrap), explode/assemble,
fade (dissolve via object alpha, Cycles + EEVEE), reveal (pop + fade), emit (particles of an instance object).
`motion.animate(obj, "pulse", f0, f1, **params)` by name; `motion.path_curve(name, points, bevel)` makes paths.
All presets work relative to the object's state at f0 and expose duration, intensity, direction and easing.

## Science discipline
Gravity falls use u^2 (plausible); glow, colour and arrows are illustrative and follow
`style_profile.json` concept_colors; generic cells/bacteria/viruses must not imply a specific organism.
