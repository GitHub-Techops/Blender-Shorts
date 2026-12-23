# Three.js renderer (2026-12-23)

Renders a Short's frames in headless Chrome on the graphics card instead of Blender; voice, captions, sound, encode and QC stay the
same (`tools/assemble.py`, `tools/qc.py`; script.json `"frames_dir": "frames_three"`).

- `npm install` once in `three/`. Topic file: `topics/<topic>.js`, one function per shot, each a pure function of time (no state).
- `python three/stills.py <topic> 6 8@.75`: full-size check frames and `out/sheet.png` (seconds).
- `python three/render.py <topic> --jobs 5 --n 96 --force [--shots 2,6]`: all frames, native 1080x1920. Several pages share the work;
  one page leaves the graphics card at about 30 %, five or six reach about 97 %. Six pages peaked at 11 GB of video memory.
- `lib/engine.js`: every frame is the average of `--n` renders with jittered time, lens, pixel, sun and sky light, which gives motion
  blur, depth of field, edge smoothing and soft shadows; planar reflections for wet ground.
- `lib/people.js`: poses the project's .glb people; `lib/face.js`: face shapes (jaw, brows, smile) for people without any (Mike).
- `lib/hair.js`: real strands over a hard hair cap (Mike). `lib/people.js` also repairs broken normals and names each mesh
  (`userData.part`): the loader renames meshes, so match parts by that, never by mesh name.
- `lib/world.js`: mud, water (`edge` = shoreline), mountains, forest, glacier ice, grains, clothes (mud, sock, shirt print). By hand: `assets_used.json` (credits).
