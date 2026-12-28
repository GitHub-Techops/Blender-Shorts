# Three.js renderer (2026-12-23, default for every new Short)

Renders a Short's frames in headless Chrome on the graphics card instead of Blender; voice, captions, sound, encode and QC stay the
same (`tools/assemble.py`, `tools/qc.py`; frames in `videos/<topic>/frames_three/`).

- `npm install` once in `three/`. Topic file: `topics/<topic>.js`, one function per shot, each a pure function of time (no state).
- `python three/stills.py <topic> 6 8@.75`: full-size check frames and `out/sheet.png` (seconds).
- `python three/render.py <topic> --jobs 5 --n 96 --force [--shots 2,6]`: all frames, native 1080x1920. Several pages share the work;
  one page leaves the graphics card at about 30 %, five or six reach about 97 %. Six pages peaked at 11 GB of video memory.
- `lib/engine.js`: every frame is the average of `--n` renders with jittered time, lens, pixel, sun and sky light, which gives motion
  blur, depth of field, edge smoothing and soft shadows; planar reflections for wet ground.
- `lib/people.js`: poses the project's .glb people; `lib/face.js`: face shapes (jaw, brows, smile) for people without any (Mike).
- `lib/hair.js`: real strands over a hard hair cap (Mike). `lib/people.js` also repairs broken normals and names each mesh
  (`userData.part`): the loader renames meshes, so match parts by that, never by mesh name.
- `lib/world.js`: mud, water (`edge` = shoreline), mountains, forest, glacier ice, grains, clothes (mud, sock, shirt print).
- `lib/topic.js`: `start({topic, sets, extras, sceneOf, load, shots})` loads fonts, cast (script.json `roster`), sets and the cutaway stage;
  `pose`, `walk(person, t)`, `cam`, `wob`, `xray(person, k)`, `glow`, `arrow`, `t.word(shot, 'word')`, `t.show(set, ...people and props)`.
- `lib/winter.js`: `winterSky` (HDRI + matching sun), `Ice` (sheet with a hole that grows, cracks), `plates`, `drops`, `lumps`, `Puffs` (breath, avalanche
  cloud), `Pack` (snow wall round a buried person), `slope`, `snowOn(person)`, `snowy(trees)`, `straight` (long tool, grip at the origin).
- `lib/smooth.js`: rounds the outline of every scanned head (applied to the whole cast when a page loads).
- `lib/wardrobe.js`: a loose knitted hat. No added clothes on people.
- `lib/terrain.js`: own landscapes: `terrain(H, ...)` (height function + PBR ground + painted second texture), `grow(id, spots, H)` (many plants, culled in chunks), `sky`, `road(R, z0, z1)` with lines, `rail` (steel guardrail).
- `lib/gator.js`: `Gator` (alligator that walks, gallops, bites; `mouth()` gives the point between the jaws). Example: `topics/alligator_zigzag.js`.
- `lib/car.js`: `Car` (open car: turning wheels and steering wheel, `seat(person, "driver" | "other")`, `rim(deg)` for hands, `w(x, y, z)` car space -> world, any paint colour). Cameras must look over the windscreen frame (y about 2.0-2.1) or the frame cuts the faces. Example: `topics/brake_failure.js`.
- `lib/impact.js`: heavy destruction: `Rubble` (three sizes, bounces, settles), `Dust` (bursts + thin haze at the lens), `shake` (rumble that builds, hits), `slow` (slow motion), `skin(person)`
- `lib/footage.js` filmed dust as cards in the scene (`python tools/footage_cut.py` first); `lib/mocap.js` recorded runs (`Run.load('09_01')`); `lib/damage.js` breaking windows, torn plaster, raw brick edge. Example: topic `_vfx_test` shot 11 (a test, never a video).
  (pores for close-ups, `.dust` = plaster dust). `lib/facade.js`: apartment front from the Poly Haven kit, its carved ledge can fall. Test page: `_impact_test`.
- `lib/timber.js`: `Tree` (a real fir that breaks: stump, splinters, falling top; `set({at, yaw, tilt, slide})`, `only` + `mat` for a glass trunk). Uses `fir_tree_01_hd`,
  the close-up copy made by `tools/three_lite.py` (`HD`); the normal light copy's needles look like bamboo near the camera. Example: `topics/falling_tree.js`.
- `lib/outdoor.js`: `build('park'|'backyard'|'street'|'city'|'forest'|'beach', engine, {sunAt, bare, seed, hdri})`; `bare: [[x, z, r]]` keeps grass away.
- `render.py` records `assets_used.json` from what the page loaded, unless the file on disk already covers it.
- Every cast member with a skeleton works (mike nathan manuel claudia carla sophia; not rosalynx). Strong `sad` + `brow` stretches the scans'
  faces: keep both at or below .6 in close-ups. `python three/stills.py _kit_test 1@0 ... 14@0` shows all sets, faces and the x-ray.
