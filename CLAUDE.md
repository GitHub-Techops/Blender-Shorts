# CLAUDE.md: Blender Shorts

Claude drives Blender (headless, Python `bpy`) to build **real 3D** explainer YouTube Shorts in the genre of
youtube.com/@zackdfilms: realistic-proportioned 3D people, bright clean sets, glowing x-ray cutaways, a slow
dolly camera, calm "If you... / When you..." narration in the user's own cloned voice.

Successor of `D:\AI\Villageentity` (AI-video approach, stopped 2026-12-09). Reuse ideas and code from there by
copying, never by importing.

## Rules

- Build step by step. Do not build everything at once: one topic, the assets it needs, one video, then review.
- Only free assets with a clear license (CC0 preferred; CC BY needs credit in the video description).
  Record every asset in `assets/ASSETS.md` (source URL, license, size, used in). No account-only or paid assets.
- **Ask before every download**, with file name, source and size. Ask before installing Blender extensions.
- Same topics as the genre leader are fine; scripts, characters and look are our own (no copying his wording,
  fiction plots, characters or branding). Entertainment first; fiction gets "(fiction)" in the title.
- Everything runs locally. One GPU job at a time (RTX 4070 SUPER 12 GB, 32 GB RAM): TTS and Blender never
  render at the same time.
- **The user uploads the videos themselves** (2026-12-09). Claude's job ends with the finished video named exactly
  like its YouTube title (`videos/<topic>/<YouTube title>.mp4`) plus `upload.txt` (title, CC BY credits). Don't upload
  unless the user asks for it in that message.

## Machine and tools

- Blender 5.2.0 LTS portable: `D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe` (Cycles OptiX on the GPU,
  EEVEE, Rigify, FBX/glTF/BVH importers). Run headless: `blender.exe -b <file> --python <script>`.
- Voice: VoxCPM2 in `D:\nanovllm-env`, reference `voice/reference.wav` (the user's own voice).
- FFmpeg 8.1 on PATH. Python 3.11.

## Layout

```
assets/     characters anatomy hdri models textures mocap earth sfx   (reusable library) + ASSETS.md
scenes/     reusable .blend building blocks (character rigs, sets, x-ray materials)
scripts/    bpy scripts: build_<topic>.py, lib/ helpers (camera, xray, lighting, character)
videos/     <topic>/ script.json, shots, renders, audio, "<YouTube title>.mp4"
tools/      download + asset-registry helpers
```

## Look (measured from the genre, see PLAN.md)

- Camera: straight slow dolly in, hold, eased pull-out. No orbit, no sideways drift. Motion transitions
  (zoom-through, whip pan); hard cuts only about 1 in 7.
- Signature light-blue background for cutaways; bright daylight sets.
- X-ray: skin or object turns translucent, the part that matters glows magenta, red or blue; yellow arrows.
- Camera finish: soft lens, bloom on bright spots, vignette, light grain, motion blur on fast moves.
- Narration about 2.8 words per second; captions small white sentence-case, 2-3 words, lower-middle.
- Dense sound: room tone everywhere, effects landing on key words.

## Making a new video (the working pipeline, 2026-12-09)

Read `PLAN.md` (progress log) and copy the newest finished videos as templates:
`videos/<topic>/script.json` + `sfx.json`, and `scripts/shots/<topic>.py` (`build(n, frames, quality="final")`,
reusing `scripts/lib/*`: hand, joint, room, skin, xray, character, anim, stage, common).

0. **Review the last video** (user rule): watch the newest finished video (`videos/<topic>/<YouTube title>.mp4`) (contact sheet + key frames), read the
   latest "notes for next video" in PLAN.md, and make the new video fix them. After each video, log its own notes.
1. **Script**: write `videos/<topic>/script.json` (25-45 s, our own words). Show it; wait for the user's approval.
   Several scripts can be approved as one batch (the channel posts 4 a day).
2. **Shots**: write `scripts/shots/<topic>.py`. Load every asset through `common.asset()` so credits are tracked.
3. **Stages** (one GPU job at a time; each is resumable):
   - `python tools/make.py voice <topic> [...]`: VoxCPM2 loads once for all topics, then builds `timeline.json`.
   - Check shots at FULL quality only: render one shot with
     `blender.exe -b --python scripts/render_shots.py -- <topic> <shot>` and look at its frames; fix and re-render
     that shot. **No low-quality preview stage** (removed at the user's request, 2026-12-09); never show the user
     low-quality renders.
   - `python tools/make.py final <topic> [...]`: final Cycles render, `<YouTube title>.mp4` (full quality, the file that
     gets uploaded; no separate upload copy: user, 2026-12-09),
     `upload.txt`, then QC (duration, -14 LUFS, no black frames, size).
4. **Hand-off**: tell the user the file path and the `upload.txt` title + credits; the user uploads it themselves.
   (The `explainer-shorts-uploader` skill is only for when the user explicitly asks Claude to upload.)

Keep: full-quality render settings in `scripts/lib/anim.py` (never trade quality for speed: user, 2026-12-09), vibrant grade and x264 in
`tools/assemble.py`, credits from `tools/credits.py` (CC BY lines only; an unknown license stops the build).
Free ComfyUI (`POST http://127.0.0.1:8188/free`) or stop it before voice or Blender work.

## Channel and posting

- Channel: handle **@WhyInsideFilms** (id `UC_SOzEEhQPXLO5ip4S3Bl2A`; display name still "Village Entity":
  YouTube refused "Why Inside Films"). Logo and banner: `assets/branding/` (made with `tools/zimage.py`, local Z-Image Turbo).
- Schedule like Zack D. Films: 4-5 a day at 7 PM, 9 PM, 12 AM, 2 AM (4 AM spare) IST. Fill today's free slots
  first; never push a ready video to tomorrow.
- Title Case title + one emoji at the end; no tags; category Travel & Events; description = CC BY credit lines
  only, otherwise empty; altered content = No (don't ask again).
