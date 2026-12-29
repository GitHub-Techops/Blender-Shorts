# CLAUDE.md: Blender Shorts

Claude builds **real 3D** explainer YouTube Shorts, rendered with **Three.js** since 2026-12-23 (before that, and for long videos:
Blender, headless, Python `bpy`), in the genre of
youtube.com/@zackdfilms: realistic-proportioned 3D people, bright clean sets, glowing x-ray cutaways, a slow
dolly camera, calm "If you... / When you..." narration in the channel's soft narrator voice (VoxCPM2).

Successor of `D:\AI\Villageentity` (AI-video approach, stopped 2026-12-09). Reuse ideas and code from there by
copying, never by importing.

## Rules

- Build step by step. Do not build everything at once: one topic, the assets it needs, one video, then review.
- Only free assets with a clear license (CC0 preferred; CC BY needs credit in the video description).
  Record every asset in `assets/ASSETS.md` (source URL, license, size, used in). No account-only or paid assets.
- **Everything goes on D:, never on C:** (user, 2026-12-29): downloads, caches, temp files, installs and projects. Before a tool downloads, check
  where it saves (Epic launcher vault, Fab cache, Hugging Face, pip, browser) and point it to D: first; if that is not possible, ask.
- **Store downloads (Fab and similar) are done by Claude with Claude in Chrome** (user, 2026-12-29), for items the user picked: add to library,
  start the download, save on D:. The user signs in themselves; never type passwords, never pay.
- **Ask before every download**, with file name, source and size. Ask before installing Blender extensions.
- Same topics as the genre leader are fine; scripts, characters and look are our own (no copying his wording,
  fiction plots, characters or branding). Entertainment first; fiction gets "(fiction)" in the title.
- Everything runs locally. One GPU job at a time (RTX 4070 SUPER 12 GB, 32 GB RAM): TTS and Blender never
  render at the same time.
- **The user uploads the videos themselves** (2026-12-09). Claude's job ends with the finished video named exactly
  like its YouTube title (`videos/<topic>/<YouTube title>.mp4`) plus `upload.txt` (title, CC BY credits). Don't upload
  unless the user asks for it in that message.
  Deliver one .mp4 only: no 2 s pause at the start, no Veyra copy (user, 2026-12-22; that tool is deleted).

## Machine and tools

- Blender 5.2.0 LTS portable: `D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe` (Cycles OptiX on the GPU,
  EEVEE, Rigify, FBX/glTF/BVH importers). Run headless: `blender.exe -b <file> --python <script>`.
- Voice (user, 2026-12-11): VoxCPM2 in `D:\nanovllm-env`. `voice/reference.wav` = the designed "soft intimate" narrator
  voice (`voice/design/untouched/3_soft_intimate.wav`, used untouched) + its transcript `voice/reference.txt`
  (continuation cloning). Takes stay as the model speaks them: no tempo change, no de-ess/compression; only the
  crisp treble of `voice/treble_target.wav` (the user's recording) is restored by one EQ (`tools/voice_match.py`).
  The user approved exactly this sound (2026-12-11, `voiceover_soft_voice_EQ_only.wav` = the voice.py defaults);
  `tools/voice_crisp.py` (heavier treble/sibilant matching) is NOT used unless asked.
  It speaks ~3.6 words/s: a 28-35 s video needs ~100-125 words. Old voice: `voice/reference_old.wav`.
- FFmpeg 8.1 on PATH. Python 3.11.

## Layout

```
assets/     characters anatomy hdri models textures mocap earth sfx   (reusable library) + ASSETS.md
config/     style_profile.json (palette, lights, camera, finish, captions, audio, encode, 1080x1920 24 fps)
            render_profiles.json (standard = every video so far, hero, smoke = tests only, never shown)
scenes/     reusable .blend building blocks (character rigs, sets, x-ray materials)
scripts/    render_shots.py, shots/<topic>.py, lib/ helpers (config, anim, common, stage, xray, fx, effects, skin, ...)
videos/     <topic>/ script.json, research.md, timeline.json, frames/, blend/, audio/, "<YouTube title>.mp4",
            qc.json, contact_sheet.png, metrics.json
three/      Three.js renderer: lib/ (engine, topic, outdoor, people, face, hair, world), topics/<topic>.js, render.py, stills.py
unreal/     Unreal 5.9 + MetaHuman renderer (first film: dust_wall): read unreal/README.md; only with "renderer": "unreal"
tools/      make.py (stages), new_scene.py (make.py scene), three_lite.py (light plants), render_parallel.py (up to 3 Blenders at once), voice.py, timeline.py + align.py (word timing), assemble.py, qc.py, credits.py
            validate_manifest.py, test_sheet.py, stills.py (full-quality check frames of chosen shots, ~1.5 min)
            shared acting, fire, smoke, signs, clouds: scripts/lib/story.py; thumbnail hero for any topic: scripts/thumbs/scene_hero.py
templates/  shot_manifest.schema.json, research.md
docs/       PRODUCTION_WORKFLOW.md, SHOT_MANIFEST.md, ASSET_CATALOG.md (generated), CAMERA_AND_ANIMATION.md
tests/      camera_moves.py, manifest_smoke.py, asset_previews.py (full-quality test renders, never shown as videos)
```

Git (since 2026-12-10) tracks code, config, docs and the small per-video text files; frames, audio, videos and
model files are ignored (`.gitignore`). Commit after each working step. Never link real folders (assets/,
videos/) into temp dirs or worktrees: a junction + `git worktree remove --force` wiped assets/ once.

## Look (measured from the genre, see PLAN.md)

- **Outdoor videos only** (user, 2026-12-17). Start every set from the outdoor kit (`three/lib/outdoor.js`; Blender: `scripts/lib/outdoor.py`; `outdoor.build(kind)`:
  park, backyard, street, city, forest, beach: real PBR ground with 3D grass, matching daylight HDRI whose horizon the
  ground fades into, Poly Haven trees/shrubs/props). Add topic hero models on top; never primitives. New CC0 kit
  items: `python tools/polyhaven_get.py model|hdri|texture <id> ...`. Check a set with `tests/outdoor_kit.py`.

- Camera rhythm (2026-12-15, measured on a genre leader's Short, reference/IrsHFsVhL8o/breakdown.md): the camera
  is almost never still and re-frames on every 2-4 word phrase (~1.2 s): shot size, angle and push/pull alternate,
  and the frame shows the noun being spoken (register an anchor for each one and use world_cam `reframe`).
  lib/world.py does the automatic part (config camera.rhythm).
- Camera: straight slow dolly in, hold, eased pull-out. No sideways drift; orbit/arc only when a shot must show a
  mechanism from several sides (user, 2026-12-10). Motion transitions
  (zoom-through, whip pan); hard cuts only about 1 in 7.
- Signature light-blue background for cutaways; bright daylight sets.
- X-ray: skin or object turns translucent, the part that matters glows magenta, red or blue; yellow arrows.
- Camera finish: soft lens, bloom on bright spots, vignette, light grain, motion blur on fast moves.
- Narration at the voice's own pace (about 3.6 words per second, no slowing down); captions small white sentence-case, 2-3 words, lower-middle,
  never joining two sentences.
- Dense sound: room tone everywhere, effects landing on key words. Every new script has a `"sound"` block (`tools/sound_design.py`):
  effects are levelled against the voice (gain_db 0 = as loud as the narrator, -6 clear, -12 background), a tension bed climbs, goes
  dead silent on the best joke (`stops`) and resolves at `bed_end`. QC fails if effects cannot be heard.

## Making a new video (the working pipeline, 2026-12-09)

Read `PLAN.md` (progress log) and copy the newest finished videos as templates:
`videos/<topic>/script.json` + `sfx.json`, and `scripts/shots/<topic>.py`. Uploaded videos' folders are deleted
(user, 2026-12-17: keep videos/ clean); the 16 videos up to stitches live in git tag `old-videos`
(`git show old-videos:videos/stitches/script.json`) (`build(n, frames, quality="final")`,
reusing `scripts/lib/*`: hand, joint, room, skin, xray, character, anim, stage, common).

0. **Review the last video** (user rule): watch the newest finished video (`videos/<topic>/<YouTube title>.mp4`) (contact sheet + key frames), read the
   latest "notes for next video" in PLAN.md, and make the new video fix them. After each video, log its own notes.
1. **Script**: first read `config/narration_style.json` (the channel's funny narration style, user, 2026-12-12; every new
   video uses it, `make.py voice` checks it). Then write `videos/<topic>/script.json` (28-35 s, 100-125 words from 2026-12-23, our own words) and `research.md`
   (each claim, its source URL, what is simplified). Show both; wait for the user's approval.
   Several scripts can be approved as one batch (the channel posts 4 a day).
   **Cast** (user, 2026-12-15): run `python tools/cast.py videos/<topic>`: one man and one woman at random from the
   downloaded roster (`scripts/lib/people.py`: nathan, manuel, mike / carla, claudia, sophia, rosalynx; never the previous
   Short's pair) into script.json `roster`; topic modules load them with `people.load(key)`. Character downloads only
   after the user picks them.
   **Length and shape** (user, 2026-12-23, from Studio retention; a test over the next 8-10 Shorts, then compare views and
   % viewed with the 45-50 s ones): danger visible in the first 2 s; 0:04-0:12 stays in the action (no numbers or diagrams);
   end right after the answer with one gag, no extra safety tips. Older scripts keep their own `target_seconds`.
   **Watch rules** (user, 2026-12-23: "every new video comes up with the same"; checked by `tools/watch_rules.py` inside the
   validator, numbers in config/narration_style.json "watch"; template: `videos/tidal_mud/script.json`). 95-120 words plus pauses.
   - A readable, frightened face within 3 s (`"face": true` on the shot); frame 1 is already moving.
   - The danger climbs in every action shot (`story.rising`, 3+ steps), e.g. the tide comes closer each time.
   - No diagram, x-ray or macro before 10 s (`"view": "cutaway"`), never more than 6 s of them in a row, a body part in the picture.
   - People act: they fall, grab, pull, shout; bystanders react too. Never just stand.
   - After the payoff beat at most 14 words: one gag. No gag straight after a line about people dying.
   - The last picture leads back into frame 1 (`story.loop`). `pause_after` (0.35-0.9 s) on 2+ beats lets the action land.
   **Hook from the story** (2026-12-15, from the channel's Studio analytics: explainers stall at ~1K views because
   only ~50-60 % stay past the swipe and retention falls hard from 0:04 to 0:17): give script.json a `story` block
   (situation, object, secret / instinct, payoff_beat, hook_anchor), run `python tools/hook.py videos/<topic>` for
   hook lines built from it, and pick or rewrite one. The validator enforces the hook rules
   (config/narration_style.json "hook"): first fact by ~6 s (hook beat ≤ 22 words), the hook names the object,
   frame 1 shows that object close and already moving, shot 1 opens on a cut.
2. **Shots, Three.js (default)**: give each shot its text, visual_prompt, sfx, caption_highlight, face / view fields, run
   `python tools/validate_manifest.py videos/<topic>`, voice it, then `make.py scene <topic>` and fill in every shot function.
   **Shots, Blender only** (older Shorts, long videos): add manifest fields to each shot in `script.json` (environment, assets from `assets/catalog.json`,
   camera, motion, sfx, caption_highlight, transition_out; see `docs/SHOT_MANIFEST.md`): `lib/director.py` builds
   those. Only shots the director can't do go in `scripts/shots/<topic>.py` (`"custom": true`).
   **Story topics in one place use single-set mode** (`"world"` in script.json, `world_cam` per shot,
   `build_world()` in the topic module, `lib/world.py`): one scene, one continuous camera path, no hard cuts
   (see docs/CAMERA_AND_ANIMATION.md; first used for `sneeze`, 2026-12-10). Load every asset
   through `common.asset()` so credits are tracked. Run `python tools/validate_manifest.py videos/<topic>` before
   voicing and rendering.
   **Effects** (user loved power_line_v2, 2026-12-22): glowing rings, bouncing sparks, lightning, see-through clothes with
   current, glass people come from `scripts/lib/effects.py`. Sparks, arcs and lens pushes go in `def effects(w):` of the topic
   module (called after the camera path is baked). Example and test: `tests/effects_kit.py`.
3. **Stages** (one kind of GPU job at a time; each is resumable):
   - `python tools/make.py voice <topic> [...]`: VoxCPM2 loads once for all topics, then builds `timeline.json`
     with word times aligned to the real voice (faster-whisper small, CPU, cached; falls back to an estimate).
   - Three.js: check shots with `three/stills.py`, then `python tools/make.py final <topic>` (about 8 min in all).
   - Blender only: check shots at FULL quality: render one shot with
     `blender.exe -b --python scripts/render_shots.py -- <topic> <shot> [--profile hero]` and look at its frames
     (the built scene is saved to `blend/shotNN.blend`); fix and re-render
     that shot. **No low-quality preview stage** (removed at the user's request, 2026-12-09); never show the user
     low-quality renders.
   - `python tools/make.py final <topic> [...]`: final render: Three.js, 5 pages, native 1080x1920; Blender: Cycles (tools/render_parallel.py starts as many Blenders as
     fit, at most 3; don't start other GPU work meanwhile; stops first if the script has no `hashtags`), `<YouTube title>.mp4` (full quality, lossless ALAC audio; .mp4 since 2026-12-12, user, the file that
     gets uploaded; no separate upload copy: user, 2026-12-09),
     `upload.txt`, then QC (`tools/qc.py`, also `make.py qc <topic>`): size/fps/codec/audio, duration, -14 LUFS,
     true peak, silences, black frames, decode, missing frames, caption safe area, research.md, plus
     `contact_sheet.png` from the finished file and `metrics.json` (stage + render times, asset reuse).
4. **Thumbnail**: a separate file only, **never inside the video** (user, 2026-12-22: they attach it while uploading; config
   `thumbnail_tail.seconds` = 0). Made by `make.py final` / `make.py thumb <topic>`: a dedicated hero frame, NOT a video frame. **Three.js**: the topic's last shot function (number = shots + 1), words in script.json `thumbnail`. **Blender**: open `videos/<topic>/blend/world.blend`
   (or the shot's .blend), add its own camera, lights and close-up effects, render 1080x1920 at high samples without
   motion blur, then grade + 2-4 words of big Impact text (yellow/white, thick black outline) + one yellow ring on the
   key detail, keeping the face clear. Template: `scripts/thumbs/sneeze_hero.py` + `sneeze_design.py`
   -> `renders/thumbs/<topic>/thumbnail.jpg` AND a copy next to the video, `videos/<topic>/thumbnail.jpg` (user,
   2026-12-11); upload.txt's THUMBNAIL line points at the video-folder copy. Render the hero at 720x1280 and upscale
   in the design script (1080x1920 Cycles renders come out posterized here). Template: `scripts/thumbs/ear_water_*.py`.
   **High-CTR rules** (user, 2026-12-22): made from our own finished scene, no AI image model. One person and one strange or
   dangerous thing, filling the frame (the video's most surprising effect, e.g. current in see-through legs); 2-3 huge words that
   raise a question the video answers; bright, strong contrast; face not covered; nothing important in the bottom fifth;
   true to the video; check it at 180x320. Scout 3-4 cameras in one Blender run (~5 s each at 40-60 samples) before the final.
   Template: `scripts/thumbs/power_line_v2_hero.py` + `big_text.py`. Extreme face close-ups of Mike look plastic (hair cap).
5. **Hand-off**: tell the user the file path and the `upload.txt` title + credits; the user uploads it themselves.
   (The `explainer-shorts-uploader` skill is only for when the user explicitly asks Claude to upload.)

Keep: full-quality render settings in `config/render_profiles.json` (never trade quality for speed: user, 2026-12-09;
one exception the user chose on 2026-12-11: every Blender Short renders at 720x1280 and `tools/assemble.py` upscales to the
1080x1920 output, about 30 % faster),
natural colour (no grade, user 2026-12-15), captions and x264 in `config/style_profile.json` (read by `tools/assemble.py`), credits from `tools/credits.py` (CC BY lines only; an unknown license stops the build).
Free ComfyUI (`POST http://127.0.0.1:8188/free`) or stop it before voice or Blender work.

## Three.js: the renderer of every new Short (user, 2026-12-23)

"this three js looks good to me as compare to blender so update the project to build with same for every new video". Any Short that is not
in `written_before_watch` (config/narration_style.json) renders with Three.js without setting anything (`config.renderer()`); Blender only
for older Shorts, long 16:9 videos, or an explicit `"renderer": "blender"` the user asked for. Read `three/README.md` first.

- `python tools/make.py scene <topic>` writes `three/topics/<topic>.js` from the script: one function per shot plus the thumbnail shot.
- `three/lib/topic.js`: acting (pose, walk, faces), camera, word timing, cast from `roster`, light-blue cutaway stage, x-ray people, glow, arrow.
- `three/lib/outdoor.js`: the outdoor kit: park, backyard, street, city, forest, beach (+ `prop(id)` for any Poly Haven model on disk).
  Plants are light copies made by `tools/three_lite.py` (`three/lite/`, made again when missing; add new plants to its `KIT`).
- Check frames: `python three/stills.py <topic> 1 5@.8` (seconds; look at `three/out/sheet.png`). Kit + cast test: topic `_kit_test`.
- Credits (`assets_used.json`) are recorded by the render from what the page loads.
- **No added clothes** (user, 2026-12-23): people wear what they were scanned in; never fit separate jackets or caps onto them.
- Example of a finished one: `three/topics/tidal_mud.js` + `videos/tidal_mud/script.json`.

## Channel and posting

- Channel: handle **@WhyInsideFilms** (id `UC_SOzEEhQPXLO5ip4S3Bl2A`; display name still "Village Entity":
  YouTube refused "Why Inside Films"). Logo and banner: `assets/branding/` (made with `tools/zimage.py`, local Z-Image Turbo).
- Schedule like Zack D. Films: 4-5 a day at 7 PM, 9 PM, 12 AM, 2 AM (4 AM spare) IST. Fill today's free slots
  first; never push a ready video to tomorrow.
- Title Case title + one emoji, then 3 hashtags (user, 2026-12-22): script.json / dialogue.json `"hashtags"` (e.g. shorts + 2 topic
  words, title + hashtags <= 100 characters) goes into the title AND the file name, so the file can be uploaded as is; no tags; category Travel & Events; description = CC BY credit lines
  only, otherwise empty; altered content = No (don't ask again).

## Long videos (since 2026-12-20)

16:9 story episodes of 8-9.5 min live in `longs/<episode>/`, built chapter by chapter with `tools/make_long.py`.
Read `docs/LONG_VIDEOS.md` first. The story (`script.md`) needs the user's approval before voicing, and the first
finished chapter is shown before the others are built. Shorts settings and rules above are unchanged.
