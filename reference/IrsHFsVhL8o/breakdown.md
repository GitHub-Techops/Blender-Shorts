# Breakdown: "How Experience Keeps You One Step Ahead" (Zack D. Films)

Source: https://www.youtube.com/shorts/IrsHFsVhL8o, 45.0 s, about 5.7 M views (2026-12-15).
File: 1080x1920 at 30 fps, downloaded with the user's OK on 2026-12-15 for study only. We copy no shots,
characters or wording. Measured with `tools/reference_analysis.py`: `analysis.json` has dense optical flow per frame
(pan, zoom), cuts and faster-whisper word times. `sheet_1..4.png` show frames every 0.5 s.

## Numbers

| Measure | Value | Ours (soda_tab, 2026-12-15) |
|---|---|---|
| Hard cuts | 0 in 45 s | 0 (single-set mode) |
| Frames with a still camera (flow < 0.05 % of width per frame) | about 1 % | holds and slow pushes are common |
| New framing | about every 1.2 s (each 2-4 word phrase) | every 3.3 s (one framing per shot) |
| Zoom direction | flips in -> out -> in about every 1-1.5 s | one push per shot |
| Fast moves (flow > 3 %/frame) | every 3-4 s, on new information or a new place | whips between shots only |
| Narration pace | 2.54 words/s with 0.5-1 s gaps where action plays | 3.6 words/s, few gaps |
| First word | 0.0 s; frame 1 is the payoff (the giant fish leaping) | 0.0 s |

## Technique (no content)

1. **Every phrase is shown.** The noun in each 2-4 word phrase gets the frame: "giant fish" puts the fish
   in the whole frame, "the others saw" shows their faces, "drove" shows the car kicking up dust, "for
   decades" shows old photos in the tackle box, "right hook" is a macro of a hand taking a hook.
   The camera **changes subject**, not only its angle.
2. **Shot sizes rotate:** wide (where everyone is) -> medium (faces, reactions) -> close (the object named).
3. **Foreground depth:** chairs, rods, rocks and a hand close to the lens give parallax as the camera moves.
   The ending uses a foreground hand with the hero walking away behind it.
4. **Travel through one world.** A new place is reached by flying there through the same set. No cuts.
5. **Effects in the world:** a ripple ring on the water marks "the best areas", and a glow spot sits under the
   hero's chair.
6. **Breathing room:** short silences let an action finish before the next line.

## What we took into code

- `config/style_profile.json` camera.rhythm + `scripts/lib/world.py`: each world shot is split at phrase
  boundaries about every 1.3 s. Shot size, angle and push/pull follow cycles. `world_cam.reframe` sets per-word
  framings (and other targets) by hand.
- Still to do per video: register anchors for every noun the narration names, so reframes can change subject
  (the biggest difference left).
