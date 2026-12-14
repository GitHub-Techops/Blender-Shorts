"""Render shots of a video headless, resumably.

Usage: blender.exe -b --python scripts/render_shots.py -- <topic or folder> [shot numbers...] [--profile standard|hero]
       [--samples N] [--scan]

  (default)  final frames with the 'standard' profile (config/render_profiles.json) -> frames/shotNN/
  --profile  another render profile for these shots (e.g. hero for a key close-up); same frames/ folder
  --preview  legacy low-quality pass (user rule 2026-12-09: never shown; kept only for tooling tests)
  --check    full quality, only the first, middle and last frame (into frames_check/; for fixing a shot fast)
  --redo     delete the shot's frames first, then render them all again
  --scan     build every shot without rendering, only to record which asset folders each shot loads.

Every build records the asset folders the shot loaded in videos/<topic>/assets_used.json
(tools/credits.py turns that into the licence credits). A shot whose folder already holds all its frames
is skipped; a partly rendered shot continues from its first missing frame.
After each build the scene is saved to videos/<topic>/blend/shotNN.blend (compressed, recoverable and
openable in Blender to inspect or hand-fix a shot); --no-blend skips that.
"""
import importlib
import json
import os
import sys
import time

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import common, director, speed  # noqa: E402  (same module objects the shot scripts use)

args = sys.argv[sys.argv.index("--") + 1:]
samples = None
if "--samples" in args:
    i = args.index("--samples")
    samples = int(args[i + 1])
    del args[i:i + 2]
profile = None
if "--profile" in args:
    i = args.index("--profile")
    profile = args[i + 1]
    del args[i:i + 2]
size = None                                # --size 720x1280: test another render size (same 9:16 framing)
if "--size" in args:
    i = args.index("--size")
    size = tuple(int(v) for v in args[i + 1].lower().split("x"))
    del args[i:i + 2]
frames_override = None                     # --frames-dir frames_720: write test frames beside the real ones
if "--frames-dir" in args:
    i = args.index("--frames-dir")
    frames_override = args[i + 1]
    del args[i:i + 2]
save_blend = "--no-blend" not in args
if not save_blend:
    args.remove("--no-blend")
check = "--check" in args                  # full quality, only first / middle / last frame -> frames_check/
redo = "--redo" in args                    # delete this shot's frames first (after a fix)
for flag in ("--check", "--redo"):
    if flag in args:
        args.remove(flag)
mode = "final"
for flag in ("--preview", "--scan"):
    if flag in args:
        mode = flag[2:]
        args.remove(flag)
topic, wanted = args[0], [int(a) for a in args[1:]]
# A topic name means videos/<topic>; a path (with a slash) is a test folder, e.g. renders/tests/manifest_smoke
vdir = os.path.join(ROOT, topic) if ("/" in topic or "\\" in topic) else os.path.join(ROOT, "videos", topic)
topic = os.path.basename(os.path.normpath(vdir))
script = json.load(open(os.path.join(vdir, "script.json"), encoding="utf-8"))
manifest = director.flat_shots(script)
try:
    shots_mod = importlib.import_module(f"shots.{topic}")
except ModuleNotFoundError:
    shots_mod = None                       # every shot must then be a director (manifest) shot
checks_path = os.path.join(vdir, "checks.json")
checks = json.load(open(checks_path)) if os.path.exists(checks_path) else {}


def build(n, frames, quality):
    """Manifest shots go to lib/director.py; custom shots to scripts/shots/<topic>.py."""
    shot = manifest[n - 1]
    if director.is_director_shot(shot):
        checks[str(n)] = director.build_shot(shot, frames, quality=quality, script=script)
        with open(checks_path, "w") as fh:
            json.dump(checks, fh, indent=1, sort_keys=True)
        return
    if shots_mod is None:
        raise SystemExit(f"shot {n} has no manifest build fields and scripts/shots/{topic}.py does not exist")
    shots_mod.build(n, frames, quality=quality)
tl = json.load(open(os.path.join(vdir, "timeline.json")))
log_path = os.path.join(vdir, "render_log.jsonl")
used_path = os.path.join(vdir, "assets_used.json")
used = json.load(open(used_path)) if os.path.exists(used_path) else {}
STEP = 2 if mode == "preview" else 1
frames_dir = frames_override or ("frames_preview" if mode == "preview" else "frames")


def record_assets(n):
    used[str(n)] = sorted(common.USED_ASSETS)
    with open(used_path, "w") as fh:
        json.dump(used, fh, indent=1, sort_keys=True)
    if save_blend and mode != "preview":
        bdir = os.path.join(vdir, "blend")
        os.makedirs(bdir, exist_ok=True)
        path = os.path.join(bdir, f"shot{n:02}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, compress=True, relative_remap=False)
        print(f"[render] shot {n}: scene saved to {path}", flush=True)


def render_world():
    """Single-set mode (script.json "world", lib/world.py): build the one scene once, then render each wanted
    shot's stretch of the global timeline into frames/shotNN/f_####.png (numbered from 1 per shot as before)."""
    from lib import world
    common.USED_ASSETS.clear()
    t0 = time.time()
    w = world.build(script, tl, vdir, shots_mod, quality=profile or ("final" if mode == "scan" else mode))
    world.check(w)
    for s in tl["shots"]:
        used[str(s["shot"])] = sorted(common.USED_ASSETS)
    with open(used_path, "w") as fh:
        json.dump(used, fh, indent=1, sort_keys=True)
    scene = bpy.context.scene
    if save_blend and mode != "scan":
        bdir = os.path.join(vdir, "blend")
        os.makedirs(bdir, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(bdir, "world.blend"), copy=True, compress=True,
                                    relative_remap=False)
    if mode == "scan":
        print(f"[render] world: assets {sorted(common.USED_ASSETS)}", flush=True)
        return
    if samples:
        scene.cycles.samples = samples
    if size:                                    # after the path is baked: same 9:16 framing, other pixel count
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.render.resolution_percentage = 100
        print(f"[render] size override {size[0]}x{size[1]}", flush=True)
    scene.render.use_persistent_data = True
    build_s = time.time() - t0
    for s in tl["shots"]:
        n, frames, fs = s["shot"], s["frames"], s["frame_start"]
        if wanted and n not in wanted:
            continue
        out_dir = os.path.join(vdir, "frames_check" if check else frames_dir, f"shot{n:02}")
        os.makedirs(out_dir, exist_ok=True)
        if redo or check:
            for f in os.listdir(out_dir):
                if f.endswith(".png"):
                    os.remove(os.path.join(out_dir, f))
        if check:
            for f in sorted({1, (frames + 1) // 2, frames}):
                scene.frame_set(fs + f)
                b = speed.blur_for(scene, fs + f)
                if b is not None:
                    scene.render.use_motion_blur = b
                scene.render.filepath = os.path.join(out_dir, f"f_{f:04}.png")
                bpy.ops.render.render(write_still=True)
            print(f"[render] shot {n}: check frames in {out_dir}", flush=True)
            continue
        done = {f for f in os.listdir(out_dir) if f.startswith("f_") and f.endswith(".png")}
        # script.json "frame_step": 2 renders every 2nd timeline frame (a 12 fps video, same timing); the
        # shot's files are numbered 1.. over the frames actually rendered.
        step = int(script.get("frame_step", 1))
        gl = [g for g in range(fs + 1, fs + frames + 1) if (g - 1) % step == 0]
        missing = [k for k in range(1, len(gl) + 1) if f"f_{k:04}.png" not in done]
        if not missing:
            print(f"[render] shot {n}: complete, skipped", flush=True)
            continue
        g0, g1 = gl[missing[0] - 1], gl[-1]
        scene.frame_step = step
        segs = [(a, b, bool(v)) for a, b, v in scene.get("blur_ranges", [])] or [(1, tl["total_frames"], scene.render.use_motion_blur)]
        t1 = time.time()
        scene.render.filepath = os.path.join(out_dir, "g_####")
        scene.render.use_file_extension = True
        scene.render.use_overwrite = True
        for a, b, blur in segs:
            a, b = max(a, g0), min(b, g1)
            a += -(a - 1) % step                       # stay on the same frame grid across blur ranges
            if a > b:
                continue
            scene.frame_start, scene.frame_end = a, b
            scene.render.use_motion_blur = blur
            bpy.ops.render.render(animation=True)
        for k, g in enumerate(gl, 1):                  # global numbers -> per-shot numbers
            src = os.path.join(out_dir, f"g_{g:04}.png")
            if os.path.exists(src):
                os.replace(src, os.path.join(out_dir, f"f_{k:04}.png"))
        rec = {"shot": n, "mode": "world", "profile": scene.get("render_profile"), "frames": len(missing),
               "build_s": round(build_s, 1), "render_s": round(time.time() - t1, 1), "samples": scene.cycles.samples,
               "pct": scene.render.resolution_percentage, "frame_step": step,
               "blur_frames": sum(max(0, min(b, g1) - max(a, g0) + 1) for a, b, v in segs if v),
               "s_per_frame": round((time.time() - t1) / len(missing), 2)}
        build_s = 0.0
        with open(log_path, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print("[render] done", rec, flush=True)
    print("[render] all requested shots finished", flush=True)


if script.get("world"):
    render_world()
    raise SystemExit(0)

for s in tl["shots"]:
    n, frames = s["shot"], s["frames"]
    if wanted and n not in wanted:
        continue
    if mode == "scan":
        common.USED_ASSETS.clear()
        build(n, frames, "final")
        record_assets(n)
        print(f"[render] shot {n}: assets {used[str(n)]}", flush=True)
        continue
    out_dir = os.path.join(vdir, "frames_check" if check else frames_dir, f"shot{n:02}")
    os.makedirs(out_dir, exist_ok=True)
    if redo or check:
        for f in os.listdir(out_dir):
            if f.endswith(".png"):
                os.remove(os.path.join(out_dir, f))
    if check:
        common.USED_ASSETS.clear()
        build(n, frames, profile or mode)
        scene = bpy.context.scene
        if samples:
            scene.cycles.samples = samples
        scene.render.use_persistent_data = True
        for f in sorted({1, (frames + 1) // 2, frames}):
            scene.frame_set(f)
            b = speed.blur_for(scene, f)
            if b is not None:
                scene.render.use_motion_blur = b
            scene.render.filepath = os.path.join(out_dir, f"f_{f:04}.png")
            bpy.ops.render.render(write_still=True)
        print(f"[render] shot {n}: check frames in {out_dir}", flush=True)
        continue
    done = {f for f in os.listdir(out_dir) if f.endswith(".png")}
    missing = [f for f in range(1, frames + 1, STEP) if f"f_{f:04}.png" not in done]
    if not missing:
        print(f"[render] shot {n}: complete, skipped", flush=True)
        continue
    t0 = time.time()
    common.USED_ASSETS.clear()
    build(n, frames, profile or mode)
    record_assets(n)
    scene = bpy.context.scene
    if samples:
        scene.cycles.samples = samples
    build_s = time.time() - t0
    # One animation with persistent data: the scene stays on the GPU between frames.
    scene.render.use_persistent_data = True
    scene.frame_step = STEP
    scene.render.filepath = os.path.join(out_dir, "f_####")
    scene.render.use_file_extension = True
    scene.render.use_overwrite = False                 # keep frames that already exist
    # lib/speed.py may ask for motion blur only on some frame ranges: render those ranges in turn
    segs = [(a, b, bool(v)) for a, b, v in scene.get("blur_ranges", [])] or [(1, frames, scene.render.use_motion_blur)]
    t1 = time.time()
    for a, b, blur in segs:
        a = max(a, missing[0])
        if a > b:
            continue
        scene.frame_start, scene.frame_end = a, b
        scene.render.use_motion_blur = blur
        bpy.ops.render.render(animation=True)
    rec = {"shot": n, "mode": mode, "profile": scene.get("render_profile"), "frames": len(missing), "build_s": round(build_s, 1),
           "render_s": round(time.time() - t1, 1), "samples": scene.cycles.samples,
           "pct": scene.render.resolution_percentage,
           "blur_frames": sum(b - a + 1 for a, b, v in segs if v),
           "s_per_frame": round((time.time() - t1) / len(missing), 2)}
    with open(log_path, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print("[render] done", rec, flush=True)
print("[render] all requested shots finished", flush=True)
