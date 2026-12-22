"""Render shots of a video headless, resumably.

Usage: blender.exe -b --python scripts/render_shots.py -- <topic or folder> [shot numbers...] [--profile standard|hero]
       [--samples N] [--scan]

  (default)  final frames with the 'standard' profile (config/render_profiles.json) -> frames/shotNN/
  --profile  another render profile for these shots (e.g. hero for a key close-up); same frames/ folder
  --preview  legacy low-quality pass (user rule 2026-12-09: never shown; kept only for tooling tests)
  --check    full quality, only the first, middle and last frame (into frames_check/; for fixing a shot fast)
  --redo     delete the shot's frames first, then render them all again
  --scan     build every shot without rendering, only to record which asset folders each shot loads.
  --worker K single-set mode, started by tools/render_parallel.py: worker 1 builds the scene and writes the plan
             (frames/.work/plan.json), the others open the saved scene; all take frame runs from the plan.
  --rebuild  single-set mode: build the scene again even if blend/world.blend matches the code and script
             (it is otherwise reused: blend/world.key holds the hash of scripts/, config/, script + timeline).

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
from lib import common, config, director, speed  # noqa: E402  (same module objects the shot scripts use)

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
worker = 0                                 # 0 = render alone
if "--worker" in args:
    i = args.index("--worker")
    worker = int(args[i + 1])
    del args[i:i + 2]
save_blend = "--no-blend" not in args
if not save_blend:
    args.remove("--no-blend")
check = "--check" in args                  # full quality, only first / middle / last frame -> frames_check/
redo = "--redo" in args                    # delete this shot's frames first (after a fix)
for flag in ("--check", "--redo", "--rebuild"):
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


def build_key(quality):
    """Hash of everything a world build reads apart from the asset files: all scripts, config, the video's
    script.json + timeline.json, and the quality profile."""
    import glob
    import hashlib
    h = hashlib.sha1(quality.encode())
    imported = {m.rsplit(".", 1)[-1] for m in sys.modules if m.startswith("shots.")}
    files = sorted(glob.glob(os.path.join(ROOT, "scripts", "**", "*.py"), recursive=True)
                   + [os.path.join(vdir, "script.json"), os.path.join(vdir, "timeline.json")])
    for f in files:
        if ("__pycache__" in f or os.path.basename(f) == "render_shots.py"
                or os.sep + "thumbs" + os.sep in f):               # thumbnail scripts do not touch the world
            continue
        base = os.path.splitext(os.path.basename(f))[0]             # long videos: other chapters do not touch this one
        if "_ch" in topic and "_ch" in base and base != topic and base not in imported:
            continue
        h.update(os.path.relpath(f, ROOT).encode())
        with open(f, "rb") as fh:
            h.update(fh.read())
    # config: only what reaches the 3D scene. Finish, sound and encode belong to tools/assemble.py: changing them must
    # not throw away hours of finished frames (2026-12-20). style() already has format_long.json merged in.
    st = {k: v for k, v in config.style().items() if k not in ("finish", "audio", "encode", "thumbnail_tail")}
    h.update(json.dumps([st, config.render_profile("standard"), config.render_profile("hero")], sort_keys=True).encode())
    return h.hexdigest()


def work_units(scene, key):
    """Prepare every wanted shot's folder (stale frames out) and list the missing frames as short runs of equal
    motion blur: [{shot, start, first, last, blur}], global frame numbers."""
    segs, units = speed.segments(scene, tl["total_frames"]), []
    for s in tl["shots"]:
        n, frames, fs = s["shot"], s["frames"], s["frame_start"]
        if wanted and n not in wanted:
            continue
        out_dir = os.path.join(vdir, frames_dir, f"shot{n:02}")
        os.makedirs(out_dir, exist_ok=True)
        clear_stale(n, out_dir, key)
        for f in range(1, frames + 1):
            if os.path.exists(os.path.join(out_dir, f"f_{f:04}.png")):
                continue
            g = fs + f
            blur = next(v for a, b, v in segs if a <= g <= b)
            u = units[-1] if units else None
            if u and u["shot"] == n and u["last"] == g - 1 and u["blur"] == blur and g - u["first"] < 12:
                u["last"] = g
            else:
                units.append({"shot": n, "start": fs, "first": g, "last": g, "blur": bool(blur)})
    return units


def clear_stale(n, out_dir, key):
    """Frames from an older build of the world are stale: resuming must not keep them (2026-12-17: gas_pump's rebuilt
    final silently reused the first build's frames). frames/shotNN/.key = the world key they came from."""
    fkey = os.path.join(out_dir, ".key")
    old = open(fkey).read().strip() if os.path.exists(fkey) else None
    if old == key and not redo:
        return
    stale = [f for f in os.listdir(out_dir) if f.endswith(".png")]
    for f in stale:
        os.remove(os.path.join(out_dir, f))
    if stale:
        print(f"[render] shot {n}: {len(stale)} frames from an older build removed", flush=True)
    with open(fkey, "w") as fh:
        fh.write(key)


def unbaked_physics(scene):
    """Name of something that only looks right when frames run in order, or None."""
    rw = scene.rigidbody_world
    if rw and rw.enabled and rw.collection and len(rw.collection.objects) and not rw.point_cache.is_baked:
        return "rigid bodies"
    for o in scene.objects:
        hidden = o.hide_render and not (o.animation_data and o.animation_data.action)
        for m in () if hidden else o.modifiers:
            if not m.show_render:
                continue
            if m.type == "PARTICLE_SYSTEM":
                ps = m.particle_system
                if ps.settings.type == "EMITTER" and not ps.point_cache.is_baked:
                    return f"particles on {o.name}"
            elif m.type in ("CLOTH", "SOFT_BODY") and not m.point_cache.is_baked:
                return f"{m.type.lower()} on {o.name}"
            elif m.type == "DYNAMIC_PAINT":
                return f"dynamic paint on {o.name}"
    return None


def render_units(scene, units, build_s):
    """Take runs from the shared plan until none is left. A run is claimed by creating its file (one winner)."""
    work, mine = os.path.join(vdir, "frames", ".work"), {}
    for i, u in enumerate(units):
        try:
            os.close(os.open(os.path.join(work, f"claim_{i:05}"), os.O_CREAT | os.O_EXCL))
        except FileExistsError:
            continue
        t, n = time.time(), u["shot"]
        out_dir = os.path.join(vdir, frames_dir, f"shot{n:02}")
        scene.render.use_motion_blur = u["blur"]
        for g in range(u["first"], u["last"] + 1):
            if os.path.exists(os.path.join(out_dir, f"f_{g - u['start']:04}.png")):
                continue                                       # a second pass over a dead worker's run
            scene.frame_set(g)
            tmp = os.path.join(out_dir, f"g_{g:04}.png")
            scene.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            os.replace(tmp, os.path.join(out_dir, f"f_{g - u['start']:04}.png"))
        r = mine.setdefault(n, {"frames": 0, "render_s": 0.0, "blur_frames": 0})
        k = u["last"] - u["first"] + 1
        r["frames"] += k
        r["render_s"] += time.time() - t
        r["blur_frames"] += k * u["blur"]
    for n, r in sorted(mine.items()):
        rec = {"shot": n, "mode": "world", "profile": scene.get("render_profile"), "worker": worker, **r,
               "render_s": round(r["render_s"], 1), "build_s": round(build_s, 1), "samples": scene.cycles.samples,
               "pct": scene.render.resolution_percentage, "s_per_frame": round(r["render_s"] / r["frames"], 2)}
        build_s = 0.0
        with open(log_path, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
    print(f"[render] worker {worker}: {sum(r['frames'] for r in mine.values())} frames, finished", flush=True)


def render_world():
    """Single-set mode (script.json "world", lib/world.py): build the one scene once, then render each wanted
    shot's stretch of the global timeline into frames/shotNN/f_####.png (numbered from 1 per shot as before)."""
    from lib import world
    common.USED_ASSETS.clear()
    t0 = time.time()
    quality = profile or ("final" if mode == "scan" else mode)
    bdir = os.path.join(vdir, "blend")
    bpath, kpath = os.path.join(bdir, "world.blend"), os.path.join(bdir, "world.key")
    if worker > 1:                              # worker 1 has just saved this scene: open it, whatever changed since
        bpy.ops.wm.open_mainfile(filepath=bpath, load_ui=False)
        common.use_gpu()
        bpy.context.scene.render.use_persistent_data = True
        with open(os.path.join(vdir, "frames", ".work", "plan.json")) as fh:
            render_units(bpy.context.scene, json.load(fh)["units"], time.time() - t0)
        return
    key = build_key(quality)
    if (mode != "scan" and "--rebuild" not in sys.argv and os.path.exists(bpath) and os.path.exists(kpath)
            and open(kpath).read().strip() == key):
        # same code, config, script and timeline as the saved scene (e.g. the last --check run): load it instead
        # of building again (2.5-7 min per build, 2026-12-15). --rebuild forces a fresh build.
        bpy.ops.wm.open_mainfile(filepath=bpath, load_ui=False)
        common.use_gpu()
        print(f"[render] world: reused {bpath} (unchanged code and script) in {time.time() - t0:.0f} s", flush=True)
    else:
        w = world.build(script, tl, vdir, shots_mod, quality=quality)
        world.check(w)
        for s in tl["shots"]:
            used[str(s["shot"])] = sorted(common.USED_ASSETS)
        with open(used_path, "w") as fh:
            json.dump(used, fh, indent=1, sort_keys=True)
        if save_blend and mode != "scan":
            os.makedirs(bdir, exist_ok=True)
            if os.path.exists(kpath):
                os.remove(kpath)
            bpy.ops.wm.save_as_mainfile(filepath=bpath, copy=True, compress=True, relative_remap=False)
            with open(kpath, "w") as fh:
                fh.write(key)
    scene = bpy.context.scene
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
    if worker == 1:
        units, work = work_units(scene, key), os.path.join(vdir, "frames", ".work")
        serial = unbaked_physics(scene)
        os.makedirs(work, exist_ok=True)
        with open(os.path.join(work, "plan.tmp"), "w") as fh:
            json.dump({"units": units, "serial": serial}, fh)
        os.replace(os.path.join(work, "plan.tmp"), os.path.join(work, "plan.json"))
        render_units(scene, units, build_s)
        return
    segs = speed.segments(scene, tl["total_frames"])           # (first, last, motion blur) runs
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
        if not redo:                                   # (redo has emptied the folder already)
            clear_stale(n, out_dir, key)
        else:
            with open(os.path.join(out_dir, ".key"), "w") as fh:
                fh.write(key)
        done = {f for f in os.listdir(out_dir) if f.startswith("f_") and f.endswith(".png")}
        missing = [f for f in range(1, frames + 1) if f"f_{f:04}.png" not in done]
        if not missing:
            print(f"[render] shot {n}: complete, skipped", flush=True)
            continue
        g0, g1 = fs + missing[0], fs + frames
        t1 = time.time()
        scene.render.filepath = os.path.join(out_dir, "g_####")
        scene.render.use_file_extension = True
        scene.render.use_overwrite = True
        for a, b, blur in segs:
            a, b = max(a, g0), min(b, g1)
            if a > b:
                continue
            scene.frame_start, scene.frame_end = a, b
            scene.render.use_motion_blur = blur
            bpy.ops.render.render(animation=True)
        for g in range(g0, g1 + 1):                    # global numbers -> per-shot numbers
            src = os.path.join(out_dir, f"g_{g:04}.png")
            if os.path.exists(src):
                os.replace(src, os.path.join(out_dir, f"f_{g - fs:04}.png"))
        rec = {"shot": n, "mode": "world", "profile": scene.get("render_profile"), "frames": g1 - g0 + 1,
               "build_s": round(build_s, 1), "render_s": round(time.time() - t1, 1), "samples": scene.cycles.samples,
               "pct": scene.render.resolution_percentage,
               "blur_frames": sum(max(0, min(b, g1) - max(a, g0) + 1) for a, b, v in segs if v),
               "s_per_frame": round((time.time() - t1) / (g1 - g0 + 1), 2)}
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
