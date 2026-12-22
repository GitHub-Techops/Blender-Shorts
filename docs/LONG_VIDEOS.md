# Long videos (16:9, 8-9.5 min), since 2026-12-20

An episode is a row of chapters, and each chapter is built exactly like a single-set Short (one `build_world()`, one
camera path, resumable frames), in landscape. `tools/make_long.py` runs the stages and joins the chapters.

| | Shorts | Long |
|---|---|---|
| Folder | `videos/<topic>/` | `longs/<episode>/<episode>_chNN/` |
| Format | 1080x1920, 45-50 s | 1920x1080, 480-570 s |
| Settings | `style_profile.json`, `render_profiles.json` | the same + `config/format_long.json` on top (automatic for any `longs/` path) |
| Narration rules | `narration_style.json` | `narration_style_long.json` |
| Captions | burned in | `subtitles.srt`, uploaded in Studio |
| Thumbnail | separate `thumbnail.jpg`, attached while uploading | custom 1280x720 `thumbnail.jpg` |

`world_cam` `size` is a share of the frame's SHORT side: the height in a long video, the width in a Short.

## Steps

1. Story: `longs/<episode>/script.md` (format at the top of `tools/make_long.py`), `research.md`, `episode.json`.
   `python tools/make_long.py check <episode>`. Show the user; wait for approval.
2. `make_long.py init <episode>` writes each chapter's `script.json`. Editing script.md and running init again keeps
   the planned shots of every beat whose narration did not change.
3. `make_long.py voice <episode>` (all chapters in one model load).
4. **One chapter first**: plan its shots, write `scripts/shots/<episode>_chNN.py` (shared set and cast in
   `scripts/shots/<episode>_set.py`), `make_long.py final <episode> N`, and show it before building the others.
   Cameras and sounds live in `longs/<episode>/plan.py` (one `C(...)` per beat, `R(...)` = reframe on a word);
   `make_long.py plan <episode>` merges them into script.json. Template: `longs/lightning/plan.py`.
5. The other chapters, then `make_long.py join <episode>`.
6. Hand-off: `<YouTube title>.mp4`, `upload.txt` (chapter times, credits), `subtitles.srt`, `thumbnail.jpg`.

## What makes a good long topic for this pipeline

Render time is not the limit; scene code is (a 45 s Short takes 600-1,100 lines). So: ONE place, TWO people, ONE
clock, with x-ray parts on the light-blue stage. Avoid topics that need a new set per chapter (history, travel, lists).

`python tests/long_smoke.py` tests the whole chain with stand-in audio and test-quality frames.

## Learned on 'lightning' (first episode)

- Check frames before the long render: 6-7 full-quality frames per shot tiled into one sheet shows almost every fault.
- Poses interpolate from the last key: `person.freeze(f)` before the next pose, also for props (a bowl needs its hold key).
- `reach()` moves the wrist; the hand is 12-18 cm longer. Move park <-> stage only with `cut=True` (the two frames around
  a cut render without motion blur: scene["cut_frames"]).
- `outdoor.pbr_material(tint=)` is (hue, saturation, value), hue 0.5 = unchanged. AgX turns strong coloured glow white.
- Sound beds are pad_dark / pad_warm / rain / birds in tools/assemble.py. Thumbnail 16:9: `scripts/thumbs/lightning_*.py`.
