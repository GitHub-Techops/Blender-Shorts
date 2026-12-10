"""Reusable camera rig and moves for vertical Shorts (run inside Blender).

    from lib import camera
    rig = camera.Rig.create(location=(0, -6, 1.2), target=(0, 0, 1))      # camera + aim empty (Track To)
    camera.frame(rig, subject, size="medium", direction=(0, -1, 0.15))      # place it by shot size
    camera.push_in(rig, 1, 72, end_size="close_up", subject=subject, easing="in_out")
    camera.orbit(rig, 73, 140, degrees=40, ramp="fast_then_slow", overshoot=0.03)
    for w in camera.check(rig, [subject], 1, 140): print(w)                 # framing / clipping warnings

Every move: (rig, f0, f1, ..., easing="in_out", ramp=None, overshoot=0.0, static=None).
  easing     curve from lib/ease.py (linear, in, out, in_out, smooth, smoother, expo_in, expo_out, back_out)
  ramp       optional speed ramp: name from ease.RAMPS or (t, u) points. The move keeps its frame range,
             so narration timing stays authoritative.
  overshoot  fraction past the end, then settle (0.02-0.05 reads as a weighty stop)
  static     True/"start" holds the start pose, "end" holds the end pose (the static-camera option of every
             shot). BS_STATIC_CAMERA=1 in the environment makes every move static (review/comprehension pass).
Moves bake one key per frame (linear between), starting from the rig's pose at f0, so moves chain.

Genre rule (CLAUDE.md): straight dolly first; orbit/arc only to show a mechanism from several sides.
"""
import math
import os

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from . import anim, common, config, ease

SIZES = {"extreme_wide": 0.18, "wide": 0.35, "medium": 0.6, "close_up": 0.95, "extreme_close_up": 1.7}
STATIC_ALL = os.environ.get("BS_STATIC_CAMERA") == "1"
UP = Vector((0, 0, 1))


def _log(msg):
    print(f"[camera] {msg}", flush=True)


# ================================================================ rig
class Rig:
    """A camera plus the empty it aims at (Track To). `pose(frame)` reads the animated state."""

    def __init__(self, cam, target):
        self.cam, self.target = cam, target

    @classmethod
    def create(cls, location, target, lens=None, name="Camera", clip_start=0.01):
        cam, tgt = common.add_camera(location, target, lens or config.style()["camera"]["lens_mm"], name)
        cam.data.clip_start = clip_start
        rig = cls(cam, tgt)
        dof = config.style()["camera"]["dof"]
        if dof["enabled"]:
            rig.dof(dof["fstop"])
        return rig

    def pose(self, frame=None):
        if frame is not None:
            bpy.context.scene.frame_set(frame)
        return {"loc": self.cam.location.copy(), "target": self.target.location.copy(), "lens": self.cam.data.lens}

    def dof(self, fstop=2.8, focus=None):
        """Depth of field focused on `focus` (default: the aim empty). Use to direct attention, not to hide."""
        d = self.cam.data.dof
        d.use_dof = True
        d.focus_object = focus or self.target
        d.aperture_fstop = fstop
        return self

    def key(self, frame, p):
        self.cam.location = p["loc"]
        self.cam.keyframe_insert("location", frame=frame)
        self.target.location = p["target"]
        self.target.keyframe_insert("location", frame=frame)
        if "lens" in p:
            self.cam.data.lens = p["lens"]
            self.cam.data.keyframe_insert("lens", frame=frame)


def half_fov(lens):
    """(horizontal, vertical) half angles for a portrait frame (sensor fit AUTO: 36 mm on the long side)."""
    r = bpy.context.scene.render
    w, h = r.resolution_x, r.resolution_y
    t_long = 18.0 / lens
    t_w, t_h = (t_long, t_long * h / w) if w >= h else (t_long * w / h, t_long)
    return math.atan(t_w), math.atan(t_h)


def bounds(obj):
    """World-space bounding-box centre and radius of an object (or a list of objects)."""
    objs = obj if isinstance(obj, (list, tuple)) else [obj]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return (lo + hi) / 2, (hi - lo).length / 2


def extent(subject):
    """Half of the subject's longest world-box side (tighter than the bounding sphere for boxy subjects)."""
    objs = subject if isinstance(subject, (list, tuple)) else [subject]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)) / 2


def size_distance(subject, size, lens, measure="sphere"):
    """Camera distance at which the subject fills `size` of the frame WIDTH (the narrow side).
    measure="sphere": bounding sphere (safe for any view angle); "extent": the longest box side."""
    fill = SIZES[size] if isinstance(size, str) else float(size)
    r = extent(subject) if measure == "extent" else bounds(subject)[1]
    hw, _ = half_fov(lens)
    return r / (fill * math.tan(hw))


def frame(rig, subject, size="medium", direction=(0, -1, 0.15), lens=None, frame_no=None, measure="sphere"):
    """Place the rig so `subject` reads at a shot size from `direction` (pointing from subject to camera)."""
    if lens:
        rig.cam.data.lens = lens
    c, _ = bounds(subject)
    d = Vector(direction).normalized()
    dist = size_distance(subject, size, rig.cam.data.lens, measure)
    rig.cam.location = c + d * dist
    rig.target.location = c
    if frame_no is not None:
        rig.key(frame_no, rig.pose())
    return dist


# ================================================================ core
def _apply(rig, name, f0, f1, pose_at, easing="in_out", ramp=None, overshoot=0.0, static=None):
    if f1 <= f0:
        raise ValueError(f"camera.{name}: f1 ({f1}) must be after f0 ({f0})")
    if static or STATIC_ALL:
        p = pose_at(1.0 if static == "end" else 0.0)
        rig.key(f0, p)
        rig.key(f1, p)
        _log(f"{name} {f0}-{f1} STATIC ({'end' if static == 'end' else 'start'} pose)")
        return rig
    curve = ease.timing(ease.overshoot(overshoot) if overshoot else easing, ramp)
    for f in range(f0, f1 + 1):
        rig.key(f, pose_at(curve((f - f0) / (f1 - f0))))
    for idb in (rig.cam, rig.target, rig.cam.data):
        anim.set_interpolation(idb, "LINEAR", f0=f0, f1=f1)
    _log(f"{name} {f0}-{f1} easing={'overshoot %.2f' % overshoot if overshoot else easing} ramp={ramp}")
    return rig


def _lerp(a, b, u):
    return a + (b - a) * u


def _basis(p):
    """forward, right, camera-up unit vectors of a pose."""
    f = (p["target"] - p["loc"]).normalized()
    r = f.cross(UP)
    r = r.normalized() if r.length > 1e-6 else Vector((1, 0, 0))
    return f, r, r.cross(f).normalized()


# ================================================================ moves
def dolly(rig, f0, f1, distance=None, factor=None, subject=None, end_size=None, measure="sphere", **kw):
    """Move along the line to the aim point to a new distance (absolute, x factor, or a shot size of `subject`)."""
    s = rig.pose(f0)
    d = s["loc"] - s["target"]
    d0 = d.length
    if end_size is not None:
        d1 = size_distance(subject, end_size, s["lens"], measure)
    elif distance is not None:
        d1 = distance
    else:
        d1 = d0 * (factor or 0.6)
    n = d.normalized()
    return _apply(rig, kw.pop("name", "dolly"), f0, f1,
                  lambda u: {"loc": s["target"] + n * _lerp(d0, d1, u), "target": s["target"], "lens": s["lens"]}, **kw)


def push_in(rig, f0, f1, distance=None, factor=0.6, subject=None, end_size=None, **kw):
    """Push-in / dolly-in: emphasise a detail or lead into a reveal."""
    return dolly(rig, f0, f1, distance, factor, subject, end_size, name="push_in", **kw)


def pull_back(rig, f0, f1, distance=None, factor=1.7, subject=None, end_size=None, **kw):
    """Pull-back / dolly-out: reveal context after a close-up."""
    return dolly(rig, f0, f1, distance, factor, subject, end_size, name="pull_back", **kw)


def zoom(rig, f0, f1, lens=None, factor=2.0, **kw):
    """Optical zoom: focal length changes, the camera stays put (flatter look than a dolly; use sparingly).
    Interpolated in log space so the magnification changes evenly."""
    s = rig.pose(f0)
    l1 = lens or s["lens"] * factor
    return _apply(rig, "zoom", f0, f1,
                  lambda u: {"loc": s["loc"], "target": s["target"], "lens": s["lens"] * (l1 / s["lens"]) ** u}, **kw)


def orbit(rig, f0, f1, degrees=45.0, elevation=0.0, distance_factor=1.0, **kw):
    """Orbit / arc around the aim point (world Z), optionally rising (`elevation` degrees) or closing in."""
    s = rig.pose(f0)
    off = s["loc"] - s["target"]
    r0 = off.length
    az0 = math.atan2(off.y, off.x)
    el0 = math.asin(max(-1, min(1, off.z / r0)))

    def at(u):
        az, el = az0 + math.radians(degrees) * u, el0 + math.radians(elevation) * u
        r = r0 * _lerp(1.0, distance_factor, u)
        loc = s["target"] + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * r
        return {"loc": loc, "target": s["target"], "lens": s["lens"]}
    return _apply(rig, "orbit", f0, f1, at, **kw)


def truck(rig, f0, f1, distance=1.0, **kw):
    """Truck left/right: camera and aim slide sideways together (positive = right), framing kept."""
    s = rig.pose(f0)
    _, r, _ = _basis(s)
    return _apply(rig, "truck", f0, f1, lambda u: {"loc": s["loc"] + r * distance * u,
                                                    "target": s["target"] + r * distance * u, "lens": s["lens"]}, **kw)


def pedestal(rig, f0, f1, height=1.0, **kw):
    """Pedestal up/down: camera and aim rise or sink together (move between layers)."""
    s = rig.pose(f0)
    up = Vector((0, 0, height))
    return _apply(rig, "pedestal", f0, f1, lambda u: {"loc": s["loc"] + up * u, "target": s["target"] + up * u,
                                                       "lens": s["lens"]}, **kw)


def _turn(rig, name, f0, f1, degrees, vertical, **kw):
    s = rig.pose(f0)
    v = s["target"] - s["loc"]
    dist = v.length
    f, r, up = _basis(s)
    other = up if vertical else r

    def at(u):
        a = math.radians(degrees) * u
        return {"loc": s["loc"], "target": s["loc"] + (f * math.cos(a) + other * math.sin(a)) * dist, "lens": s["lens"]}
    return _apply(rig, name, f0, f1, at, **kw)


def tilt(rig, f0, f1, degrees=20.0, **kw):
    """Tilt up (positive) / down: the camera stays, its aim rotates vertically (reveal height)."""
    return _turn(rig, "tilt", f0, f1, degrees, True, **kw)


def pan(rig, f0, f1, degrees=20.0, **kw):
    """Pan right (positive) / left: the camera stays, its aim rotates horizontally."""
    return _turn(rig, "pan", f0, f1, degrees, False, **kw)


def follow(rig, f0, f1, subject, offset=None, pan_only=False):
    """Follow a moving subject: the aim locks to it; the camera keeps its offset (or only pans if pan_only).
    Uses constraints for the frame range (influence keyed on at f0, off after f1)."""
    s = rig.pose(f0)
    scene = bpy.context.scene
    scene.frame_set(f0)
    sub_loc = subject.matrix_world.translation.copy()
    cons = []
    t = rig.target.constraints.new("COPY_LOCATION")
    t.target = subject
    cons.append(t)
    if not pan_only:
        c = rig.cam.constraints.new("COPY_LOCATION")
        c.target = subject
        c.use_offset = True
        rig.cam.location = offset if offset is not None else s["loc"] - sub_loc
        rig.cam.keyframe_insert("location", frame=f0)
        rig.cam.keyframe_insert("location", frame=f1)
        cons.append(c)
        rig.cam.constraints.move(len(rig.cam.constraints) - 1, 0)      # offset first, then Track To
    for con in cons:
        for f, v in ((f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (f1 + 1, 0.0)):
            con.influence = v
            con.keyframe_insert("influence", frame=f)
    _log(f"follow {f0}-{f1} subject={subject.name} pan_only={pan_only}")
    return rig


def top_down(rig, f0, f1, point=None, subject=None, height=None, size="medium", rotate=0.0, push=1.0, **kw):
    """Overhead view of a process/layout. Optional slow rotation (degrees) and push (end height factor)."""
    if subject is not None:
        point, _ = bounds(subject)
        height = height or size_distance(subject, size, rig.cam.data.lens)
    point = Vector(point)
    height = height or 3.0
    lens = rig.cam.data.lens

    def at(u):
        a = math.radians(rotate) * u
        h = height * _lerp(1.0, push, u)
        eps = Vector((math.sin(a), -math.cos(a), 0)) * h * 0.01     # tiny tilt keeps Track To stable
        return {"loc": point + Vector((0, 0, h)) + eps, "target": point, "lens": lens}
    return _apply(rig, "top_down", f0, f1, at, **kw)


def _catmull(points):
    pts = [Vector(p) for p in points]
    pts = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    n = len(pts) - 3

    def at(u):
        u = max(0.0, min(1.0, u))
        i = min(int(u * n), n - 1)
        t = u * n - i
        p0, p1, p2, p3 = pts[i:i + 4]
        return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                      + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
    return at


def pov(rig, f0, f1, points, look_ahead=0.06, lens=None, **kw):
    """First-person approach along a smooth path through `points` (into a mouth, pipe, vessel, room),
    looking a little ahead along the path."""
    path = _catmull(points)
    lens = lens or rig.cam.data.lens

    def at(u):
        loc = path(u)
        ahead = path(u + look_ahead) if u + look_ahead <= 1 else path(1) + (path(1) - path(1 - look_ahead))
        return {"loc": loc, "target": ahead, "lens": lens}
    kw.setdefault("easing", "smooth")
    return _apply(rig, "pov", f0, f1, at, **kw)


def macro_dive(rig, f0, f1, depth=1.0, lens_factor=1.6, through=False, **kw):
    """Macro push-in: accelerate towards the aim point while the lens lengthens, ending very close (normal view ->
    microscopic/internal). `depth` = fraction of the distance travelled; through=True passes through the aim point
    (camera and aim move together) to cut into an inside view."""
    s = rig.pose(f0)
    d = s["loc"] - s["target"]
    n, d0 = d.normalized(), d.length
    travel = d0 * (depth if through else min(depth, 0.97))

    def at(u):
        mv = -n * travel * u
        tgt = s["target"] + (mv if through else Vector())
        return {"loc": s["loc"] + mv, "target": tgt, "lens": s["lens"] * lens_factor ** u}
    kw.setdefault("easing", "in")
    return _apply(rig, "macro_dive", f0, f1, at, **kw)


def reveal(rig, f0, f1, distance=None, occluder=None, side=1, **kw):
    """Reveal around an occluder: the camera slides sideways past a foreground object while staying aimed at the
    subject, which comes into view. Distance defaults to 1.5x the occluder's size."""
    s = rig.pose(f0)
    _, r, _ = _basis(s)
    if distance is None:
        distance = 1.5 * 2 * bounds(occluder)[1] if occluder is not None else 1.0
    return _apply(rig, "reveal", f0, f1, lambda u: {"loc": s["loc"] + r * distance * side * u,
                                                     "target": s["target"], "lens": s["lens"]}, **kw)


def move_to(rig, f0, f1, loc=None, target=None, lens=None, arc=0.0, **kw):
    """Generic move to an end pose, optionally bowed upward by `arc` (metres) in the middle."""
    s = rig.pose(f0)
    l1 = Vector(loc) if loc is not None else s["loc"]
    t1 = Vector(target) if target is not None else s["target"]
    k1 = lens or s["lens"]
    return _apply(rig, "move_to", f0, f1, lambda u: {"loc": s["loc"].lerp(l1, u) + UP * arc * 4 * u * (1 - u),
                                                      "target": s["target"].lerp(t1, u),
                                                      "lens": s["lens"] * (k1 / s["lens"]) ** u}, **kw)


def hold(rig, f0, f1, **_):
    """Keep the current pose (explicit static camera)."""
    s = rig.pose(f0)
    return _apply(rig, "hold", f0, f1, lambda u: s, static=True)


MOVES = {"static": hold, "hold": hold, "push_in": push_in, "pull_back": pull_back, "dolly": dolly, "zoom": zoom,
         "optical_zoom": zoom, "orbit": orbit, "arc": orbit, "truck": truck, "pedestal": pedestal, "tilt": tilt,
         "pan": pan, "follow": follow, "top_down": top_down, "pov": pov, "macro_dive": macro_dive,
         "reveal": reveal, "move_to": move_to}


def move(rig, name, f0, f1, **params):
    """Apply a move by name (for manifests). Unknown names raise with the list of known moves."""
    if name not in MOVES:
        raise KeyError(f"camera.move: unknown move '{name}'. Known: {sorted(MOVES)}")
    return MOVES[name](rig, f0, f1, **params)


# ================================================================ checks
def check(rig, subjects, f0, f1, step=3, safe=(0.06, 0.10, 0.94, 0.90), margin=None, ignore=(), allow_crop=(),
          set_edges=True):
    """Warnings for the frame range: subject centre behind the camera or outside the safe area, most of its
    box out of frame (pass close-up subjects in allow_crop), subject hidden behind another object (occluded),
    frame corners looking past all geometry (set edge / unfinished backside; set_edges=False for open skies),
    camera grazing geometry (clipping). Returns a list of strings (empty = fine)."""
    scene = bpy.context.scene
    warn, seen = [], set()
    margin = margin if margin is not None else max(rig.cam.data.clip_start * 3, 0.003)
    meshes = [o for o in scene.objects if o.type == "MESH" and o.visible_get() and o.name not in ignore]
    groups = []                                   # (label, [objects]) - a subject may be several meshes
    for sub in subjects:
        if isinstance(sub, tuple):
            groups.append((sub[0], list(sub[1])))
        else:
            groups.append((sub.name, [sub]))
    for f in list(range(f0, f1 + 1, step)) + [f1]:
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        cam_eval = rig.cam.evaluated_get(dg)
        cam_loc = cam_eval.matrix_world.translation
        for label, objs in groups:
            c, _ = bounds(objs)
            v = world_to_camera_view(scene, cam_eval, c)
            if v.z <= 0:
                key = ("behind", label)
            elif not (safe[0] <= v.x <= safe[2] and safe[1] <= v.y <= safe[3]):
                key = ("unsafe", label)
            else:
                pts = [world_to_camera_view(scene, cam_eval, o.matrix_world @ Vector(b)) for o in objs
                       for b in o.bound_box]
                out = sum(1 for p in pts if not (0 <= p.x <= 1 and 0 <= p.y <= 1))
                key = ("mostly out of frame", label) if out >= 0.6 * len(pts) and label not in allow_crop else None
            if key and key not in seen:
                seen.add(key)
                warn.append(f"frame {f}: {label} {key[0]}")
            vv = c - cam_loc
            hit, _, _, _, hobj, _ = scene.ray_cast(dg, cam_loc, vv.normalized(), distance=vv.length)
            own = {o.name for o in objs} | {ch.name for o in objs for ch in o.children_recursive} \
                | {s.name for o in objs if o.parent for s in o.parent.children_recursive}   # parts of one model
            if hit and hobj.original.name not in own and hobj.original.name not in ignore:
                key = ("occluded", label, hobj.original.name)
                if key not in seen:
                    seen.add(key)
                    warn.append(f"frame {f}: {label} occluded by {hobj.original.name}")
        if set_edges:
            mw = cam_eval.matrix_world
            corners = [mw @ p for p in cam_eval.data.view_frame(scene=scene)]
            for k, p in enumerate(corners):
                hit = scene.ray_cast(dg, cam_loc, (p - cam_loc).normalized(), distance=1e4)[0]
                if not hit and ("edge", k) not in seen:
                    seen.add(("edge", k))
                    warn.append(f"frame {f}: frame corner {k} sees past the set (edge/backside visible)")
        for o in meshes:
            inv = o.matrix_world.inverted()
            try:
                ok, p, _, _ = o.closest_point_on_mesh(inv @ cam_loc)
            except RuntimeError:                  # meshes without faces (points/lines) or too big for a BVH
                continue
            if ok and (o.matrix_world @ p - cam_loc).length < margin and ("clip", o.name) not in seen:
                seen.add(("clip", o.name))
                warn.append(f"frame {f}: camera within {margin:.3f} of {o.name} (clipping)")
    for w in warn:
        _log("WARNING " + w)
    return warn
