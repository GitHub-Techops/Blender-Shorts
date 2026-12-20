# Simulation and realism notes

The useful parts of `arjun988/blender-skills` (94 skills, read 2026-12-20), adapted to this pipeline. The rest is game export,
other art styles and live MCP control, which we don't use. Where that repo disagrees with CLAUDE.md or `config/`, ours wins
(24 fps, Cycles at our sample counts, Khronos PBR Neutral, not AgX).
Lines marked **(ours)** come from our own builds or judgement, not from the repo. The numbers are starting points, not tested here yet.

## Falling and breaking things (rigid bodies)
1. Apply scale first. Use simple collision shapes: box for slabs and crates, convex hull for shards, mesh only when needed.
2. Floors and walls are passive. Moving things are active, and wait until a **trigger frame** we choose (the spoken word). **(ours)**
3. Start values (friction / bounce): crate 0.5 / low, barrel 0.4 / low, shard 0.6 / low, ball 0.3 / medium-high.
4. Destruction: pre-cut the pieces, hold them still until the trigger, let go, then fix pieces that pass through each other.
5. **Bake before rendering.** We bake to keyframes, so a resumed or single-shot render gives the same motion. **(ours)**
6. Very small things (under ~5 cm): simulate a bigger copy and scale the result down. **(ours, to be tested)**

## Dust, smoke, sparks
- Write the timing first: start, peak and end frame, and which word the peak lands on.
- Approve the motion at low resolution, then raise it. This is for the simulation only: renders we judge stay full quality.
- Keep the smoke domain tight: the action plus 10-20 %. Light it on purpose (key + rim) and cache before the render.
- It has nothing on liquids. Flowing water is still our own open problem (quicksand notes).

## Cloth
| Look | Quality steps | Bending | Notes |
|---|---|---|---|
| Soft dress | 10 | 0.1-0.5 | needs good pins |
| Stiff coat | 6 | 1-3 | |
| Cape / flag | 8 | 0.05-0.3 | more air viscosity |

Apply scale, pin with soft edges, collide against a simple body, and let it settle 20-60 frames before the shot starts.

## Real sizes (check every set against a person)
Door 2.03-2.13 m, eye height 1.6-1.7 m, chair seat ~0.45 m, car height 1.4-1.6 m, brick 6.5 x 21.5 cm.

## Materials
- Never pure black or pure white base colour. Metallic is 0 or 1.
- Roughness: concrete 0.85-0.95, raw wood 0.5-0.7, plastic 0.3-0.6, rubber 0.7-0.9, polished metal 0.1-0.3.
- Wear goes where things get touched: handles, rims, corners, feet; dust on top; undersides stay cleaner.
- Vary repeated objects a little (Object Info > Random): hue +-5 %, value +-10 %.

## Downloaded models: check before building
Real size, origin at the contact point, normals, loose floating bits, polygon count. **(ours)** Also: does a character have a
skeleton, does it stand on its own root, and is the licence in `assets/licenses.json`?

## Dressing a set
Pick one story moment, place 3-7 props that show it, add 1-2 signs of wear, stop. Keep the camera path clear.

---
Parts adapted from blender-skills, MIT License, Copyright (c) 2026 blender-skills contributors. Permission is granted, free of
charge, to any person obtaining a copy to deal in it without restriction, provided this copyright and permission notice is
included. It is provided "as is", without warranty of any kind. Full text: https://github.com/arjun988/blender-skills/blob/main/LICENSE
