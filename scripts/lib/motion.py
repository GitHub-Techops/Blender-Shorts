"""Reusable object animation presets (run inside Blender). Generic: no topic-specific assumptions.

Every preset: (obj, f0, f1, <intensity/direction params>, easing=...) and keys one value per frame (linear
between), relative to the object's state at f0, so presets chain and stack on different channels.

  turntable, spin, hover, bounce, drop, scale_pop, pulse (heartbeat), breathe (expand/contract), inflate,
  wiggle (vibration), open_close (hinge), gear, orbit_around, follow_path, flow_along_path, explode / assemble,
  fade (dissolve in/out), reveal (pop + fade), emit (particles)

Science notes: drop() uses constant acceleration (u^2) so falls look physically plausible; pulse() is a
two-part lub-dub at a given bpm; flow_along_path() moves copies along a curve in one direction (blood cells).
Colour/glow/arrows are illustrative: keep them consistent with the narration (style_profile concept_colors).
"""
import math
import random

import bpy
from mathutils import Euler, Vector

from . import anim, ease

AXES = {"X": 0, "Y": 1, "Z": 2}


def _log(msg):
    print(f"[motion] {msg}", flush=True)


def _vec(v):
    return Vector(v) if not isinstance(v, str) else Vector([1.0 if i == AXES[v.upper()] else 0.0 for i in range(3)])


def _bake(obj, path, f0, f1, fn, idblock=None):
    """Key fn(i, t) for every frame f0..f1 (t = 0..1), linear between keys."""
    target = idblock or obj
    if f1 <= f0:
        raise ValueError(f"motion: f1 ({f1}) must be after f0 ({f0})")
    for f in range(f0, f1 + 1):
        t = (f - f0) / (f1 - f0)
        setattr(target, path, fn(f, t))
        target.keyframe_insert(path, frame=f)
    if isinstance(target, bpy.types.ID):
        anim.set_interpolation(target, "LINEAR", data_path=path, f0=f0, f1=f1)
    else:                                   # constraint / sub-struct: keys live in the owner object's action
        anim.set_interpolation(obj, "LINEAR", data_path=target.path_from_id(path), f0=f0, f1=f1)


def _state(obj, f0):
    bpy.context.scene.frame_set(f0)
    return obj.location.copy(), obj.rotation_euler.copy(), obj.scale.copy()


# ---------------------------------------------------------------- rotation
def turntable(obj, f0, f1, turns=1.0, axis="Z", easing="linear"):
    """Slow showcase rotation."""
    _, r0, _ = _state(obj, f0)
    e, i = ease.ease(easing), AXES[axis]

    def fn(f, t):
        r = r0.copy()
        r[i] += 2 * math.pi * turns * e(t)
        return r
    _bake(obj, "rotation_euler", f0, f1, fn)
    _log(f"turntable {obj.name} {f0}-{f1} turns={turns}")


def spin(obj, f0, f1, turns=3.0, axis="Z", easing="in_out", ramp=None):
    """Fast spin with controlled ease in/out (or a speed ramp)."""
    _, r0, _ = _state(obj, f0)
    e, i = ease.timing(easing, ramp), AXES[axis]

    def fn(f, t):
        r = r0.copy()
        r[i] += 2 * math.pi * turns * e(t)
        return r
    _bake(obj, "rotation_euler", f0, f1, fn)
    _log(f"spin {obj.name} {f0}-{f1} turns={turns}")


def gear(obj, f0, f1, turns=1.0, axis="Z", ratio=1.0):
    """Mechanical constant-speed rotation. For a meshing pair use ratio = -teeth_driver / teeth_driven."""
    turntable(obj, f0, f1, turns * ratio, axis, "linear")


def open_close(obj, f0, f1, degrees=90.0, axis="Z", easing="in_out", close=False):
    """Hinge open (or close) by `degrees` about the object's origin (put the origin on the hinge)."""
    _, r0, _ = _state(obj, f0)
    e, i = ease.ease(easing), AXES[axis]
    sign = -1 if close else 1

    def fn(f, t):
        r = r0.copy()
        r[i] += sign * math.radians(degrees) * e(t)
        return r
    _bake(obj, "rotation_euler", f0, f1, fn)


# ---------------------------------------------------------------- location
def hover(obj, f0, f1, amplitude=0.05, period=48, direction="Z", phase=0.0):
    """Float / hover: gentle sine bob."""
    l0, _, _ = _state(obj, f0)
    d = _vec(direction)
    _bake(obj, "location", f0, f1,
          lambda f, t: l0 + d * amplitude * math.sin(2 * math.pi * ((f - f0) / period + phase)))


def bounce(obj, f0, f1, height=0.5, bounces=3, decay=0.55, direction="Z"):
    """Bounce on the spot: parabolic hops, each `decay` x the previous height (lands at f1)."""
    l0, _, _ = _state(obj, f0)
    d = _vec(direction)
    hs = [height * decay ** k for k in range(bounces)]
    ws = [math.sqrt(h) for h in hs]                         # hop time ~ sqrt(height) (gravity)
    tot = sum(ws)

    def fn(f, t):
        x = t * tot
        for h, w in zip(hs, ws):
            if x <= w:
                s = x / w
                return l0 + d * 4 * h * s * (1 - s)
            x -= w
        return l0
    _bake(obj, "location", f0, f1, fn)


def drop(obj, f0, f1, height=1.0, squash=0.15, direction="Z", impact_frames=6):
    """Drop from `height` above its current place with constant acceleration, then a short squash at impact."""
    l0, _, s0 = _state(obj, f0)
    d = _vec(direction)
    fi = f1 - impact_frames
    _bake(obj, "location", f0, fi, lambda f, t: l0 + d * height * (1 - t * t))
    if squash and impact_frames > 1:
        i = AXES[direction] if isinstance(direction, str) else 2
        def fn(f, t):
            k = 1 - squash * (1 - t) ** 2 * math.cos(3 * math.pi * t) if t < 1 else 1.0
            s = s0.copy()
            s[i] = s0[i] * k
            for j in range(3):
                if j != i:
                    s[j] = s0[j] * (1 + (1 - k) * 0.5)
            return s
        _bake(obj, "scale", fi, f1, fn)


def orbit_around(obj, f0, f1, center, turns=1.0, axis="Z", easing="linear"):
    """Move the object in a circle around `center` (keeps its distance)."""
    l0, _, _ = _state(obj, f0)
    c = Vector(center)
    off = l0 - c
    e = ease.ease(easing)
    ax = _vec(axis)
    from mathutils import Matrix
    _bake(obj, "location", f0, f1, lambda f, t: c + Matrix.Rotation(2 * math.pi * turns * e(t), 3, ax) @ off)


def wiggle(obj, f0, f1, amount=0.01, freq=14.0, channel="location", seed=1, decay=False):
    """Vibration / wiggle: smooth pseudo-random jitter (location in m, rotation in radians)."""
    _state(obj, f0)
    base = getattr(obj, channel).copy()
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    fps = bpy.context.scene.render.fps

    def fn(f, t):
        s = (f - f0) / fps
        k = amount * ((1 - t) if decay else 1.0)
        v = base.copy()
        for j in range(3):
            v[j] += k * (math.sin(2 * math.pi * freq * s + ph[j]) * 0.7 + math.sin(2 * math.pi * freq * 1.7 * s + ph[j + 3]) * 0.3)
        return v
    _bake(obj, channel, f0, f1, fn)


# ---------------------------------------------------------------- scale
def scale_pop(obj, f0, f1, overshoot=0.15, start=0.0):
    """Appear by scaling from `start` to the current scale with an overshoot."""
    _, _, s0 = _state(obj, f0)
    e = ease.overshoot(overshoot)
    _bake(obj, "scale", f0, f1, lambda f, t: s0 * (start + (1 - start) * e(t)) if t > 0 else s0 * max(start, 1e-4))


def inflate(obj, f0, f1, factor=1.4, easing="in_out", axes=(1, 1, 1)):
    """Inflate (factor > 1) / deflate (< 1) to a new size and stay there."""
    _, _, s0 = _state(obj, f0)
    e = ease.ease(easing)
    ax = Vector(axes)
    _bake(obj, "scale", f0, f1, lambda f, t: Vector([s0[j] * (1 + (factor - 1) * ax[j] * e(t)) for j in range(3)]))


def breathe(obj, f0, f1, amount=0.12, period=96, axes=(1, 0.6, 1)):
    """Expand / contract rhythmically (lungs: inhale/exhale), smooth sine."""
    _, _, s0 = _state(obj, f0)
    ax = Vector(axes)

    def fn(f, t):
        k = amount * (0.5 - 0.5 * math.cos(2 * math.pi * (f - f0) / period))
        return Vector([s0[j] * (1 + k * ax[j]) for j in range(3)])
    _bake(obj, "scale", f0, f1, fn)


def pulse(obj, f0, f1, bpm=72, amount=0.08, double=True):
    """Heartbeat: a 'lub-dub' contraction pair per beat at `bpm` (amount = size change)."""
    _, _, s0 = _state(obj, f0)
    beat = 60.0 / bpm
    fps = bpy.context.scene.render.fps

    def bump(x, c, w):
        return math.exp(-((x - c) / w) ** 2)

    def fn(f, t):
        x = ((f - f0) / fps) % beat / beat
        k = bump(x, 0.12, 0.05) + (0.6 * bump(x, 0.32, 0.05) if double else 0)
        return s0 * (1 + amount * k)
    _bake(obj, "scale", f0, f1, fn)


# ---------------------------------------------------------------- paths
def follow_path(obj, curve, f0, f1, easing="in_out", follow=True, start=0.0, end=1.0, ramp=None):
    """Move along a curve object (Follow Path constraint, eased offset)."""
    con = obj.constraints.new("FOLLOW_PATH")
    con.target = curve
    con.use_fixed_location = True
    con.use_curve_follow = follow
    con.forward_axis = "FORWARD_X"
    e = ease.timing(easing, ramp)
    _bake(obj, "offset_factor", f0, f1, lambda f, t: start + (end - start) * e(t), idblock=con)
    return con


def flow_along_path(proto, curve, f0, f1, count=20, laps=1.0, spread=0.0, seed=3, follow=True):
    """Stream of copies of `proto` moving one way along `curve` (blood cells in a vessel, particles in a pipe).
    Copies are linked duplicates spaced evenly; `spread` adds sideways scatter (m). Wrap-around frames use
    constant interpolation so motion blur never streaks across the frame."""
    rnd = random.Random(seed)
    copies = []
    for k in range(count):
        o = proto.copy()
        bpy.context.scene.collection.objects.link(o)
        if spread:
            o.delta_location = Vector([rnd.uniform(-spread, spread) for _ in range(3)])
        o.delta_rotation_euler = Euler([rnd.uniform(0, 6.28) for _ in range(3)])
        con = o.constraints.new("FOLLOW_PATH")
        con.target = curve
        con.use_fixed_location = True
        con.use_curve_follow = follow
        ph = k / count
        _bake(o, "offset_factor", f0, f1, lambda f, t, ph=ph: (ph + laps * t) % 1.0, idblock=con)
        for fc in anim.fcurves(o, con.path_from_id("offset_factor")):
            kps = fc.keyframe_points
            for a, b in zip(kps, list(kps)[1:]):
                if b.co.y < a.co.y:                     # wrapped: jump, don't sweep
                    a.interpolation = "CONSTANT"
        copies.append(o)
    proto.hide_render = proto.hide_viewport = True
    _log(f"flow_along_path {proto.name} x{count} on {curve.name} {f0}-{f1}")
    return copies


def path_curve(name, points, bevel=0.0):
    """Smooth NURBS-ish poly curve through points (for follow/flow); optional tube bevel to see it."""
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    sp = data.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    data.bevel_depth = bevel
    data.use_path = True
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------- groups
def explode(objs, f0, f1, distance=0.5, center=None, easing="in_out", assemble=False):
    """Exploded view: parts move away from the group centre along their own direction (assemble=True reverses:
    parts fly in to their current places)."""
    bpy.context.scene.frame_set(f0)
    pts = [o.matrix_world.translation.copy() for o in objs]
    c = Vector(center) if center is not None else sum(pts, Vector()) / len(pts)
    e = ease.ease(easing)
    for o, p in zip(objs, pts):
        d = (p - c)
        d = d.normalized() if d.length > 1e-6 else Vector((0, 0, 1))
        l0 = o.location.copy()
        if assemble:
            _bake(o, "location", f0, f1, lambda f, t, l0=l0, d=d: l0 + d * distance * (1 - e(t)))
        else:
            _bake(o, "location", f0, f1, lambda f, t, l0=l0, d=d: l0 + d * distance * e(t))
    _log(f"{'assemble' if assemble else 'explode'} {len(objs)} parts {f0}-{f1}")


def assemble(objs, f0, f1, distance=0.5, center=None, easing="out"):
    explode(objs, f0, f1, distance, center, easing, assemble=True)


# ---------------------------------------------------------------- visibility
def _fade_ready(obj):
    """Give each material of obj a transparency mix driven by the object's colour alpha (obj.color[3])."""
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or mat.get("fade_ready"):
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        link = next((l for l in nt.links if l.to_socket == out.inputs["Surface"]), None)
        if link is None:
            continue
        src = link.from_socket
        info = nt.nodes.new("ShaderNodeObjectInfo")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(info.outputs["Alpha"], mix.inputs["Fac"])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(src, mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        mat.surface_render_method = "BLENDED"
        mat["fade_ready"] = True


def fade(obj, f0, f1, start=1.0, end=0.0, easing="in_out"):
    """Fade / dissolve in or out through the object's alpha (works in Cycles and EEVEE)."""
    _fade_ready(obj)
    e = ease.ease(easing)

    def fn(f, t):
        c = list(obj.color)
        c[3] = start + (end - start) * e(t)
        return c
    _bake(obj, "color", f0, f1, fn)


def reveal(obj, f0, f1, overshoot=0.08):
    """Reveal: fade in while popping up from 60 % size."""
    fade(obj, f0, f1, 0.0, 1.0, "out")
    scale_pop(obj, f0, f1, overshoot, start=0.6)


# ---------------------------------------------------------------- particles
def emit(emitter, instance, f0, f1, count=200, lifetime=40, speed=0.5, size=1.0, size_random=0.3,
         gravity=0.0, seed=1):
    """Particle emission from an emitter mesh, rendering `instance` copies (bubbles, steam blobs, spores)."""
    mod = emitter.modifiers.new("Emit", "PARTICLE_SYSTEM")
    ps = mod.particle_system
    s = ps.settings
    s.count, s.frame_start, s.frame_end, s.lifetime = count, f0, f1, lifetime
    s.normal_factor = speed
    s.render_type = "OBJECT"
    s.instance_object = instance
    s.particle_size, s.size_random = size, size_random
    s.effector_weights.gravity = gravity
    s.use_rotations = True
    s.rotation_factor_random = 0.5
    ps.seed = seed
    emitter.show_instancer_for_render = False
    instance.hide_render = True
    _log(f"emit {count} x {instance.name} from {emitter.name} {f0}-{f1}")
    return ps


def move(obj, f0, f1, offset=(0.0, 0.0, 0.0), easing="in_out"):
    """Slide by `offset` (metres, world axes) over the range."""
    l0, _, _ = _state(obj, f0)
    e = ease.ease(easing)
    d = Vector(offset)
    _bake(obj, "location", f0, f1, lambda f, t: l0 + d * e(t))


PRESETS = {"move": move, "slide": move, "turntable": turntable, "spin": spin, "gear": gear, "open_close": open_close, "hover": hover,
           "float": hover, "bounce": bounce, "drop": drop, "orbit_around": orbit_around, "wiggle": wiggle,
           "vibrate": wiggle, "scale_pop": scale_pop, "inflate": inflate, "breathe": breathe,
           "expand_contract": breathe, "pulse": pulse, "heartbeat": pulse, "fade": fade, "reveal": reveal}


def animate(obj, preset, f0, f1, **params):
    """Apply a single-object preset by name (for manifests)."""
    if preset not in PRESETS:
        raise KeyError(f"motion.animate: unknown preset '{preset}'. Known: {sorted(PRESETS)}")
    return PRESETS[preset](obj, f0, f1, **params)
