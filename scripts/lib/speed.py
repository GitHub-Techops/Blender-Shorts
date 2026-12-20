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


def screen_fills(scene, cam, objs, frames):
    """{object name: largest fraction of the frame HEIGHT its bounding box covers} over a few sampled frames,
    all objects in one pass over the timeline (one pass per object cost 64 s of a 208 s build, 2026-12-15)."""
    best = {o.name: 0.0 for o in objs}
    # a few frames for one shot; about every 10th frame over a long single-set video (lib/world.py), where a
    # subject can be far away most of the time and fill the frame in one close-up
    picks = {1, frames // 2, frames} | set(range(1, frames + 1, 10) if frames > 200 else ())
    for f in sorted(picks):
        scene.frame_set(f)
        for obj in objs:
            ys = []
            for c in obj.bound_box:
                v = world_to_camera_view(scene, cam, obj.matrix_world @ Vector(c))
                if v.z > 0:
                    ys.append(v.y)
            if ys:
                best[obj.name] = max(best[obj.name], max(ys) - min(ys))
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
        fast = dict(need)                                  # read the unpadded flags: padding in place cascaded
        for f in need:                                     # over the whole timeline (blur on every frame until
            if fast.get(f - 1) or fast.get(f + 1):         # 2026-12-15, about 2x render time)
                need[f] = True                             # one frame of margin either side of a fast move
        on = sum(need.values())
        if on == 0:
            scene.render.use_motion_blur = False
            _log(f"motion blur OFF (fastest streak {max(px.values()):.2f} px < {blur_px} px)")
        elif on == len(need):
            _log(f"motion blur ON for all {on} frames (fastest streak {max(px.values()):.1f} px)")
        else:
            scene["blur_ranges"] = [[a, b, int(v)] for a, b, v in ranges(need)]
            _log(f"motion blur on {on}/{len(need)} frames: {[(a, b) for a, b, v in ranges(need) if v]}")
    cands = []
    for o in scene.objects:
        if o.type != "MESH" or o.hide_render or o.name.startswith("TeePrint"):   # the print needs its vertices
            continue
        if any(m.type == "SUBSURF" and m.show_render and m.render_levels > 0 for m in o.modifiers):
            cands.append(o)
    fills = screen_fills(scene, cam, cands, frames)
    for o in cands:
        if fills[o.name] < subdiv_fill:
            for m in o.modifiers:
                if m.type == "SUBSURF" and m.show_render and m.render_levels > 0:
                    m.render_levels = 0
            _log(f"{o.name}: subdivision off (fills {fills[o.name]:.0%} of the frame height at most)")
    emitters_not_lights(scene)
    scene.frame_set(1)


def _emits(m):
    if not m or not m.use_nodes:
        return False
    for n in m.node_tree.nodes:
        if n.type == "EMISSION":
            return True
        if n.type == "BSDF_PRINCIPLED":
            s, c = n.inputs["Emission Strength"], n.inputs["Emission Color"]
            if (s.is_linked or s.default_value > 0) and (c.is_linked or any(x > 0 for x in c.default_value[:3])):
                return True
    return False


def emitters_not_lights(scene, max_tris=20000):
    """A faintly glowing big mesh (scanned model textures, the tee print) made Cycles rebuild a light tree over
    ~290k emitting triangles every frame (2026-12-15). Its glow still shows to the camera and in bounces; it is
    just not sampled as a light. Small glows (x-ray parts, glints) stay real lights."""
    dg = bpy.context.evaluated_depsgraph_get()
    done = set()
    for o in scene.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        mats = [s.material for s in o.material_slots if s.material and s.material.name not in done and _emits(s.material)]
        if not mats:
            continue
        tris = sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons)
        if tris > max_tris:
            for m in mats:
                m.cycles.emission_sampling = "NONE"
                done.add(m.name)
            _log(f"{o.name}: glow is not sampled as a light ({tris} triangles; {[m.name for m in mats]})")


def blur_for(scene, frame):
    """Motion blur setting for one frame under scene["blur_ranges"] (None = leave the scene setting)."""
    if frame in list(scene.get("cut_frames", [])):
        return False
    for a, b, v in scene.get("blur_ranges", []):
        if a <= frame <= b:
            return bool(v)
    return None


def segments(scene, total):
    """[(first, last, blur), ...] over the whole video: blur_ranges, with blur off on the two frames around a hard cut."""
    base = scene.render.use_motion_blur
    vals = []
    for f in range(1, total + 1):
        b = blur_for(scene, f)
        vals.append(base if b is None else b)
    out = []
    for f, v in enumerate(vals, 1):
        if out and out[-1][2] == v:
            out[-1][1] = f
        else:
            out.append([f, f, v])
    return [tuple(x) for x in out]
