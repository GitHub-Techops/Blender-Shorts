"""Render-time savers that do not change the look (2026-12-10, user: "try all these speedups").

Called from anim.shot_render_settings after a shot is built (camera and animation exist):
- motion blur only on the frames where something moves fast on screen: elsewhere the blur streak would be
  under ~4 px (measured: blur costs 17-27 % per frame). Blender cannot keyframe use_motion_blur, so the
  decision is stored as scene["blur_ranges"] = [[first, last, on], ...] and scripts/render_shots.py renders
  those ranges one after another with blur switched to match;
- skin smoothing (Subdivision render level) dropped for meshes that never fill much of the frame.
Light bounces and adaptive sampling come from config/render_profiles.json.
Every decision is printed ('[speed] ...') so a shot that looks wrong can be traced.
"""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

TRACK_BONES = ("head", "wrist.L", "wrist.R", "lowerarm02.L", "lowerarm02.R", "spine03")


def _log(msg):
    print(f"[speed] {msg}", flush=True)


def _animated(obj):
    o = obj
    while o is not None:
        if o.animation_data and (o.animation_data.action or o.animation_data.drivers):
            return True
        if any(c.type in ("FOLLOW_PATH", "CHILD_OF") for c in o.constraints):
            return True
        o = o.parent
    return False


def _points(scene):
    """World points worth tracking: animated objects' origins and the key bones of animated rigs."""
    pts = []
    for o in scene.objects:
        if o.hide_render or o.type in ("CAMERA", "LIGHT"):
            continue
        if o.type == "ARMATURE" and _animated(o):
            for b in TRACK_BONES:
                if b in o.pose.bones:
                    pts.append(("bone", o, b))
        elif o.type in ("MESH", "CURVE", "FONT", "EMPTY") and _animated(o):
            pts.append(("obj", o, None))
    return pts


def _where(p):
    kind, o, b = p
    if kind == "bone":
        return o.matrix_world @ o.pose.bones[b].head
    return o.matrix_world.translation.copy()


def frame_motion(scene, cam, f0, f1, pts):
    """{frame: largest on-screen move (fraction of frame width) of any tracked point between frame-1 and frame}.
    Fixed scenery points 2 m and 6 m ahead stand for the set (they move on screen when the camera moves).
    Only points inside the picture and at least 10 cm in front of the lens count (a cell drifting past the
    lens projects to huge, invisible jumps)."""
    fixed = []
    scene.frame_set(f0)
    fwd = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    for d in (2.0, 6.0):
        fixed.append(cam.matrix_world.translation + fwd * d)
    names = ["scenery near", "scenery far"] + [f"{p[1].name}{'/' + p[2] if p[2] else ''}" for p in pts]

    def inside(v):
        return v.z > 0.1 and -0.02 <= v.x <= 1.02 and -0.02 <= v.y <= 1.02
    prev, out, top = None, {}, (0.0, "")
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        now = [world_to_camera_view(scene, cam, w) for w in fixed + [_where(p) for p in pts]]
        if prev is not None:
            best = 0.0
            for i, (a, b) in enumerate(zip(prev, now)):
                if (inside(a) or inside(b)) and a.z > 0.1 and b.z > 0.1:
                    d = ((b.x - a.x) ** 2 + ((b.y - a.y) * 16 / 9) ** 2) ** 0.5
                    best = max(best, d)
                    if d > top[0]:
                        top = (d, f"{names[i]} @ frame {f}")
            out[f] = best
        prev = now
    out[f0] = out.get(f0 + 1, 0.0)
    _log(f"fastest on screen: {top[1] or 'nothing moves'}")
    return out


def ranges(flags):
    """[(first, last, value), ...] runs of equal values over consecutive frames."""
    out = []
    for f in sorted(flags):
        if out and out[-1][2] == flags[f] and out[-1][1] == f - 1:
            out[-1][1] = f
        else:
            out.append([f, f, flags[f]])
    return [tuple(r) for r in out]


def screen_fill(scene, cam, obj, frames):
    """Largest fraction of the frame HEIGHT the object's bounding box covers over a few sampled frames."""
    best = 0.0
    # a few frames for one shot; about every 10th frame over a long single-set video (lib/world.py), where a
    # subject can be far away most of the time and fill the frame in one close-up
    picks = {1, frames // 2, frames} | set(range(1, frames + 1, 10) if frames > 200 else ())
    for f in sorted(picks):
        scene.frame_set(f)
        ys = []
        for c in obj.bound_box:
            v = world_to_camera_view(scene, cam, obj.matrix_world @ Vector(c))
            if v.z > 0:
                ys.append(v.y)
        if ys:
            best = max(best, max(ys) - min(ys))
    return best


def optimize(frames, blur_px=4.0, subdiv_fill=0.45):        # a streak under ~4 px is not visible at 1080 wide
    scene = bpy.context.scene
    cam = scene.camera
    scene["blur_ranges"] = []
    if cam is None or frames < 2:
        return
    width = scene.render.resolution_x * scene.render.resolution_percentage / 100
    shutter = scene.render.motion_blur_shutter
    if scene.render.use_motion_blur:
        mo = frame_motion(scene, cam, 1, frames, _points(scene))
        px = {f: m * width * shutter for f, m in mo.items()}
        # the shutter is centred on the frame: it sees the move into the frame and the move out of it
        need = {f: max(px[f], px.get(f + 1, 0.0)) >= blur_px for f in px}
        for f in [f for f in need if not need[f]]:         # one frame of margin either side of a fast move
            if need.get(f - 1) or need.get(f + 1):
                need[f] = True
        on = sum(need.values())
        if on == 0:
            scene.render.use_motion_blur = False
            _log(f"motion blur OFF (fastest streak {max(px.values()):.2f} px < {blur_px} px)")
        elif on == len(need):
            _log(f"motion blur ON for all {on} frames (fastest streak {max(px.values()):.1f} px)")
        else:
            scene["blur_ranges"] = [[a, b, int(v)] for a, b, v in ranges(need)]
            _log(f"motion blur on {on}/{len(need)} frames: {[(a, b) for a, b, v in ranges(need) if v]}")
    for o in scene.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        subs = [m for m in o.modifiers if m.type == "SUBSURF" and m.show_render and m.render_levels > 0]
        if not subs:
            continue
        fill = screen_fill(scene, cam, o, frames)
        if fill < subdiv_fill:
            for m in subs:
                m.render_levels = 0
            _log(f"{o.name}: subdivision off (fills {fill:.0%} of the frame height at most)")
    scene.frame_set(1)


def blur_for(scene, frame):
    """Motion blur setting for one frame under scene["blur_ranges"] (None = leave the scene setting)."""
    for a, b, v in scene.get("blur_ranges", []):
        if a <= frame <= b:
            return bool(v)
    return None
