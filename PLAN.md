# Plan: first Blender Short

## Topic: "What Happens When You Crack Your Knuckles"

Why this one first:
- Body explainer = the genre's strongest category (his top Shorts: stitches 255M, splinters 217M, blood vessels 158M).
- Small scope: one room, one main character, the rest is hand close-ups and x-ray cutaways. No crowds, no
  vehicles, no outdoor world.
- Builds the reusable core we need for almost every future video: an MPFB character, a bright interior set,
  the x-ray material, anatomy bones, the light-blue cutaway backdrop, the dolly camera rig.
- The narration already exists in our style (`D:\AI\Villageentity\samples\knuckles_script.json`), about 38 s.

## Shot plan (13 shots) and the assets each uses

| # | Narration slice | Shot | Assets |
|---|---|---|---|
| 1 | When you crack your knuckles, | Woman on a sofa interlaces her fingers and pushes them out; slow dolly in | MPFB woman + sitting pose, sofa, room set, HDRI |
| 2 | that loud pop isn't your bones breaking, | Dolly into her hand; the skin turns translucent, finger bones visible | MPFB hand, BodyParts3D hand bones, x-ray material |
| 3 | it's actually a bubble forming inside the joint. | One knuckle, capsule glows magenta, a bubble appears | bones, procedural capsule + bubble |
| 4 | This is because each joint is wrapped in a capsule | Capsule around the joint on the light-blue backdrop, slow push | blue backdrop set |
| 5 | filled with a slippery fluid that keeps the bones from grinding. | Blue fluid between the bone ends as the finger bends | bones, fluid material |
| 6 | When you pull the bones apart, | Bone ends move apart, yellow arrows outward | arrows (procedural) |
| 7 | the pressure inside drops so fast | Capsule walls suck inward | shape key on capsule |
| 8 | that gas suddenly forms a cavity in the fluid. | A gas bubble bursts into existence | bubble + emission flash |
| 9 | That sudden snap is the sound you hear, | Woman bends one finger back, eyes close, satisfied smile | MPFB face units (expressions) |
| 10 | and since the gas takes time to dissolve again, | Bubble slowly shrinks and fades | bubble |
| 11 | you have to wait around twenty minutes to crack it again. | She tries again, nothing happens, she frowns; wall clock | MPFB expression, clock (procedural) |
| 12 | Well, despite the warnings, | Older man wags his finger at her | second MPFB character |
| 13 | studies have found no clear link ... arthritis. | Healthy x-ray hand rotating on the light-blue backdrop | bones, x-ray material |

## Build steps (one at a time, review after each)

1. **Assets**: download the approved list (see `assets/ASSETS.md`), install MPFB, register licenses.
2. **Library stills**: build the woman, the living-room set, the x-ray hand and the blue backdrop; render
   one still of each for review. Compare EEVEE and Cycles (OptiX) look and speed.
3. **Animate + voice**: block the 13 shots with the dolly camera rig, voice the narration (VoxCPM2), time
   shots to the voice, render, add sound effects, captions and the camera finish, assemble `final.mp4`.

## Later (not now)

- NASA Blue Marble Earth (for what-if Earth topics), CMU motion capture (walk/run cycles), a sound-effects
  library, more characters and sets as topics need them.

## Genre measurements to match (from the tutorial study, 2026-12-09)

- Speech about 2.77 words/s; 16 of his top 50 open "If you..."; about 1 in 7 transitions is a hard cut.
- Camera: one axis dolly, eased; no orbit; continuous shots are common (stitches = one 31 s shot).
- Look: light-blue background, bright daylight, matte skin with subsurface scattering, soft lens, bloom,
  vignette, grain, motion blur.

## Progress log

- 2026-12-09 step 1: assets downloaded (MPFB + MakeHuman packs, noon_grass HDRI, 4 Sketchfab models).
- 2026-12-09 step 2: stills approved: woman (coral tee, logo removed), room, x-ray hand (skin shell grown
  from the real skeleton with Geometry Nodes). Cycles chosen (4-8 s per still vs EEVEE 14 s).
- 2026-12-09 step 3: voice 36.9 s (5 lines, 2.8 words/s), timeline 13 shots / 886 frames, all shots built
  in scripts/shots/knuckles.py, joint cutaways use the REAL middle-finger bones; render via
  scripts/render_shots.py (resumable), assembly via tools/assemble.py (synth SFX, captions, bloom/vignette/grain).
- Live building: scripts/live_bridge.py in a visible Blender; send steps with tools/send.sh.
- 2026-12-09 video 1 finished: final.mp4 (36.9 s, -13.9 LUFS) + upload.txt. User approved it as is.
  Notes for next video: open on a close, moving action in the first second (shot 1 here was a static wide
  shot); people motions (hand push, finger wag) are the roughest part; bloom must blend in RGB (fixed).
- 2026-12-09 plan: 10 explainer videos in this niche on Village Entity, scheduled at Zack D. Films' times
  (default 7:00 PM IST = 13:30 UTC). Upload with the explainer-shorts-uploader skill.
- 2026-12-09 video 1 scheduled on Village Entity: "Why Your Knuckles Crack 🤔", Dec 10 7:00 PM IST (3iSnwEuvem8),
  Zack pattern: empty description, no tags, CC BY credits burned into the last 1.5 s.
- 2026-12-09 video 2 "Why Your Fingers Wrinkle In Water" (videos/wrinkles): 13 shots / 815 frames, voice 34 s.
  New reusable procedural kit in scripts/lib/skin.py: macro fingertip with animated wrinkles (WOOD band texture
  aligned along the finger), skin cross-section block (epidermis/dermis/fat, vessels, nerve, pores + water
  columns), x-ray hand nerves, tyre, glass pane, bowl. New opening = fingers plunging into a water tank.
- 2026-12-09 assembly moved to the GPU (h264_nvenc p7/hq, user's idea): full assembly of video 2 in 32 s.
  Bloom blur and captions stay on the CPU (no CUDA versions in FFmpeg). Video 2 final.mp4 + upload.mp4 (8.7 MB) ready.
- 2026-12-09 video 2 scheduled: 1BPHcY_MpSU, Dec 11 7:00 PM IST. Credits now in description (CC BY only), not burned in.
- 2026-12-09 system upgrade (user asked for improvements 1-3, vibrant colour, performance):
  * Preview pass: `render_shots.py --preview` (25 %, 6 samples, every 2nd frame) + `assemble.py --preview`
    -> preview.mp4 + preview_sheet.png (start/middle/end of every shot). Whole video in ~96 s (vs ~30 min final).
  * Render speed: benchmarked (scripts/bench_render.py). Final preset = 75 % size (810x1440, Lanczos-upscaled
    to 1080x1920 in assembly), 32 samples, adaptive 0.02, lean bounces, PNG compression 0: 2.4x faster, no visible
    loss. Refractive caustics MUST stay on (objects under water went dark without them).
  * Credits automatic: common.asset() records asset folders per shot -> assets_used.json; tools/credits.py reads
    each folder's license.txt (or assets/licenses.json) and only CC BY needs a line; unknown licence = build stops.
  * Batch: voice.py takes several videos in one model load and rebuilds timelines; tools/make.py runs
    voice / preview / final for several videos in a row with QC (duration, -14 LUFS, black frames, size).
  * Vibrant grade in assembly: vibrance 0.4 + saturation 1.22 + contrast 1.07 (chosen from a 4-step comparison).
- 2026-12-09 PNG compression 0 for rendered frames (identical pixels, the GPU no longer waits on PNG saves; ~6 MB/frame on disk).
- 2026-12-09 video 3 "Why You Get Goosebumps" (videos/goosebumps): 13 shots / 938 frames, voice 39.1 s, final.mp4 +
  upload.mp4 (9.4 MB), QC clean (-14.0 LUFS, no black). Fixes in scripts/shots/goosebumps.py: MPFB skin BSDF sits
  inside a node group (goose_skin now searches groups); skin_diagram hair = 5 strands stored as 4,737 loose quads
  (weld before separate; no per-object view_layer.update: that hung the build); small hairs trimmed at the surface;
  big hair = the strand in the cut face; follicle_at() puts the follicle tube and muscle on the tilted hair;
  muscle emission colour set explicitly (it stayed white when glow started at 0); cold_air wave height scales with
  length. Old frames kept in videos/goosebumps/old_frames (safe to delete).
- 2026-12-09 review of video 3 (goosebumps), notes for video 4 (user rule: every video improves on the last):
  * Opening still not a close moving action: shot 1 is a static mid shot, arms crossed; the scripted curtain gust
    never shows. Open on a close shot with visible motion in frame 1.
  * Script and picture drift apart: "furry skin cutaway" became an orange cat silhouette; "cat puffs up" is a
    plain walk with no puff; "side by side arms" became a far wide shot (woman in A-pose + tiny cat). Check every
    rendered shot against its visual_prompt before final.
  * Cat model: head/whiskers break up at the frame edge, cat walks partly out of frame; keep subjects framed.
  * Headphones oversized and toy-like; props need real-world scale next to the head.
  * Cutaway backdrop reads deep navy, not the signature light blue, and magenta dermis is very saturated: the
    vibrant grade pushes too far on blue/magenta. Brighten the backdrop and/or protect blues in the grade.
  * Wide character shots look stiff (A-pose standing). Give people a pose/action in every shot.
  * Strong: skin cutaway block, nerve pulse, muscle + hair tilt, captions placement.
- 2026-12-09 video 4 "Why Paper Cuts Hurt So Much" (videos/papercut): voice 32.9 s, 13 shots / 790 frames,
  scripts/shots/papercut.py. Fixes from the goosebumps review: macro opening moving from frame 1 (real hand
  rides the paper edge); textured hand model (iGauravRajput, CC BY; the user found it; Thunk3D scan tested:
  clay-like scanner noise) with our own fingerprint ridges (Wave rings bump) and its tiny mesh holes filled
  (they read as black specks); hairless fingertip skin block (tip_block: ridges, dense nerve endings on the
  cut face, ragged Boolean groove: solver MANIFOLD only, EXACT/FLOAT wreck the ridged mesh); lighter blue
  (0.45, 0.70, 1.0) with backdrop emission 0.45; woman acts in every shot (flinch+grip, page turn, blow);
  bone-following props use a Child Of constraint (bone parenting misplaced them). New synth SFX: swipe,
  sting, rip, hiss, rustle (tools/assemble.py). Rule: hair topics use a male model.
- 2026-12-09 video 4 final: final.mp4 + upload.mp4 (9.5 MB), 32.9 s, -14.0 LUFS, no black frames (47 min).
  Review notes for video 5: blue still reads strong after the grade (protect blues in tools/assemble.py GRADE);
  macro hand looks washed out in the opening (more key light / contrast on skin); page-turn shot 11 is busy
  (jeans fill the frame, finger bend hard to read: tighter on the finger, plain background); pain rings in
  shot 13 too subtle. Strong: fingerprint close-up, nerve-ending forest, blade-vs-paper, groove + air shots.

## Genre study 2: faces and objects (2026-12-09, frames from 4 of his Shorts: handshake bacteria,
## kidney donor, stomach growls, chainsaw pants). Learn the craft; never copy his scenes, wording or branding.

Faces
- Faces are BIG: extreme close-ups where the head fills the frame (forehead to chin, often cropped at the top),
  low angle + wide lens for the hook shot (eating straight into camera). Profile / 3/4 ECUs for thoughtful beats.
- Expressions are realistic and fairly subtle (half-closed eyes, worried brows, curious wide eyes looking DOWN at the
  object); the strong emotions are pushed with GRAPHIC devices instead of rubber faces: the angry face turns red,
  a cartoon burst/symbol appears next to the head. Eyes always look at the thing the narration is about.
- Body acting sells it: hand on the stomach, hand pressed to the head, leaning in.
- Realistic skin: pores, wrinkles, specular; characters on the light-blue gradient backdrop or in a bright set.
- Two-character staging: over-the-shoulder, foreground person soft and cropped.
Objects
- Hero objects fill the frame, often cropped by the edges, tilted (dutch) or low angle; big objects in the
  FOREGROUND with the character behind them (plate, hot dog, pants knee) for depth.
- Isolated on saturated plain colour (cyan / light blue) or a bold coloured split background.
- Macro on mechanisms and materials (fibres, chain teeth, fabric weave), slow, sharp, detailed.
- Explanation graphics live IN the 3D scene: glowing chevrons (<<<) showing motion direction, a red glow behind the
  danger spot, big 3D yellow numbers ("1/10"), glowing green fluid inside organs, floating particles (gas bubbles).
- Anatomy is realistic and saturated (wet pink organs, red muscle), seen through a hole/cutaway in the body, with
  the part that matters coloured (green contents, dark diseased spot).
- Scale gags / visual metaphors (giant hand squeezing a tiny person like a sauce bottle).
- Story sets: high-angle "dollhouse" rooms (walls removed), a big clock overlay for time passing.
Applied from video 5 on: ECU face hook (low angle, wide lens), eyes on the object, graphic pain/emotion devices
(red flush, our own 3D burst), foreground hero objects, in-scene chevrons and 3D numbers, saturated realistic organs.

## Video 5: "Why You Get Brain Freeze 🥶" (brainfreeze), build notes 2026-12-09
- New lib: scripts/lib/fx.py (chevron rows that light in sequence, our own jagged pain burst, red skin flush
  through MPFB skin node groups, glowing 3D text, cold mist). Chevron thickness/depth scale with size; pass
  `facing` (the flat side faces the viewer).
- Face ECU: eye bones sit in the eyeball centre: lips = eye + (0.035, 0, -0.07), forehead skin = eye + (~0.02, 0, 0.06)
  (she faces +X on the sofa). A 24 mm lens at 0.17-0.22 m fills the frame with the face. Room face shots use
  exposure -0.6 + "AgX - Medium High Contrast" (else the skin washes out).
- Hand on forehead: IK wrist at the temple + search the wrist.L rotation so the middle fingertip lands on the
  forehead (bend_wrist_to); reads clearly.
- Spoon in hand: key the spoon, put the IK target at its handle end; handle tilted down 40-45 deg, or the arm comes from above.
- X-ray head (class Head): MPFB woman with xray skin (opacity 0), skull LOD0 (Object_3) of the PolyOne pack scaled to
  82 % of the head-vertex-group height, see-through "ghost bone"; brain glTF must be turned with
  matrix_world = Euler(0,-90,180) @ matrix_world (setting rotation_euler drops the import rotation).
- Long cylinders need many rings (Array) before Displace, or the displacement streaks.

## Hybrid test: LTX-2.5 image-to-video on Blender frames (2026-12-09, video 5)
Tool: tools/ltx_i2v.py (local LTX-2.5 22B distilled GGUF via ComfyUI, already installed for What-If; no download).
The clip starts on our own Blender frame, so the look stays ours. 88-170 s per clip (2-3 s of video) on the 4070 SUPER.
Results on brainfreeze (frames swapped in, Blender originals in frames_blender/):
- shot 2 hero scoop: much better than Blender: real melting drips, sparkles, push-in. USE for organic/fluid hero shots.
- shot 1 face eating: much better: natural spoon-to-mouth motion, eyes on the spoon, face stays ours. USE for face acting.
- shot 7 inside vessel: fluid, convincing. USE.
- shot 13 smile: seed 7 drifted (hair bun, bowl appeared); a tighter prompt ("same short slicked-back hair, stays in
  the same spot, chest up") + strength 0.85, seed 11 held. Face shots: always state hair/clothes/framing in the prompt.
- Keep Blender for: x-ray/anatomy, chevrons, pain burst, glows timed to words (AI drifts and cannot hit a word).
Workflow from now on: for organic and face shots, build only the Blender FIRST frame (no IK/rig animation needed),
LTX animates it; x-ray and diagram shots stay full Blender. Biggest saving = no animation iteration on faces/hands.
Check: LTX-2.x Community License for monetized use; YouTube altered/synthetic disclosure for realistic AI people.
Licence checked 2026-12-21 (LICENSE-2_x on github.com/Lightricks/LTX-2, dated 2026-08-11, amended 2026-11-11; covers
LTX-2.5; AUP of 2026-11-03): an individual is an "Entity"; under $10M annual revenue = free commercial use, Lightricks
claims no rights in outputs. Conditions: Attachment A item 5 + AUP forbid presenting output without disclosing it is
machine generated -> any Short with LTX clips needs YouTube "altered or synthetic content" = Yes (overrides the
"altered content = No" upload default for those videos only); no deepfakes/impersonation; keep provenance metadata.
Test 2026-12-21: quicksand shot 13 (woman on phone, waving), start frame f_0014 (f_0001 is whip-blurred), seed 11,
strength 0.85, 138 s. Identity, clothes, set and push-in held; natural waving, talking mouth, phone grip. Much better
than the rigid Blender pose. Hand smears on the fastest wave frames. Output videos/quicksand/ltx/ (not swapped in).

## Improvement Phase 1 (2026-12-10, see PROJECT_AUDIT.md)
- Decisions (user): target 45-50 s, keep 24 fps, keep Cycles, keep the no-preview rule, dolly first (orbit only for
  mechanism shots), one upload file, music undecided, optional caption highlight (off).
- Done: git baseline; config/style_profile.json + render_profiles.json (pixel-neutral, verified); word timing from
  faster-whisper (old estimate was 0.18 s off on average, 0.53 s worst); tools/qc.py (15 checks, contact sheet from
  the final, metrics.json); per-shot blend/shotNN.blend.
- Incident: removing a temporary git worktree followed a junction and deleted assets/. Re-downloaded the same day:
  11 Sketchfab models (licences byte-identical), noon_grass, Montserrat; tee texture regenerated; branding copied
  from Villageentity. Pixel check: hand skeleton, woman + room identical; clock same model (pendulum timing differs).
  Not restored: hand_scan (unused), MakeHuman zips (packs still installed in Blender).
- The user deleted videos/papercut, goosebumps and brainfreeze (their text records stay in git history).
- Next: Phase 2 (camera + motion library).

## Improvement Phase 2 (2026-12-10): camera + motion toolkit
- scripts/lib/ease.py (curves, overshoot, settle, speed ramps), camera.py (Rig, shot sizes, 14 moves + move() by
  name, static option / BS_STATIC_CAMERA, DOF, check(): safe area, occlusion, set edge, clipping), motion.py
  (19 presets incl. pulse, breathe, flow_along_path, explode, fade, emit). Docs: docs/CAMERA_AND_ANIMATION.md.
- Test: tests/camera_moves.py + tools/test_sheet.py -> renders/tests/camera_reel.mp4 / camera_sheet.png
  (16 clips, 612 frames, 18.4 min at the standard profile). First pass exposed a badly staged test set (pillar
  blocking the subject, 70-degree orbit past the backdrop) that the checks missed; added occlusion and set-edge
  checks, verified they fire, fixed the set, re-rendered 11 clips: all clean.
- Next: Phase 3 (manifest fields in script.json, schema + validator, director.py, research.md, smoke test).

## Improvement Phase 3 (2026-12-10): manifest-driven shots
- script.json shots can carry build fields (environment, lighting, assets, subject, camera, motion, sfx,
  caption_highlight, transition_out, render_profile); old scripts stay valid. Schema
  templates/shot_manifest.schema.json, validator tools/validate_manifest.py (texts add up to the narration,
  catalog ids available, moves/presets/lighting/sfx known, targets exist), assets/catalog.json (ids, loaders,
  status, licence folder), templates/research.md, docs/SHOT_MANIFEST.md.
- scripts/lib/director.py builds manifest shots (gltf/MPFB/procedural loaders, studio + living room,
  7 lighting presets, people framed by body region, checks to checks.json); render_shots.py routes per shot
  (director or scripts/shots/<topic>.py). assemble.py: sfx on aligned words, whoosh only on motivated
  transitions, caption highlights; legacy videos byte-identical.
- Test: tests/manifest_smoke.py -> renders/tests/manifest_smoke_reel.mp4 / _sheet.png (5 shots, full quality).
  The first render exposed 5 real problems, all fixed: living-room camera inside a wall (subject measured
  before seating), people "close-up" showing the full body (now body regions), brain lying on its side
  (rotation_fix [0,0,-30], measured), rim light's back side drawing a hard line on the backdrop (light
  linking), A-pose arms (new character.arms_down), plus false check warnings (clothes / face counted as
  occluders, body centre on close-ups).
- Next: Phase 4 (asset library per topic: male/child MPFB, organs, props; downloads need the OK).

## Improvement Phase 4 (2026-12-10): asset library, no downloads
- People: `human_male_adult` (man, plain forest-green tee), `human_child` (about 8, plain purple tee),
  `human_silhouette` (flat figure for diagrams). Outfits made logo-free from MakeHuman CC0 suits by
  tools/make_outfit.py. Standing people use character.arms_down.
- Procedural (scripts/lib/bio.py): bacterium, virus, DNA, neuron; environments (scripts/lib/worlds.py):
  bloodstream (vessel + drifting blood cells), cellular void, star field. Catalog: 28 ids available, 16 listed
  as missing (organs, skeleton, kitchen/lab/bedroom/nature, lab props, scientist): add when a topic needs them.
- Previews of every id: assets/previews/ + renders/tests/asset_sheet.png (tests/asset_previews.py, full quality).
  The previews caught: skull pack loading 5 LOD copies, a 1.6M-face model crashing the clip check, 3D text
  lying flat and mirrored (degenerate facing in fx.text3d), a silhouette invisible on the backdrop, a blood
  cell in front of the lens, invisible stars. All fixed.
- Docs: docs/ASSET_CATALOG.md (generated by tools/catalog_doc.py), docs/PRODUCTION_WORKFLOW.md.
- All four improvement phases are done. Next: a real video with the new pipeline.


## Video 7: "What Happens When You Get A Fever 🤒" (fever), build notes 2026-12-10
First video on the manifest pipeline: 17 shots, 2 director-only (5, 13), 3 hybrid (6, 14, 17: director set +
custom acting), 12 custom. Voice re-timed to tempo 0.90 (script.json `voice_tempo`) so 144 words fit 50.4 s.
Fixes found in the full-quality checks (`render_shots.py --check`, first/middle/last frame):
- Faces washed out on the light-blue stage: brainfreeze grade (AgX Medium High Contrast, exposure -0.6) + face
  key at 30 W; the backdrop needs emission 0.45 or it goes navy when the lights are scaled small.
- MPFB `v.co` is the unmorphed base mesh: measure heads from the evaluated mesh (skull fit from eye line and crown).
- X-ray body: keep the "Hide helpers" mask, disable only `Delete.*` masks (else hair/skirt helpers show).
- An object used as a particle emitter is not rendered: emit from a hidden inner sphere.
- Bloodstream camera looks along +X: place partner objects apart in Y, not X, or they hide behind each other.
- Glow blobs past strength ~3 wash out to pastel; deep red needs low strength.
- Text3d is left-aligned: set `data.align_x = "CENTER"` for labels placed by a centre point.
Finished 2026-12-10: 50.4 s, QC all pass. Shot 6 re-rendered without motion blur (particle streaks).
Notes for the next video: fewer shots (12 not 17), reuse the kit, review all shots on one sheet (tools/check_sheet.py).

## Speedups (2026-12-10, user: "stop everything and check how we can speed up")
Measured on fever shots (tests/render_bench.py, full-res frames side by side):
- 48 -> 24 samples: no visible difference after OptiX denoise, 1.6-2x faster (16 also looked identical on stills,
  kept 24 for frame-to-frame flicker margin). EEVEE 4-9x faster but lost glows and the light-blue backdrop: rejected.
- lib/speed.py: motion blur only on frames with a > 4 px streak (render_shots renders blur / no-blur ranges),
  subdivision off for meshes that stay small in frame. Adaptive threshold 0.03, diffuse/glossy 3 bounces.
- render_shots.py --check (3 frames per shot) for all shots in one Blender run + tools/check_sheet.py (one sheet).
- Result: fever final 21 min for 1211 frames (was ~60 min at 48 samples). NeDO (user link) is a cloth-physics
  solver: no render speedup for us.
The real time sink was authoring (custom code + fix loops): reuse the fever/bruise helpers, aim for 10-12 shots.

## Video 8: "What Happens When You Get A Bruise 🤕" (bruise), build notes 2026-12-10
Topic picked by Claude (user approved "one more video"). 136 words, tempo 0.85, 45.3 s, 12 shots built from the
fever kit (shots/fever.py helpers imported). Review fixes: a hanging arm reads better than a raised forearm;
skin_flush needs f_hold for colour stages (else each colour fades right after its peak); the 'forearm across
the body' IK pose looked broken; the skin-block vessel break is fixed at (-0.5, -1.8, -0.85).

## Video 9: "What Happens When You Sneeze 🤧" (sneeze), build notes 2026-12-10
First SINGLE-SET video (user: "build the single-set camera path mode and try to generate one new video"), from the
genre study `reference/qmDCsiQ7lns/breakdown.md` (0 hard cuts in 53 s, one set, camera moves between subjects).
- New `scripts/lib/world.py`: one scene per video built by `build_world()` in the topic module, anchors, one baked
  camera path from `world_cam` per shot (push/pull/hold/orbit/follow/travel; whip/glide/continue arrivals).
  `render_shots.py` world branch renders each shot's stretch of the global timeline into the usual shot folders,
  so assemble/captions/sfx/QC are unchanged. Schema + validator know `world`/`world_cam`.
- Story: man sneezes on the sofa -> x-ray head (nose glow, spark to the brainstem) -> drops on the coffee table
  (yellow rings) -> cloud drifts to the TV stand (camera follows it) -> remote glows -> macro dive into a droplet
  with viruses -> the boy grabs the remote and rubs his eye -> elbow sneeze. 13 shots, 128 words, tempo 0.80, 45.8 s.
- Bugs found by the full-quality checks (all fixed, see docs/CAMERA_AND_ANIMATION.md "Lessons"): path baked
  before the 9:16 size (wrong distances), camera 4-7 m away at small sizes, black zero-strength glows, bone-frame
  parenting, `transform_apply` baking the location into the remote mesh (remote rendered behind the wall),
  subdivision decided from 3 frames of a 1100-frame video, open +X side of the room showing the HDRI lawn.
- Render: 1100 frames in 57 min (2.7-3.2 s/frame, blur on 1098 frames: the camera never stops). QC all pass.
Notes for the next video:
- The droplets read as flat white discs, not water beads: rounder (scale z 0.8), less emission, a highlight.
- The boy's tee still shows skin at the shoulders when an arm is raised (MPFB clothes): try a looser tee or
  raise arms less; the remote's yellow outline renders as a full fill (fine as a highlight, but not a rim).
- The living room grades grey-green and flat next to the genre's bright sets: brighter key, warmer white.
- Speed: hide what the camera cannot see per shot; ask the user about blur-only-on-whips and 16 samples.

## Sneeze re-render (2026-12-11): soft narrator voice, 720p render, lossless audio
- Re-voiced with the designed "soft intimate" voice (voice.py defaults, approved by the user), re-cut to it:
  35.5 s (the voice runs ~3.6 words/s; next scripts ~165 words for 45-50 s). Rendered at 720x1280 (user's choice),
  upscaled in assembly: 2.0 s/frame, 29 min. Final is .mov with 24-bit PCM audio. User: "this was great".
Notes for the next video (user, 2026-12-11): HAND AND ARM MOVEMENT MUST LOOK NATURAL. What was wrong here:
- Arms move only by IK targets on straight eased paths: the hand travels in a straight line, the elbow swings
  out stiffly (elbow sneeze reads as a "dab", the grab is a rigid straight-arm reach).
- Hands are flat with splayed fingers (eye rub = flat palm on the face); fingers barely curl when holding the remote.
- No wrist rotation, no anticipation, no overlap/settle: a move starts and stops dead; the free arm hangs frozen.
- Idle arms hang almost straight beside the body.
Fix for the next video: arcs (path through a mid key, not a straight line), shoulder/elbow/wrist keyed with
offsets (shoulder leads, wrist trails 2-4 frames), ease in/out with a small overshoot and settle, a relaxed rest
pose (elbows bent ~10-15 deg, fingers softly curled), proper hand shapes per action (grip around the object,
knuckle rub with a loose fist, elbow sneeze with the forearm across the face and the elbow down), small breathing/
idle motion on the other arm. Check hands at full quality in the check renders before the final render.
Consider CMU mocap clips (assets/ASSETS.md) for reaching/gestures where they fit.

## Video 10: "Why Water Gets Stuck In Your Ear 💧" (ear_water), build notes 2026-12-11
- Topic from docs/TOPIC_LIST.md (genre hit, 52M). Single-set living room, boy + seated dad, 15 shots, 45.2 s,
  final render 44 min, QC all pass (-14.0 LUFS, -1.4 dBTP).
- Hands (the user's main complaint about sneeze, repeated on the first ear check: "weird, like a handicapped person"):
  new `scripts/lib/limb.py`. The IK pole_angle of 90 in the old code sent elbows backwards; limb.Arm now
  calibrates it per arm (MPFB child L -75 / R -105, man R 60 / L 105). Each action gets an elbow pole
  (hand to ear: out + forward + low), wrists are limited to +-35 deg and kept near straight, hands move on arcs with
  overshoot and settle, the shoulder leads, and there are real hand shapes (pinch, cup, point, grip). A seated adult leans in when reaching.
  Iterate with tests/hand_actions.py (boy alone) before the full check render.
- The hand-pose search ran CPU-bound (1215 full depsgraph updates per call); `limb.bones_only` + coarse-to-fine fixed it.
- Thumbnail: 1080x1920 Cycles renders came out posterized on this machine (any denoiser; 720x1280 and smaller
  are clean). Render the hero at 720x1280 and upscale in the design script (scripts/thumbs/ear_water_*.py).
- Notes for next video: ask the user how the hands look in the finished file; check sheets still show the canal
  macros a little pale against the light-blue skin; shot 15 ends with the "both" anchor near the safe-area edge
  (world warning); the dad's dryer arm reads okay but is still a straight reach.

## Video 11: "What Happens When You Yawn 🥱" (yawn), build notes 2026-12-11

First video in the **funny + informative** style (user, 2026-12-11) and the first with the thumbnail as the last 1 s
(mobile frame picker). 49.9 s (48.9 s voice + 1 s thumbnail), QC all pass (-14.0 LUFS, -1.4 dBTP), 27 min end to end.
- Set: dad + the recurring kid seated on the white living-room sofa, one camera path (world mode), 15 shots.
- Public CC BY models instead of built ones (user: "why not using the public available 3d model?"): heart, lungs
  (neshallads), clinical oxygen mask (Keith_Pamment). No public inner-ear model exists; the Eustachian tube is a glow tube.
- Gags: room leans toward the yawn, O2 "SUSPECTS" line-up + NOT GUILTY stamp, oxygen mask with molecules up the
  tube, a window opening in the skull, REBOOTING bar over the stretch, YAWN YAWN YAWN homework, loop icon at the end.
- New comic SFX in assemble.py: scratch, ding, boing, stamp.
- Fixed: the JPEG thumbnail tail made the output full-range (yuvj420p, QC fail): the tail is now converted to tv range.
- Thumbnail: two side-by-side seated heads don't fit a vertical frame; shoot from the dad's side so the faces stack
  in depth (dad big in front yawning, kid behind staring at him). `yawn_hero.py --frame-only` prints face positions.

Notes for next video:
- Organs: place lungs/heart from neck01..spine04, not spine05..spine03 (they sat in the belly the first time).
- Keep glows small (brain 0.05 m, heart 0.045 m): big glow balls hide the anatomy.
- X-ray from the front of a seated kid reads as a ghost; prefer a 3/4 view and a short x-ray window.
- Make faces read more: the kid's reactions are small at medium shots; push closer on reaction beats.

## Video: "The Wind Isn't A Tornado's Worst Part 🌪️" (tornado), build notes 2026-12-12

Outdoor world mode, 15 shots, 46.5 s, QC all pass (-14.1 LUFS, -1.1 dBTP). First video with the male + female cast
(woman_turquoise, custom rig), first .mp4 output. Render + thumbnail + assembly 47 min.
- Outdoor grade came out too dark; fixed per video in assembly (`"finish"` in script.json: gamma 1.22, vignette PI/7).
- EEVEE tested on this scene: slower than Cycles (3.0-4.2 vs 2.2 s/frame) and a grainier funnel. Keep Cycles.
- The downloaded bathtub was replaced by a simple built tub (import scale and loose tap parts).
- Woman's scan: no finger bones, keep arm raises moderate.

Notes for next video:
- Light outdoor scenes brighter in Blender, so no per-video grade lift is needed.
- The @WhyInsideFilms tee print is unreadable at normal shot sizes: bigger print, or a closer chest shot.
- The two-by-four's wall hole reads as a black star: model a small ragged hole.
- Most Shorts will be outdoors: build one reusable street set and test what speeds it up (user, 2026-12-12).

## Video: "Never Jump In A Pool To Escape Bees 🐝" (bee_attack), build notes 2026-12-12

First video under config/narration_style.json. Outdoor world mode, 14 shots, 45.5 s, QC all pass (-14.1 LUFS).
Render + thumbnail + assembly 33 min. Swarm = one 2.4k-face CC BY bee copied 250 times.
- Never call frame_set per object per frame: cache per frame and write curves in bulk (build went from 10+ min to ~4).
- Shirt print fixed in st.tee_print (starts in front of the chest, 4 subdivision levels, never stripped by speed.py).
- A gag at the very end of a shot is lost in the whip to the next one: land it at least 8 frames before.
- Keep other shots' keys inside their shot (a dive-under overwrote the next shot's position).

Notes for next video:
- Trees behind the lawn render almost black: add fill on the background or use a lighter HDRI.
- Indoor shots run warm/orange under the vibrance grade: cooler area lights.
- Reusable street set + saved yard .blend to cut build time (user expects mostly outdoor videos).

## stuck_ring build (2026-12-14), first of the four gap-analysis videos

"When Your Ring Won't Come Off 💍", 30.2 s, `scripts/shots/stuck_ring.py` (man + woman at a patio table, a macro
hand stage for the x-ray finger, cat gag at the end). QC passes except the soft 45-50 s target (25-35 s asked).

- A small object on a real-size character (a ring) needs its own framing: the first pass was a waist-up shot and the
  hook was unreadable.
- A head tilt on the woman model makes the eyes look rolled up: keep tilt near 0.

Notes for next video:
1. Render time was ~4.7 s/frame (earlier videos 2-3): hide whatever each shot's camera cannot see (the whole yard
   during macro shots) and time a few frames before and after.
2. Macro hands are static apart from the ring: give the hand a small motion (drift, finger flex).
3. Under the vibrant grade the noon_grass yard reads neon lawn + black trees (same in bee_attack): pick a lighter
   backdrop.
4. Check the first frame of shot 1 for the hook before the full render.

## soda_tab (2026-12-14/15)

"Your Soda Tab Has Two Jobs 🥤", built as a 12 fps test (every 2nd frame, then the user's frame-generation tool).
The user judged the low-fps result as not looking good (2026-12-15): **all videos stay 24 fps**; the frame_step
option was removed from the pipeline again. Keep the real speed-up: hiding the set the camera is not in
(`hide_sets` in soda_tab.py) took render time from 4.7 to ~1 s per frame.

Notes for next video:
1. Use hide_sets from the start in every two-set world (yard + macro).
2. The soda_tab video file is still the 12 fps build: re-render at 24 fps before upload (`make.py final soda_tab`
   after clearing frames/).
3. Thumbnail: the scene's "JOB 2: PUSH" label sits under the "THE TAB" text; hide scene labels in the hero shot.

## Render speed pass (2026-12-15)

The user found ~1 h per 30 s Short too expensive. Measured on stuck_ring's saved world.blend with Cycles debug
timing: of 2.07 s per frame only 0.42 s was GPU path tracing; the rest was CPU scene sync + BVH/light-tree
rebuilds (GPU idle most of the time). Fixes, none of which change the picture (frames compared side by side):

1. **Motion blur bug** (lib/speed.py): the one-frame padding loop read flags it had just set, so it cascaded and
   blur was on for ~95 % of frames in every video. Correct: stuck_ring needs it on ~150 of 701 frames, soda_tab on
   156 of 618. Blur doubles a frame (2.07 vs 0.9-1.2 s).
2. **Tee print** subdivision 4 -> 2 (982k -> 61k triangles, shrink-wrapped every frame, 3x with blur).
3. **Big faint emitters are not lights** (speed.emitters_not_lights): WomanScan and the tee print put ~290k
   emitting triangles into a light tree rebuilt every frame.
   2 + 3 together: 2.07 -> 1.66 s/frame with blur, 0.9 without.
4. **Build** 208 -> ~85 s on soda_tab: bmesh primitives instead of bpy.ops in saw_stop.box/cyl/ball (208 balls cost
   46 s), one timeline pass for the subdivision screen-fill test (was one per object, 64 s).
5. **Saved scene reuse**: render_shots.py loads blend/world.blend when blend/world.key matches the hash of
   scripts/, config/, script.json and timeline.json (check -> final no longer builds twice; 16 s vs 101 s for a
   3-frame check). `--rebuild` forces a build.

Not the bottleneck (measured): grass count, object count, samples (12 vs 24: 1.90 vs 2.07 s), joining static meshes.
Expected for a stuck_ring-sized video: ~13 min render + ~1.5 min build + assembly, instead of ~65 min.

## mosquito_magnet review (2026-12-17, before gas_pump)

"Why Mosquitoes Pick You 🦟", 31.4 s, QC passes (soft length target only). Reviewed from the contact sheet.

Notes for next video (gas_pump):
1. The ending is a static wide: the last three samples of shot 8 are the same frame. Keep the camera moving
   (slow push or pull) to the last frame.
2. Shot 4 opens on an empty blue frame before the skin stage fills in: every cutaway starts with its subject in view.
3. Whips land on empty grass (end of shot 3, shot 5): end a whip on a subject, not on the lawn.
4. The woman spends most of the video in the back or turned away: give the second person a real beat on camera.

## gas_pump (2026-12-17)

"How The Pump Knows Your Tank Is Full ⛽", 34.8 s, Nathan + Sophia. QC passes except the soft 45-50 s target.
Final stage (build + render + thumbnail + assembly) 17.5 min. Forecourt set + x5 cutaway nozzle built from primitives
(no new downloads); the top-off tank diagram is stacked vertically to fit the 9:16 frame.
- Pose people in their own frame (load at rot 0, solve, THEN turn the root): Poser.solve_down/solve_reach search
  world axes and fail on a person turned 90 degrees. Map reach targets with char_pt().
- solve_reach's 10-degree grid left hands 20-40 cm short: fine_reach() refines it, and man_for() places the body
  from the grip point so the target is in reach (hands now ~1-14 cm off).
- Objects built in a prop's local units (the snorkel mask) are parented with an identity parent inverse, not keep().
- Don't key the same object twice with mm.write_keys: it overwrites every existing key on the curve.

Notes for next video:
1. Two contact-sheet samples land mid-whip (grey ground in shot 2, a blur at the end of shot 8): shorten the whip
   or land it on the subject sooner.
2. The hung-nozzle ending sits against a plain white pump face: give the last close-up a coloured background.
3. Macro fuel/air dots blur into blobs in motion: fewer, bigger, slower dots read better.
4. Still under the 45-50 s target (34.8 s): decide with the user whether 25-35 s stays the norm.

### gas_pump rebuild (2026-12-17, user: "looks so cheap")
- First build used primitive nozzle/pump/canopy: user called it cheap. Rebuilt on downloaded CC BY models:
  Elbolillo "Gas station Props" (canopy, islands, shop, toilets, signs; shop clutter dropped), alvaro932 "Gas pump"
  (turned to face the car), ghostbusterjeffrey "Gas Pump Nozzle" (life size AND the x5 x-ray cutaway shell),
  Daniel Zhabotinsky "Ace '11" car (hue-shifted to teal), ground textures from Elbolillo "Gas station".
- Cutaway fuel is now a liquid column (liquid_mat: noise streaks slid along the flow by keyed mapping), not dots.
- @WhyInsideFilms print on Nathan via chest_print (ray-cast chest, shrink-wrap, spine bone frame).
- Pipeline bugs found: make.py final reused the first build's frames (fixed: frames/shotNN/.key, stale frames are
  removed); metrics.json still reports render 0.0 min. st.import_any now caches glTF imports as .blend
  (assets/_cache/blend) - the user asked why scene builds are CPU-bound (bpy is single-threaded; GPU only renders).
- Notes for next video: the red nozzle x-rays to a purple block (tint the shell glass, not red+blue); the hand rests
  under the nozzle instead of gripping it (finger pose); shot 9 opens on a white blur (whip passes the canopy
  pillar); the snorkel-mask payoff is still small in shot 11; video is 34.8 s (target 45-50).

## stitches (2026-12-17): "How Stitches Actually Heal You 🧵"
- Built: DotBow exam room (CC BY, front wall cut away), Manuel (tee print) holding his cut forearm, Carla stitching from
  behind the arm; 4 blue sutures + wound on a lowerarm bone frame, snipped out in shot 9, faint scar after. Light-blue
  macro stage: two skin halves slide shut (CANYON/CRACK), hard-hat skin cells crawl over the top (DAY 1/2), magenta
  fibroblasts + collagen strands (bevel grow), violet dissolving stitch nibbled away, 80 % strength bar.
  World camera-ray background = cutaway blue, so whips between sets pass through blue, not the HDRI field.
- QC: 1080x1920 24 fps, -14 LUFS, -1.4 dBTP, 53.7 s (voice 52.7 s, over the 45-50 s target), render 23.7 min.
- Notes for next video: Carla's hands end inside her blazer sleeve (black blob) when reaching; the needle is barely
  visible; whips leave 1-3 flat blue frames; shot 14 has no pat (right hand can't reach the left forearm); the macro
  stage is clean but plain (no cell texture or detail); script ran 172 words (52.7 s), so aim for ~160.


## power_line (2026-12-18): "Never Step Near A Fallen Power Line ⚡"
- First Short on the outdoor kit (street set): raised sidewalks, verge, puddles, utility pole, snapped wire, voltage
  rings (ripple shader, copies clipped onto the sidewalks), Mike + Claudia, Ace '11 car, Nathan + Sophia as neighbours.
- Bugs fixed on the way: `Poser.after()` is for CHILD bones only (on the upper arm it drops the arms-down turn: arms
  stuck out); use `Actor.arm/off/ear` in scripts/shots/power_line.py, a two-joint solver. yaw -90 faces -X.
  Hook modifiers on keyed empties must be bound at frame 1 (`frame_set(1)` first) or the wire never falls. A fresh
  object's matrix_world is stale until `view_layer.update()`. Spark instances need `cycles.use_motion_blur = False`.
- Check motion with motion blur ON (every ~8th finished frame), not only with blur-free stills: sparks looked fine in
  stills and like confetti in the render.
- Pick the HDRI rotation on purpose (outdoor.build picks it at random): the photo's sun goes behind the camera.

Notes for next video:
1. Phones are held with an open palm (no finger curl): add a grip pose for hands.
2. Shots 6 and 8 hold one framing for 2.5 s or more: add a reframe.
3. Claudia's face goes dark red over the glowing rings: add a fill light on faces near glowing ground.
4. The wide finale shows a lot of flat lawn: use outdoor.lawn() grass or a lower camera.

## quicksand (2026-12-20): "Quicksand Won't Swallow You Whole 😨"
- Beach kit set (wet pool with a Wave modifier, lumpy sand collars, sliding tide sheet) + a light-blue cutaway stage.
  Sets swap on hard cuts (`world_cam` / `reframe` `"in": "cut"`), so no whip crosses empty space.
- Cast: tools/cast.py picked Rosalynx, but she is a static sculpt (no skeleton): swapped for Carla. The picker should
  skip her for any acting role.
- `quicksand.Actor`: centred on the hips (Manuel stands 8 cm off his import root, which also garbled the chest print),
  `put_hip` (sit / lean), `grip` (real closed fist), `yelp` (jaw). `dye_shoes` recolours the scan's shoes and
  `make_sneaker` cuts one out as a prop. `recentre` a curve before `pop_in`, or it scales about the world origin.
- stb.hide_sets un-hides objects that were only hide_render=True: filter them out or delete them.
- Nobody may change place inside a whip: a teleport under motion blur ghosts (found only in the finished file).
- weathered_planks was in ASSETS.md but not in licenses.json, which stopped assembly after the render: check licences
  (`tools/credits.py`) before the final.

Notes for next video:
1. The woman's fall at the end of the tug of war is off camera (we are on his face): give the gag its own framing.
2. Blue water streams read as ribbons: try a droplet or sheet flow.
3. The cutaway's wide shots leave the upper half plain blue: frame tighter or put something there.
- Status: uploaded to YouTube by the user (told 2026-12-20). The local .mp4 files are the first full render (13:58), which still has the ~3-frame ghost of
  the woman just before shot 14. The fix (cut into shot 14) is in the code but was never rendered to a finished file: the user
  stopped the re-render and does not need it.

### domino_chain: work in progress (2026-12-20, paused at the usage limit)

Script approved, voice recorded (1290 frames, 53.75 s), set builds, stills of shots 1-4 seen. Shots 5-9 not looked at yet; no final render,
no thumbnail scripts. New helpers: lib/rigid.py (falls baked from a scratch scene), lib/domino.py, lib/limb.py (world-space hands/feet).
Works: all 13 dominoes fall for real (3.2 s), number 13 lands on "billion", true-scale giants beside the house, dust.
To fix, seen in the first stills:
- limb.touch/reach miss their targets (finger 0.84 m, cotton 1.25 m, shot 5 palms 0.24-0.48 m): cause not found. The fingertip is missing from the hook.
- Pips are carved but not black (ink material not showing on the pip faces).
- Table, wooden demo dominoes and tree backdrop too dark; brighter backdrop, lighter wood, fewer black trunks.
- Cotton looks like wire: finer, denser, softer fibres. Table grain is blurry in the macro.
- Cloud does not swallow number 29's top. Chest print is cut by Mike's hoodie.
- Framing: number 13 cropped at the right in shots 1 and 4; trio partly out of frame in shot 2.
Then: stills of shots 5-9, motion-blurred frames, thumbnail (copy quicksand_*), tools/credits.py, make.py final domino_chain, QC.

## LTX-only tests (2026-12-21)
- User: "create new video using ltx" -> LTX only (no Blender), characters speak the lines with LTX-2.5's own voices (option 1:
  fixed voice text per character + seeds picked by whisper match and pitch, tools/ltx_dialogue.py). grease_fire dialogue.json
  (14 lines) approved; clips 1-2 made (realistic golden-hour look, hose in hand, safety distance). Clip 1's Nathan came out
  261 Hz (shouting or a female voice): add an expected pitch range per character before the next clips.
- Speed (same 4 s clip): 704x1280 8+3 steps 100 s, 512x896 88 s, 512x896 8+2 80 s -> keep 704x1280. Most of a take is model
  loading + Gemma text encoding. Keeping models loaded between takes filled the 32 GB RAM (step 3.8 s -> 28 s): unload per take.
  HDR (SDR-to-HDR IC-LoRA) needs the bf16 22B model: not possible on 12 GB VRAM / 32 GB RAM.
- Snyder-style Superman vs Doom (private test, DC/Marvel, never for the channel): one 8 s clip (193 frames) with three shots,
  two hard cuts and two speakers, lines exact, 149-171 s. User: seed 7 is better, stick to the 3D animation style
  (renders/tests/ltx_snyder/prompt.txt). Multi-shot clips are the efficient unit: ~6 per 45 s Short.

## bear_play_dead (LTX only, 2026-12-21, made while the user was away)
- Topic from a trend check in Chrome: our best Shorts are survival myths (falling elevator 2.5K, quicksand 2.4K);
  the genre leader's recent hits are danger/animal Shorts. Facts: NPS "Staying Safe Around Bears" (research.md).
- `tools/ltx_auto.py`: each clip seed 7 first, then 21/11/3/42 until whisper match >= 0.85, speech inside the clip and
  per-speaker pitch fits (male < 185 Hz, female > 165 Hz); every take kept with a frame strip for an eye check.
  `tools/ltx_assemble.py`: picked takes joined with hard cuts, per-clip `trim_start_frames` (LTX fades in from black
  over ~6 frames), whisper captions (initial_prompt = script, so spelling matches), 1080x1920 lanczos, -14 LUFS,
  thumbnail card as the last 1 s, ALAC, Veyra lead-in, upload.txt with altered content = Yes.
- Results: 5/6 clips passed on seed 7. Clip 3 passed the audio checks but showed two identical rangers (eye check
  caught it; prompt now "the ranger alone, one single woman"). Clip 5: a one-word shouted "What?!" came out squeaky on
  3 seeds -> line changed to "Wait. Seriously?", seed 3 picked.
- Notes for next video: pyin readings at the 60/70 Hz floor or "None" are gravelly voices, not failures - read
  voiced-frame counts before rejecting; avoid one-word shouted lines for male characters; 3 refine steps at
  704x1280 kept (user: good enough and faster). A background run was killed once for low RAM: ComfyUI kept ~17 GB
  after the run; POST /free before starting anything else.

## power_line_v2 (2026-12-22): same Short, new effects (user on shots 1 and 6: "amazing too good")
- `scripts/shots/power_line_v2.py` opens the finished power_line world.blend (never saved over) and swaps the effects: additive
  rings (light on the asphalt, not paint), ballistic sparks that bounce and cool, branching arcs, glass trousers with current
  inside, glass ghost, curled fingers round phones, face fill light, lens pushes. Voice, script and timing unchanged.
- "heat" is a reserved attribute name in Cycles (fire grid): a mesh attribute with that name reads 0. Use "hotness".
- Confetti sparks were camera blur smearing each streak into a plank: `camera_tubes()` parents them to the camera.
- Three Blenders side by side on frame ranges (`--as-is --final`): 1138 frames in 10 min 40 s vs 13.1 min with one; ~9.4 GB VRAM.
- outdoor.lawn() on the verge looked dark and patchy with a visible end: removed.
- C++ motion guide (github cth9191/cpp-motion-guide) tested on power_line: 25x faster, but no textures/reflections; not for finals.
- User, 2026-12-22: thumbnail is a separate file only, and no 2 s lead-in copy (config thumbnail_tail and lead_in = 0).

Notes for next video:
1. Effect setup took ~2.5 min with the GPU idle: cache camera matrices and avoid per-frame scene updates.
2. The finale is still a third lawn; the neighbours' arms are very dark on the shadow side.

## Shared code updated from power_line_v2 (2026-12-22)
- `scripts/lib/effects.py`: rings, sparks, lightning, see-through clothes with current, glass people, face light, finger curl, lens
  pushes. Topic modules call them in `def effects(w):`. Rebuilt power_line_v2 from it: 12 of 13 frames identical, last shot a hair off.
- `tools/render_parallel.py` (used by make.py / make_long.py): up to 3 Blenders, count chosen from measured memory. Test: 107 frames, 55 s.
- No hashtags = the build stops at voice / final. Veyra tool deleted. qc.py now counts single-set render time (it said 0.0 min).

## Five survival Shorts in one batch (2026-12-22): lightning_hair, forest_floor, nuclear_flash, wildfire_car, rip_current
- Topics came from a trend check; the user waived script approval for these five only.
- `scripts/lib/story.py`: shared acting (stand, reach, run, lie, crouch, sit_in_car), signs, arrows, fire, smoke, heat threads, cloud
  billows, apartment block. `tools/stills.py <topic> --shots 1,3 --at 0.5,0.9 --jobs 1`: full-quality check frames in ~1.5 min.
  `scripts/thumbs/scene_hero.py`: thumbnail hero from any finished world.blend.
- Render time is the processor's, not the graphics card's: these scenes leave it half idle. The lawn hair and motion blur cost most
  (lightning: 2.9 s/frame, 1.4 without both). A second Blender on the same video roughly doubles the speed and needs ~14 GB more RAM.
- Three at once ran out of memory: at most two Blenders on scenes with grass and big trees.
- The assembly vignette (PI/5) plus storm light came out too dark: dark scenes need script.json `finish` (gamma 1.2, vignette PI/9).
- Keyframe trap: a pose keyed a few frames before a cut slides from the previous key. Add a hold key on the last frame of the shot before.

Notes for next video:
1. Check brightness on an assembled frame, not only on the render.
2. A strike or splash seen for under half a second is missed: give the shot's main event 1.5 s.
3. Seated legs: look under the car; shoes went through the floor.

## tidal_mud: first Short rendered with Three.js (2026-12-23, user asked to see one)
- `three/` (see three/README.md) renders the frames in headless Chrome; voice, captions, sound, encode and QC are the usual tools
  (script.json `"frames_dir": "frames_three"`). All 839 frames at native 1080x1920, 96 samples: 3 min 24 s (6 pages) / 4 min 2 s
  (5 pages, while test stills also ran). Reference: power_line_v2 in Blender, 1138 frames at 720p in 10 min 40 s.
- One page left the graphics card at 31 %; six pages: 97 %. Spare power went into samples (48 -> 96).
- Mike's download has no face shapes, so `three/lib/face.js` makes jaw, brows and smile in code; he does have teeth and a tongue.

Notes for next video:
1. Shadows and bounce light are approximations: contact under feet and inside the jacket is weaker than in Cycles.
2. The jeans show a light patch between the legs in wide steps; the hair cap edge shows in close-ups.
3. Mountains and forest are painted noise: fine out of focus, soft when sharp. Use real terrain or photo textures.
4. A new topic needs its own scene code: the outdoor kit (grass, trees, street) is not ported.

## tidal_mud rebuilt, and its rules wired into every new Short (2026-12-23, user: "fix all of the above and wire all these setting")
- New script (104 words, 32.1 s, 18 shots). Rules: tools/watch_rules.py (validator); sound: tools/sound_design.py; make.py knows Three.js.
- Three.js library gained hair strands, a real treeline, glacier ice, sock, lost shoe, normal repair. 771 frames at 96 samples, 5 pages.
- Shader patches are chained .replace() calls: one misplaced bracket makes a fix silently do nothing. Print raw values early.

Notes for next video:
1. Captions sit at 69 % of the height: frame close-up faces so the chin stays above that.
2. thin_ice and avalanche need faces, rising, loop, sound and sfx fields before the validator lets them through.

## Three.js is the default renderer (2026-12-23, user: "update the project to build with same for every new video")
- Shared library lib/topic.js + lib/outdoor.js, `make.py scene`, light plants (tools/three_lite.py), automatic credits. A test Short built from
  the starter went through render, thumbnail, assembly and QC. tidal_mud uses the library; its frames are unchanged except Claudia in shot 13,
  who now stands on the sand (she floated a little). The finished video still has the old shot.
- Manuel's stored head normals are about 45 degrees off (dark face): recomputed on load.

Notes for next video:
1. The forest HDRI shows a football goal behind the trees: use close trees or another HDRI. The beach set is plain: add rocks, driftwood.
2. Six sets on one page need 10 GB of video memory: one or two sets per topic.

## thin_ice and avalanche, both Three.js (2026-12-23)
- New: lib/winter.js (lake ice with a growing hole, avalanche cloud, packed snow, snow on people), lib/smooth.js (round head outlines for the whole
  cast), boot prints, real seal. thin_ice: 15 shots, 35.6 s. avalanche: 14 shots, 35.4 s.
- **No added clothes** (user: "it looks like a cheap creator has built this"): fitted jackets and caps were removed; people wear their scanned clothes.
- Black strip, 8 px, right edge of every earlier video: FFmpeg 8.1 yuv420p -> gbrp at width 1080. Fixed in tools/assemble.py; QC has "black edges".
- A page that runs out of video memory saved black frames, then hung. Now: no black frame is saved, a stalled render stops after 150 s, frames are
  written whole; heavy scenes set `"render_jobs": 3` in script.json.

Notes for next video:
1. Look at the finished thumbnail at full size before the long render: fake-looking joins (face in snow, spit) only show there.
2. An open mouth with raised corners looks happy: use smile -1, sad .6-.7, jaw 12-17 for fear.
3. A face without neck and shoulders looks like a mask: always show some of the body.
4. T-shirts in winter are a compromise: for cold topics offer the user people scanned in winter clothes first.

## alligator_zigzag and brake_failure, both Three.js (2026-12-23, user: "Approve both, download the models and build the videos")
- New: lib/terrain.js (own landscapes, roads, guardrail), lib/gator.js (alligator with walk, gallop, bite), lib/car.js (open car, wheels and steering
  wheel cut out of a single-mesh download, people seated with hands on the wheel). alligator_zigzag: 14 shots, 34.5 s. brake_failure: 14 shots, 32.1 s.
- Single-mesh downloads can still move: weld the points, split into connected parts, group them by place (car.js does this in the browser).
- A car's camera must look over the windscreen frame (y about 2.0) and the sun visors are left out, or they cover the faces.

Notes for next video:
1. Fast effects (sparks) look like flat confetti in the check frames (few motion-blur samples): judge them in a full-quality frame.
2. When the camera must change side around a moving car, use a cut (two camera keys 0.04 s apart); a sweep passes too close and crops the car.
3. Screams: smile -.25 (smile -1 closes Manuel's lips), jaw at most 18 for Manuel and 13 for Carla: wider shows her side teeth as fangs.

## falling_tree, Three.js (2026-12-28, user approved the script)
- New: lib/timber.js (fir with a real break, stump, splinters, glass trunk with snapping fibres), close-up plant copies (`HD` in tools/three_lite.py),
  a forest lane with two sizes of fir. 16 shots, 34.5 s.
- A tree falling straight at the lens looks upright: put its base 3-5 m to one side and turn it 14-19 degrees, people 15 m out, crown above them.
- HDRIs je_gray_park and autumn_park give a dark sky; clarens_midday is bright with clouds and has no buildings.
- Five pages of this scene peak at 11.3 of 12.3 GB: four pages (`render_jobs` 4).

Notes for next video:
0. Check caption height on an assembled frame of every running shot: small distant faces sank onto the caption line (69 %) in shots 6 and 16.
1. Sitting people crease at the hip and shirts stretch: frame them from the chest up, or let them lean back on their hands.
2. Sweeping dust needs small, bright puffs: big brown ones look like a flat band.

## earthquake_doorway, Three.js (2026-12-28, user approved the script; techniques from the ErikDoesVFX video)
- New: lib/impact.js (three sizes of rubble, dust near the lens, building shake, slow motion, skin pores and plaster dust), lib/facade.js (apartment
  front from the Poly Haven kit with a ledge that falls), a road that ripples, growing cracks, a car roof that dents. 14 shots, 34.6 s.
- Nathan's and Sophia's stored arm normals were 38-81 degrees off (dark patches): repaired at load (people.js), like Manuel's.
- Sophia's chin smudges came from face.js darkening the inside of the mouth, not from her scan: fixed.
- Shader derivatives (dFdx) inside an `if` give stitch-like dots along collars and beards: compute them outside the `if`.

Notes for next video:
0. Look at a face crop at full size before the long render: the stitch dots and white eyes did not show in the small sheets.
1. Shake above ~.4 blurs faces: strong shake only where no face matters, or as one short hit.
2. Hands moving from low to overhead pass through the face: send them outward on the way.
3. Place falling things for the thumbnail below the text (top quarter).

## 2026-12-29: earthquake_doorway_v2 (upgraded version, the first file stays until the user picks one)

Filmed dust (lib/footage.js), breaking panes, torn plaster and rubble that stay (lib/damage.js), recorded runs in shots 2, 9, 10, 11 (lib/mocap.js), dust building up on the people, new sounds glass_smash, debris, boom (tools/sound_design.py). 712 frames in 175 s with 4 pages, 9.9 GB video memory. `past(st)` in the topic = what is already broken at each point of the story.

Notes for next video:
1. Plan light that reacts (dust dimming the sun), slight lens dirt/flare and recorded falls/ducking from the start.
2. The ledge falls in shot 3, 5 and 11 although it is gone after 5: write destruction so each piece falls once.
3. Two or three big effect moments per Short, one main one.
4. Dark hair greys much faster than cloth: keep dust under .25 until the big crash.

## 2026-12-30: dust_wall, the first whole Short in Unreal Engine 5.9 (MetaHuman people, Downtown West town, own desert)

- One file per film: `unreal/scripts/<topic>.py` (people, move, face, camera, dust per shot; `SET` = place), run by `python unreal/render.py <topic>` or `make.py final` (script.json `"renderer": "unreal"`, `"unreal": {sets, assets}`).
- New: `pose.py` (bend, twist, reach with a hand on top of a recorded move), eight more faces, `dustfx.py` (dust wall, storm cloud, cold air), clothes that follow, mud splats, movement memory (`Saved/py/bakes.json`: an unchanged shot is ready in 0.2 s instead of 15 s).
- Speed, measured: 0.6 s per full-quality picture when the frames run on (skipping frames for a check is 3 times slower); motion check of a shot: `CHECK=1 RES=720x1280 TS=4 SHOTS=5` = 0.15-0.25 s per picture. The graphics memory is full (11.8 of 12.3 GB): never two Unreals.

Notes for next video:
1. Keep people out of tree shade (x 1700-2300, y -600..-350 on the town square is clear): faces look twice as good in sun.
2. Exposure in `camera()` : a HIGHER number is BRIGHTER. Walks from the crowd pack travel by the root (244 cm/s him, 207 her); actor scale must be keyed when a scale matters.
3. Place people at ground level before a shot, never below the ground: hair reacts to the jump. Calm shots: `r.HairStrands.Simulation 0`.
4. A far dust wall needs big soft billows (Wild 2-5, low Dens), or it looks like bushes.
5. Times of the whole film: town 605 s, desert about 2 min (15 shots, 851 pictures, full quality), assembly 5 min (3 of them the last encode: next thing to speed up; clips could be encoded while the next shot renders), voice 2.8 min.
