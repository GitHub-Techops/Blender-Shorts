"""Single-set mode: one scene for the whole video, one continuous camera path (2026-12-10).

Learned from a genre leader's Short (reference/qmDCsiQ7lns/breakdown.md): no hard cuts in 53 s. The set is
built ONCE, characters act on the global timeline, and the camera moves from subject to subject on the
narration (push, whip, follow the hero object). Every shot is a stretch of that one path, so the shot folders,
assembly, captions and QC stay as before. The joins between shots are seamless because both sides come
from the same camera curve.

script.json:  "world": {"set": "..."}            switches render_shots.py to this mode
              shot["world_cam"] = {"target": "man_face", "move": "push", "size": 0.5, "end_size": 0.65,
                                    "dir": [1, -0.3, 0.1], "in": "whip", "in_frames": 8, "lens": 50}
scripts/shots/<topic>.py: build_world(w, quality) builds the set, animates it on global frames (w.f(seconds),
              w.word("sneeze")) and registers anchors: w.anchor("man_face", obj_or_point_or_fn, radius).

Camera per shot (u = eased 0..1 over the shot):
  push / pull  distance from size to end_size (push default end 1.3x size, pull 0.7x)
  hold         stays
  orbit        turns `degrees` around world Z
  follow       the aim follows the (moving) anchor on every frame, offset kept: the hero-object shot
  travel       moves from framing `target` to framing `to` (a slow drift between two subjects)
Arrival from the previous shot (`in`):
  whip (default, 8 frames)  fast eased swing that lands about on the first word; motion blur does the rest
  glide (18 frames)          a slower carry
  continue                   starts exactly where the previous shot ended (no blend needed)
  cut                        a real hard cut (rare: the genre uses about none)
Rhythm inside a shot (2026-12-15, reference/IrsHFsVhL8o/breakdown.md): a new framing about every 1.3 s at
phrase boundaries, shot size / angle / push-pull from config camera.rhythm cycles, each reached with a quick glide.
  world_cam "reframe": [{"word": "rivet", "target": "rivet", "size": 0.8}, ...]  framings by hand (any target)
  world_cam "rhythm": false / script world "rhythm": false                    one framing per shot
Global frames: shot n covers timeline frames frame_start+1 .. frame_end (Blender frame = timeline frame).
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Vector

from . import camera, common, config, ease

UP = Vector((0, 0, 1))
IN_FRAMES = {"whip": 8, "glide": 18, "continue": 0, "cut": 0}
EASE = {"smooth": "in_out", "in_out": "in_out", "linear": "linear", "in": "in", "out": "out"}


def _log(msg):
    print(f"[world] {msg}", flush=True)


class World:
    """Build context handed to build_world(): timeline helpers and the anchor registry."""

    def __init__(self, script, tl, vdir):
        self.script, self.tl, self.vdir = script, tl, vdir
        self.fps = tl["fps"]
        self.total = tl["total_frames"]
        self.anchors = {}
        self.shots = [s for b in script["beats"] for s in b["shots"]]

    # ---------------------------------------------------------------- time
    def f(self, seconds):
        """Blender frame for a time on the voice timeline (frame 1 = 0 s)."""
        return max(1, min(self.total, round(seconds * self.fps) + 1))

    def shot_frames(self, n):
        s = self.tl["shots"][n - 1]
        return s["frame_start"] + 1, s["frame_end"]

    def word(self, word, occurrence=1, shot=None, end=False):
        """Frame where `word` starts (or ends) in the aligned voice; optionally only inside shot n."""
        lo, hi = (self.tl["shots"][shot - 1]["start"] - 1e-3, self.tl["shots"][shot - 1]["end"]) if shot else (-1, 1e9)
        k = 0
        for w in self.tl["words"]:
            if lo <= w["start"] < hi and w["word"].strip(".,!?:;\"'").lower() == word.lower():
                k += 1
                if k == occurrence:
                    return self.f(w["end"] if end else w["start"])
        raise KeyError(f"word '{word}' (#{occurrence}) not in {'shot %d' % shot if shot else 'the timeline'}")

    # ---------------------------------------------------------------- anchors
    def anchor(self, name, what, radius):
        """Register a camera target: an object (its bounds centre), a pose-bone tuple (rig, bone), a point,
        or a function frame -> Vector. `radius` (m) is what `size` frames."""
        self.anchors[name] = (what, float(radius))

    def point(self, name, frame):
        if name not in self.anchors:
            raise KeyError(f"world_cam target '{name}' is not an anchor (known: {sorted(self.anchors)})")
        what, _ = self.anchors[name]
        if callable(what):
            return Vector(what(frame))
        bpy.context.scene.frame_set(frame)
        if isinstance(what, tuple) and len(what) == 2 and hasattr(what[0], "pose"):
            rig, bone = what
            return rig.matrix_world @ rig.pose.bones[bone].head
        if hasattr(what, "matrix_world"):
            return camera.bounds(what)[0]
        return Vector(what)

    def radius(self, name):
        return self.anchors[name][1]


# ================================================================ camera path
def _dist(radius, size, lens):
    return radius / (size * math.tan(min(camera.half_fov(lens))))     # short side: width in 9:16, height in 16:9


def _rot_z(v, deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z") @ v


class ShotPath:
    """Pose function for one shot: pose(frame) -> (loc, aim, lens)."""

    def __init__(self, w, n, spec, frames=None):
        self.n, self.spec = n, spec
        self.f0, self.f1 = frames or w.shot_frames(n)
        self.move = spec.get("move", "push")
        self.lens = spec.get("lens", config.style()["camera"]["lens_mm"])
        self.curve = ease.timing(EASE[spec.get("easing", "smooth")], None)
        self.w = w
        t = spec["target"]
        size = spec.get("size", 0.5)
        dflt_end = {"push": 1.3, "pull": 0.7}.get(self.move, 1.0) * size
        self.size0, self.size1 = size, spec.get("end_size", dflt_end)
        self.dir0 = Vector(spec.get("dir", (1, -0.3, 0.1))).normalized()
        self.dir1 = Vector(spec.get("end_dir", spec.get("dir", (1, -0.3, 0.1)))).normalized()
        self.offset = Vector(spec.get("offset", (0, 0, 0)))
        self.r0 = w.radius(t)
        self.r1 = w.radius(spec["to"]) if self.move == "travel" else self.r0
        # Fixed aim points are read once (a subject that sways slightly must not shake the camera);
        # follow re-reads the anchor every frame.
        self.p0 = w.point(t, self.f0)
        self.p1 = w.point(spec["to"], self.f1) if self.move == "travel" else self.p0
        # an anchor given as a function of the frame is a moving place (a falling elevator car): track it every
        # frame, or the subject slides out of a fixed frame and smears in motion blur
        self.track = callable(w.anchors[t][0]) or (self.move == "travel" and callable(w.anchors[spec["to"]][0]))

    def u(self, f):
        return self.curve(max(0.0, min(1.0, (f - self.f0) / max(1, self.f1 - self.f0))))

    def pose(self, f):
        u = self.u(f)
        if self.move == "follow":
            p = self.w.point(self.spec["target"], f)
        elif self.track:
            a = self.w.point(self.spec["target"], f)
            p = a.lerp(self.w.point(self.spec["to"], f), u) if self.move == "travel" else a
        else:
            p = self.p0.lerp(self.p1, u)
        size = self.size0 + (self.size1 - self.size0) * u
        r = self.r0 + (self.r1 - self.r0) * u
        d = self.dir0.slerp(self.dir1, u) if (self.dir0 - self.dir1).length > 1e-6 else self.dir0
        if self.move == "orbit":
            d = _rot_z(d, self.spec.get("degrees", 30) * u)
        aim = p + self.offset
        return aim + d.normalized() * _dist(r, size, self.lens), aim, self.lens


def _blend(a, b, k):
    """Blend two poses. The aim swings on an arc around the camera (reads as a whip pan, not a slide)."""
    loc = a[0].lerp(b[0], k)
    da, db = a[1] - a[0], b[1] - b[0]
    dist = da.length + (db.length - da.length) * k
    d = da.normalized().slerp(db.normalized(), k) if (da.normalized() - db.normalized()).length > 1e-4 else db.normalized()
    lens = a[2] * (b[2] / a[2]) ** k
    return loc, loc + d * dist, lens


def _phrase_starts(w, n, every, min_part):
    """Frames inside shot n where a new framing starts: at word starts about every `every` s, preferring the word
    after a comma or full stop, never leaving a part shorter than `min_part` s."""
    s = w.tl["shots"][n - 1]
    ws = [x for x in w.tl["words"] if s["start"] - 1e-3 <= x["start"] < s["end"]]
    out, last = [], s["start"]
    for i, x in enumerate(ws[1:], 1):
        gap = x["start"] - last
        after_punct = ws[i - 1]["word"].rstrip().endswith((",", ".", ";", ":", "?", "!"))
        if s["end"] - x["start"] < min_part:
            break
        if gap >= every or (after_punct and gap >= min_part):
            out.append(w.f(x["start"]))
            last = x["start"]
    return out


def _parts(w, n, spec, rhythm):
    """(frames, spec) per framing inside shot n: the shot's own world_cam first, then the re-framings
    (world_cam 'reframe' by hand, else the automatic rhythm from config camera.rhythm)."""
    f0, f1 = w.shot_frames(n)
    marks = []
    if spec.get("reframe"):
        for i, r in enumerate(spec["reframe"]):
            marks.append((w.word(r["word"], r.get("occurrence", 1), shot=n), dict(r)))
    elif rhythm.get("enabled") and spec.get("rhythm", True) and spec.get("move") not in ("follow", "travel", "orbit"):
        k = len(rhythm["size_mult"])
        for i, f in enumerate(_phrase_starts(w, n, rhythm["every_s"], rhythm["min_part_s"]), 1):
            j = (i + n) % k                                  # the cycle moves on from shot to shot
            marks.append((f, {"_auto": j}))
    if not marks:
        return [((f0, f1), spec)]
    starts = [f0] + [f for f, _ in marks]
    ends = [f - 1 for f, _ in marks] + [f1]
    out = [((starts[0], ends[0]), spec)]
    base_dir = Vector(spec.get("dir", (1, -0.3, 0.1))).normalized()
    for (f, r), a, b in zip(marks, starts[1:], ends[1:]):
        sub = {k: v for k, v in spec.items() if k not in ("reframe", "in", "in_frames", "end_dir")}
        if "_auto" in r:
            j = r["_auto"]
            m = rhythm["size_mult"][j]
            size = spec.get("size", 0.5) * m
            mv = rhythm["move"][j]
            d = _rot_z(base_dir, rhythm["yaw_deg"][j]) + Vector((0, 0, rhythm["tilt"][j]))
            sub.update({"size": size, "end_size": size * (1.12 if mv == "push" else 0.9), "move": mv,
                        "dir": tuple(d.normalized()), "in": "glide", "in_frames": rhythm["in_frames"]})
        else:
            sub.update({k: v for k, v in r.items() if k not in ("word", "occurrence")})
            sub.setdefault("in", "glide")
            sub.setdefault("in_frames", rhythm.get("in_frames", 9))
        out.append(((a, b), sub))
    return out


def camera_path(w, script):
    """Bake the whole video's camera (one key per frame) from every shot's world_cam. Returns the camera."""
    shots = [s for b in script["beats"] for s in b["shots"]]
    rhythm = dict(config.style()["camera"].get("rhythm", {}))
    if script.get("world", {}).get("rhythm") is False:
        rhythm["enabled"] = False
    paths = [ShotPath(w, n, sp, frames) for n, s in enumerate(shots, 1)
             for frames, sp in _parts(w, n, s["world_cam"], rhythm)]
    _log(f"camera: {len(paths)} framings for {len(shots)} shots "
         f"(rhythm {'on' if rhythm.get('enabled') else 'off'})")
    first = paths[0].pose(1)
    rig = camera.Rig.create(location=tuple(first[0]), target=tuple(first[1]), lens=first[2], clip_start=0.003)
    cam = rig.cam
    fstop = config.style()["camera"]["dof"]
    use_dof = script.get("world", {}).get("dof", fstop["enabled"])
    if use_dof:
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = fstop["fstop"]
        cam.data.dof.focus_object = None
    cuts = []
    for k, p in enumerate(paths):
        kind = p.spec.get("in", "whip" if k else "cut") if k else "cut"
        n_in = p.spec.get("in_frames", IN_FRAMES[kind])
        # the swing starts a little before the shot so it lands about on the shot's first word
        lead = n_in // 2 if kind in ("whip", "glide") else 0
        prev_end = paths[k - 1].pose(paths[k - 1].f1) if k else None
        if k and not lead:
            cuts += [p.f0 - 1, p.f0]                         # the shutter must not mix the two sides of a cut
        start = p.f0 if k == 0 else p.f0 - lead
        for f in range(start, p.f1 + 1):
            pose = p.pose(f)
            if prev_end is not None and kind in ("whip", "glide") and n_in and f < start + n_in:
                x = (f - start + 1) / n_in
                pose = _blend(prev_end, pose, ease.timing("in_out", None)(x))
            rig.key(f, {"loc": pose[0], "target": pose[1], "lens": pose[2]})
            if use_dof:
                cam.data.dof.focus_distance = (pose[1] - pose[0]).length
                cam.data.dof.keyframe_insert("focus_distance", frame=f)
        _log(f"shot {p.n}: {p.move} on {p.spec['target']}{' -> ' + p.spec['to'] if p.move == 'travel' else ''}, "
             f"frames {p.f0}-{p.f1}, in={kind}({n_in})")
    from . import anim
    for idb in (rig.cam, rig.target, rig.cam.data):
        anim.set_interpolation(idb, "LINEAR")
    bpy.context.scene.camera = cam
    bpy.context.scene["cut_frames"] = cuts or [0]
    return rig


# ================================================================ build
def build(script, tl, vdir, shots_mod, quality="final"):
    """Build the one scene: topic set + acting (build_world), camera path, render settings over all frames."""
    from . import anim
    if not hasattr(shots_mod, "build_world"):
        raise SystemExit(f"script.json has 'world' but scripts/shots/{os.path.basename(vdir)}.py has no build_world()")
    common.reset_scene()
    common.setup_render()            # 9:16 size BEFORE the path: shot sizes are measured with the portrait lens angles
    w = World(script, tl, vdir)
    shots_mod.build_world(w, quality)
    rig = camera_path(w, script)
    w.rig = rig
    if hasattr(shots_mod, "effects"):        # sparks, arcs, lens pushes (lib/effects.py): they need the baked camera
        from . import effects
        effects.new_camera_path()
        shots_mod.effects(w)
    anim.shot_render_settings(w.total, quality=quality)
    return w


def check(w, step=6):
    """Per-shot framing warnings for the baked path (anchor centre behind camera / out of the safe area)."""
    from bpy_extras.object_utils import world_to_camera_view
    scene = bpy.context.scene
    out = {}
    for n, s in enumerate(w.shots, 1):
        f0, f1 = w.shot_frames(n)
        name = s["world_cam"]["target"]
        warns = []
        wc = s["world_cam"]
        for f in range(f0 + 6, f1 - 5, step):        # the last frames belong to the next shot's swing
            if wc.get("move") == "travel":             # the aim slides to the second anchor
                u = (f - f0) / max(1, f1 - f0)
                name = wc["target"] if u < 0.5 else wc["to"]
            p = w.point(name, f) + Vector(wc.get("offset", (0, 0, 0)))
            scene.frame_set(f)
            v = world_to_camera_view(scene, scene.camera, p)
            if v.z <= 0 or not (0.05 <= v.x <= 0.95 and 0.08 <= v.y <= 0.92):
                warns.append(f"frame {f}: {name} at ({v.x:.2f}, {v.y:.2f}, z {v.z:.2f}) outside the safe area")
                break
        out[str(n)] = warns
        for x in warns:
            _log(f"WARNING shot {n}: {x}")
    with open(os.path.join(w.vdir, "checks.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    return out
