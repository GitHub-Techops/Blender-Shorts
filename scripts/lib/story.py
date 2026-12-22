"""Acting and effect helpers shared by the survival Shorts of 2026-12-22 (lightning_hair, forest_floor, nuclear_flash,
wildfire_car, rip_current): one place for poses that every story needs, on top of quicksand.Actor.

    from lib import story
    man = story.person("manuel", at, 1.8, tee=True)      story.lie(man, f, at, yaw)      story.run(man, f0, f1, a, b)
    story.hair_up(wom, [(1, .6), (20, 1)], total)         story.sky_bolt("B1", top, foot, f)      story.cross(...)
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from . import anim, effects as fx, outdoor
from shots import power_line as pl
from shots import quicksand as qs
from shots import saw_stop as st
from shots import stuck_ring as sr

principled, box, ball, cyl, empty, keep = st.principled, st.box, st.ball, st.cyl, st.empty, st.keep
hide_keys, yaw_to = pl.hide_keys, pl.yaw_to
YELLOW, NAVY = (1.0, 0.82, 0.05), (0.05, 0.08, 0.25)
rad = math.radians


# ---------------------------------------------------------------- people
def at_z(at):
    return float(Vector(at).z)


def person(key, at=(0, 0, 0), height=1.8, tee=False):
    a = qs.Actor(key, Vector(at), height)
    if tee:
        a.tee("@WhyInsideFilms", 0.034 if key != "mike" else 0.019)
    a.ankle = min(a.bone_w("foot_l").z, a.bone_w("foot_r").z) - at_z(at)
    a.P.pose(1, **a.soft())
    return a


def seen(actor, spans, extra=()):
    """The person (and anything carried) renders only inside spans = [(first, last), ...]."""
    objs = list(actor.p.meshes) + list(actor.prints) + [c for o in extra for c in [o, *o.children_recursive]]
    ks = {1: True}
    for a, b in spans:
        ks[max(1, a)] = False
        ks[b + 1] = True
    hide_keys(objs, sorted(ks.items()))


LEGS0 = dict(upperleg_l=(0, 0, 0), lowerleg_l=(0, 0, 0), upperleg_r=(0, 0, 0), lowerleg_r=(0, 0, 0))


def stand(a, f, at, yaw, head=(0, 0, 0), spine=(0, 0, 0), **bones):
    """Feet on the ground, arms hanging unless `bones` says otherwise."""
    a.put(f, Vector(at), yaw)
    a.relaxed(f, head=head, spine=spine, **bones)


def reach(a, f, l=None, r=None, **bones):
    """Wrists at points in the person's own frame (metres, facing -Y, left = +X)."""
    d = {}
    if l is not None:
        d.update(a.arm("l", Vector(l), pole=(0.7, 0.3, -1)))
    if r is not None:
        d.update(a.arm("r", Vector(r), pole=(-0.7, 0.3, -1)))
    a.P.pose(f, **d, **bones)


def run(a, f0, f1, p, q, step=5, swing=42, **upper):
    """A run: bent elbows pumping against the legs, body leaning in, a small bounce."""
    p, q = Vector(p), Vector(q)
    yaw = yaw_to(q - p)
    n = max(2, round((f1 - f0) / step))
    for i in range(n + 1):
        f = f0 + round((f1 - f0) * i / n)
        k = 1 if i % 2 else -1
        a.put(f, p.lerp(q, i / n), yaw, dz=-0.03, pitch=0.16)
        if f > f0 and step > 3:
            mid = f - step // 2
            a.put(mid, p.lerp(q, (i - 0.5) / n), yaw, dz=0.03, pitch=0.16)
        legs = dict(upperleg_l=(-swing * k if k > 0 else swing * 0.7, 0, 0), upperleg_r=(-swing if k < 0 else swing * 0.7, 0, 0),
                    lowerleg_l=(18 if k > 0 else 66, 0, 0), lowerleg_r=(18 if k < 0 else 66, 0, 0))
        arms = upper or {**a.off("l", 0.12, 0.42 if k < 0 else -0.28, -0.45), **a.off("r", 0.12, 0.42 if k > 0 else -0.28, -0.45)}
        a.P.pose(f, **legs, **arms, head=(-6, 0, 0), spine_02=(6, 0, 4 * k))
    return yaw


def lie(a, f, at, yaw=0.0, face_down=False, lift=0.0, **bones):
    """On the ground on the back (head toward +Y at yaw 0) or face down (head toward -Y). `at` = under the hips."""
    a.put_hip(f, Vector(at) + Vector((0, 0, 0.115 + lift)), yaw, rad(88 if face_down else -88))
    a.P.pose(f, **{**LEGS0, "head": (0, 0, 0), "spine_02": (0, 0, 0), **bones})


def starfish(a):
    """Arms and legs spread for a person lying down."""
    return {**a.off("l", 0.86, 0.0, -0.2), **a.off("r", 0.86, 0.0, -0.2), "upperleg_l": (0, -16, 0), "upperleg_r": (0, 16, 0)}


def on_feet(a, f, clear=0.0):
    """Move the root up or down at frame f so the lower ankle is at its standing height (no floating, no sinking)."""
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    low = min(a.bone_w("foot_l").z, a.bone_w("foot_r").z)
    a.p.root.location.z += a.ankle + clear - low
    a.p.root.keyframe_insert("location", index=2, frame=f)


def crouch(a, f, at, yaw, deg=128, sway=0.0, **bones):
    """Low squat on the feet, knees forward, body curled."""
    a.put(f, Vector(at), yaw, dz=-0.5)
    a.relaxed(f, **{**dict(head=(18, 0, 0), spine=(26, 0, 0), upperleg_l=(-deg, sway, 0), upperleg_r=(-deg, sway, 0),
                           lowerleg_l=(deg + 34, 0, 0), lowerleg_r=(deg + 34, 0, 0)), **bones})
    on_feet(a, f)


def tracker(a, off=(0, 0, 0), bone="head", height=None):
    """Camera anchor that follows a bone (or the hips at a fixed height)."""
    off = Vector(off)

    def at(f):
        bpy.context.scene.frame_set(f)
        p = a.bone_w(bone) + off
        return Vector((p.x, p.y, height)) if height is not None else p
    return at


# ---------------------------------------------------------------- hair that stands up
def hair_up(a, keys, total, n=3000, length=(0.09, 0.21), color=(0.05, 0.028, 0.016), seed=3):
    """Fine strands over the scan's own hair; keys = [(frame, 0 = lying flat, 1 = standing straight out)]. Call it before
    the person is posed. Returns the strand object (pinned to the head bone)."""
    rnd = random.Random(seed)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    h = a.head_w()
    m = max(a.p.meshes, key=lambda o: len(o.data.vertices))
    pts = [m.matrix_world @ v.co for v in m.data.vertices]
    pts = [p for p in pts if abs(p.x - h.x) < 0.13 and -0.11 < p.y - h.y < 0.16 and p.z > h.z + 0.05]
    top = max(p.z for p in pts)
    c = Vector((h.x, h.y + 0.015, top - 0.11))
    roots = [p for p in pts if p.z > top - 0.075 or (p.y > h.y + 0.02 and p.z > top - 0.15)]
    vs0, vs1, vs2, fs = [], [], [], []
    for _ in range(n):
        p = rnd.choice(roots) + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.004
        d = (p - c).normalized()
        up = (d * 0.8 + Vector((0, 0, 0.75)) + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), 0)) * 0.12).normalized()
        flat = (Vector((d.x * 0.6, 0.55, -0.75)) - d * Vector((d.x * 0.6, 0.55, -0.75)).dot(d)).normalized()
        ln = rnd.uniform(*length)
        side = d.cross(Vector((0.3, 1, 0.2))).normalized()
        bend = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), 0)) * 0.1
        k, r0 = 7, rnd.uniform(0.00035, 0.0006)
        b = len(vs0)
        for i in range(k):
            t = i / (k - 1)
            q0 = p + flat * ln * t * 0.35 + d * 0.004
            q1 = p + (up + bend * t * t) * ln * t
            q2 = q1 + side * 0.03 * t * t
            r = r0 * (1 - 0.75 * t)
            for j in range(3):
                e = (side * math.cos(j * 2.094) + d.cross(side) * math.sin(j * 2.094)) * r
                vs0.append(q0 + e)
                vs1.append(q1 + e)
                vs2.append(q2 + e)
        fs += [(b + i * 3 + j, b + i * 3 + (j + 1) % 3, b + i * 3 + 3 + (j + 1) % 3, b + i * 3 + 3 + j) for i in range(k - 1) for j in range(3)]
    mat = principled(f"StaticHair{a.p.key}", color, rough=0.32)
    o = qs.mesh_obj(f"HairUp{a.p.key}", vs0, fs, mat, smooth=True)
    o.shape_key_add(name="Basis")
    for nm, vs in (("up", vs1), ("sway", vs2)):
        kb = o.shape_key_add(name=nm)
        for q, v in zip(kb.data, vs):
            q.co = v
        kb.value = 0.0
    ku, ks = o.data.shape_keys.key_blocks["up"], o.data.shape_keys.key_blocks["sway"]
    ev = lambda f: anim_eval(keys, f)                                                            # noqa: E731
    for f in range(1, total + 1, 3):
        v, sw = ev(f), 0.5 + 0.5 * math.sin(f * 0.33) * rnd.uniform(0.7, 1.0)
        ku.value, ks.value = v * (1 - 0.6 * sw), v * 0.6 * sw
        ku.keyframe_insert("value", frame=f)
        ks.keyframe_insert("value", frame=f)
    from shots import mosquito_magnet as mm
    mm.pin(o, a.rig, a.p.bone("head"), 1)
    a.prints.append(o)
    return o


def anim_eval(keys, f):
    if f <= keys[0][0]:
        return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if f <= b:
            x = (f - a) / max(1, b - a)
            return u + (v - u) * x * x * (3 - 2 * x)
    return keys[-1][1]


# ---------------------------------------------------------------- lightning
_BOLT = {}


def bolt_mat(strength=60.0, color=(0.5, 0.68, 1.0)):
    k = (strength, color)
    if k not in _BOLT or _BOLT[k].name not in bpy.data.materials:
        _BOLT[k] = fx.arc_material(f"SkyBolt{len(_BOLT)}", color, strength)
    return _BOLT[k]


def sky_bolt(name, top, foot, f, dur=9, width=0.05, seed=1, branches=7, light=4000.0, strength=60.0):
    """Cloud-to-ground lightning from frame f: a branching channel that flickers through three strikes, and its light."""
    rnd = random.Random(seed)
    top, foot = Vector(top), Vector(foot)
    H = (top - foot).length
    main = fx.bolt(top, foot, rnd, rough=0.13, depth=7)
    for k, (a, b, w) in enumerate(((f, f + 1, 1.0), (f + 3, f + 4, 0.75), (f + 6, f + dur - 1, 0.45))):
        sts = [fx.strand(main, width * w, width * 0.7 * w, 1.0, 1.0)]
        for _ in range(branches):
            i = rnd.randint(4, int(len(main) * 0.75))
            e = main[i] + Vector((rnd.gauss(0, 1), rnd.gauss(0, 0.5), -rnd.uniform(0.6, 1.5))) * H * 0.16
            sts.append(fx.strand(fx.bolt(main[i], e, rnd, rough=0.2, depth=5), width * 0.4 * w, width * 0.08, 0.8, 0.25))
        fx.visible(fx.tubes(f"{name}{k}", sts, bolt_mat(strength)), [(a, b)])
    if light:
        fx.point_light(f"{name}Light", foot + Vector((0.3, -1.2, 2.2)), (0.7, 0.82, 1.0), 0.5,
                       [(f - 1, 0.0), (f, light), (f + 2, light * 0.15), (f + 3, light * 0.7), (f + 5, light * 0.1), (f + 6, light * 0.3), (f + dur + 3, 0.0)])


def body_current(a, name, total, f0, f1, start="hand_r", glass=True):
    """See-through person with current from one point of the body to both feet; the pose must hold from f0 to f1."""
    if glass:
        for m in a.p.meshes:
            for i in range(len(m.material_slots)):
                fx.glass_cloth(m, f0, f1, slot=i)
    bpy.context.scene.frame_set(f0 + 6)
    bpy.context.view_layer.update()
    b = a.bone_w
    chest, hip = b("spine_03"), b("hip")
    first = [b("head") + (b("head") - chest) * 0.6, b("neck")] if start == "head" else [b(start), b(start.replace("hand", "lowerarm")), b(start.replace("hand", "upperarm"))]
    for sd in "lr":
        path = fx.smooth([*first, chest, hip, b(f"upperleg_{sd}"), b(f"lowerleg_{sd}"), b(f"foot_{sd}")])
        fx.current_along(f"{name}{sd}", path, total, f0, f1, random.Random(5))


# ---------------------------------------------------------------- signs
def sign(name, text, at, size, plate=YELLOW, ink=NAVY, face=None, tilt=0.0, f0=None, f1=None):
    """Text plate that faces -Y (or the direction `face`), popping in at f0."""
    at = Vector(at)
    o = pl.tbox(name, text, at, size, ink, principled(name + "Plate", plate, rough=0.5, emit=0.5))
    if face is not None or tilt:
        pl.turn_to(o, at, yaw_to(Vector(face)) if face is not None else 0.0, tilt)
    if f0:
        sr.pop_in(o, f0, f1)
    return o


def cross(name, at, size, face, f0, f1, color=(1.0, 0.03, 0.03)):
    """Big red X facing direction `face`."""
    from . import xray
    m = xray.glow(name + "M", color, strength=1.25, alpha=1.0)
    e = empty(name, at)
    for k in (-1, 1):
        b = box(f"{name}{k}", (-size, -0.012, -size * 0.1), (size, 0.012, size * 0.1), m, bevel=size * 0.05)
        b.rotation_euler = (0, rad(45 * k), 0)
        b.parent = e
        b.visible_shadow = False
    e.rotation_euler = (0, 0, yaw_to(Vector(face)))
    pl.show(list(e.children), f0, f1)
    anim.keys(e, "scale", [(f0, (0.2,) * 3), (f0 + 4, (1.2,) * 3), (f0 + 7, (1, 1, 1))])
    return e


# ---------------------------------------------------------------- car with two seats
CAR_SEATS = {"driver": Vector((0.16, -0.35, 0)), "other": Vector((0.16, 0.35, 0))}


def see_through_car(at, rot=180, glass=0.16):
    car, meshes = pl.import_scaled(("models", "ace_11_car", "scene.gltf"), "Car", 1.45, Vector(at), rot_deg=rot)
    for m in {sl.material for o in meshes for sl in o.material_slots if sl.material}:
        if "Transperent" in m.name:
            b = m.node_tree.nodes["Principled BSDF"]
            for l in list(b.inputs["Alpha"].links):
                m.node_tree.links.remove(l)
            b.inputs["Alpha"].default_value = glass
    ld = bpy.data.lights.new("Cabin", "AREA")
    ld.energy, ld.size = 9.0, 0.5
    o = bpy.data.objects.new("Cabin", ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = Vector(at) + Matrix.Rotation(rad(rot - 180), 3, "Z") @ Vector((-0.55, -0.35, 1.36))
    o.visible_camera = o.visible_glossy = o.visible_transmission = False
    keep(o, car)
    return car, meshes


def sit_in_car(a, f, car_at, seat="driver", rot=180, dz=-0.42, **bones):
    """Seated, facing the car's front (rot 180 = front toward -X)."""
    turn = rad(rot - 180)
    p = Vector(car_at) + Matrix.Rotation(turn, 3, "Z") @ CAR_SEATS[seat]
    a.put(f, p, rad(-90) + turn, dz=dz)
    a.P.pose(f, **{**dict(upperleg_l=(-84, 0, 0), upperleg_r=(-84, 0, 0), lowerleg_l=(14, 0, 0), lowerleg_r=(14, 0, 0),
                          head=(0, 0, 0), spine_02=(0, 0, 0)), **bones})


# ---------------------------------------------------------------- sets
def clean_set(kind, keep_trees=lambda p: True, seed=7, hdri=None, sky=1.0, sky_turn=0.0, sun=(50, -30), sun_power=2.4, props=False,
              hdri2=None, fill=0.8, ground_value=None):
    """outdoor.build() without its stock props; trees and shrubs only where keep_trees(position) is true."""
    from . import common
    sc = bpy.context.scene
    s = outdoor.build(kind, seed=seed)
    for o in s["objects"]:
        n = o.name
        stock = n.startswith(f"{kind}_") and "_tree" not in n and "_shrub" not in n
        plant = "_tree" in n or "_shrub" in n
        if (stock and not props) or n.startswith("Path_") or (plant and not keep_trees(o.matrix_world.translation)):
            for c in [o, *o.children_recursive]:
                c.hide_render = c.hide_viewport = True
        if o.type == "LIGHT":
            o.rotation_euler = (rad(sun[0]), 0, rad(sun[1]))
            o.data.energy = sun_power
            s["sun"] = o
    if hdri:
        common.world_hdri(common.asset("hdri", hdri, f"{hdri}_2k.hdr"), strength=sky, rotation_z=rad(sky_turn))
    if hdri2:                                                    # a second sky, mixed in by s["mix"] (0 -> 1)
        nt = sc.world.node_tree
        env = next(n for n in nt.nodes if n.type == "TEX_ENVIRONMENT")
        e2, mx, v = nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeValue")
        e2.image = bpy.data.images.load(common.asset("hdri", hdri2, f"{hdri2}_2k.hdr"), check_existing=True)
        nt.links.new(env.inputs["Vector"].links[0].from_socket, e2.inputs["Vector"])
        mx.data_type = "RGBA"
        dst = env.outputs["Color"].links[0].to_socket
        nt.links.new(v.outputs[0], mx.inputs[0])
        nt.links.new(env.outputs["Color"], mx.inputs[6])
        nt.links.new(e2.outputs["Color"], mx.inputs[7])
        nt.links.new(mx.outputs[2], dst)
        v.outputs[0].default_value = 0.0
        s["mix"] = v.outputs[0]
    if fill:                                                     # soft light from the camera side, so faces never go black
        ld = bpy.data.lights.new("FrontFill", "SUN")
        ld.energy, ld.angle = fill, rad(70)
        fo = bpy.data.objects.new("FrontFill", ld)
        sc.collection.objects.link(fo)
        fo.rotation_euler = (rad(62), 0, rad(14))
        fo.visible_glossy = False                                 # no white blob mirrored in car windows
        s["fill"] = ld
    if ground_value is not None:                                 # the bare ground between grass clumps, darker = no patchwork
        g = next(o for o in s["objects"] if o.name.startswith("Ground_"))
        for n in g.active_material.node_tree.nodes:
            if n.type == "HUE_SAT":
                n.inputs["Value"].default_value = ground_value
    s["sky"] = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"]
    return s


def ray_mark(obj):
    obj.visible_shadow = False
    return obj


# ---------------------------------------------------------------- heat, water, air: light that flows along paths
def flow(name, paths, total, f0, f1, stops, width=0.012, speed=1.0, strength=9.0, packets=3.0, fade=6):
    """Soft glowing streams along world-space paths (t 0 -> 1), packets of light moving along them. stops = colours over t:
    [(0, rgb), (1, rgb)]; speed = path lengths per second; visible f0..f1 with a short fade."""
    q = fx.Nodes(name + "M")
    t, clk = q.attr("t"), fx.clock(q, total)
    ph = q.math("SUBTRACT", q.math("ADD", q.math("MULTIPLY", t, packets), q.attr("hotness")), q.math("MULTIPLY", clk, speed * packets / 24.0))
    pk = q.math("POWER", q.math("ADD", 0.5, q.math("MULTIPLY", 0.5, q.math("SINE", q.math("MULTIPLY", ph, 2 * math.pi)))), 2.0)
    lw = q.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    soft = q.math("POWER", q.math("SUBTRACT", 1.0, lw.outputs["Facing"]), 2.0)
    ends = q.math("MULTIPLY", q.math("MULTIPLY", t, 9.0, clamp=True), q.math("MULTIPLY", q.math("SUBTRACT", 1.0, t), 5.0, clamp=True))
    v = q.n("ShaderNodeValue")
    f1 += fade <= 2                                              # a flow that ends on a cut stays on through the last frame
    for f, x in ((f0 - 1, 0.0), (f0 + fade, 1.0), (f1 - (1 if fade <= 2 else fade), 1.0), (f1, 0.0)):
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    front = q.math("SUBTRACT", 1.0, q.n("ShaderNodeNewGeometry").outputs["Backfacing"])
    amp = q.math("MULTIPLY", q.math("MULTIPLY", q.math("ADD", 0.16, pk), soft), q.math("MULTIPLY", q.math("MULTIPLY", ends, front), v.outputs[0]))
    q.glow(q.ramp(t, stops), q.math("MULTIPLY", amp, strength))
    sts = []
    rnd = random.Random(len(paths))
    for p0 in paths:                                             # each stream = 3 fine threads, every one with its own rhythm
        for j in range(3):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * width * 1.6
            p = fx.smooth([Vector(c) + d * (i / max(1, len(p0) - 1)) for i, c in enumerate(p0)], 3)
            k, ph0, w = len(p) - 1, rnd.random(), width * rnd.uniform(0.28, 0.5)
            sts.append((p, [w] * (k + 1), [i / k for i in range(k + 1)], [ph0] * (k + 1)))
    o = fx.tubes(name, sts, q.m, sides=10)
    o.visible_shadow = False
    fx.visible(o, [(f0, f1)])
    return o


ORANGE, COLD = (1.0, 0.28, 0.02), (0.02, 0.2, 1.0)


def warm(a, keys, color=ORANGE, strength=0.85, rim=0.12):
    """Body heat: the person glows from inside, keys = [(frame, 0-1)]."""
    for m in a.p.meshes:
        for sl in m.material_slots:
            sl.material = sl.material.copy()
            q = fx.Nodes.__new__(fx.Nodes)
            q.m, q.nt = sl.material, sl.material.node_tree
            out = next(n for n in q.nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
            src = out.inputs["Surface"].links[0].from_socket
            v = q.n("ShaderNodeValue")
            for f, x in keys:
                v.outputs[0].default_value = x
                v.outputs[0].keyframe_insert("default_value", frame=f)
            lw = q.n("ShaderNodeLayerWeight")
            lw.inputs["Blend"].default_value = 0.5
            em, add = q.n("ShaderNodeEmission"), q.n("ShaderNodeAddShader")
            em.inputs["Color"].default_value = (*color, 1)
            q.link(q.math("MULTIPLY", v.outputs[0], q.math("ADD", strength * rim, q.math("MULTIPLY", q.math("POWER", lw.outputs["Facing"], 1.6), strength))),
                   em.inputs["Strength"])
            q.link(src, add.inputs[0])
            q.link(em.outputs[0], add.inputs[1])
            q.link(add.outputs[0], out.inputs["Surface"])
            q.m.cycles.emission_sampling = "NONE"


# ---------------------------------------------------------------- leaves and stars
LEAF_COLOURS = ((0.32, 0.13, 0.03), (0.42, 0.21, 0.05), (0.22, 0.1, 0.03), (0.3, 0.2, 0.06), (0.16, 0.13, 0.04))


def leaf_mesh(name, color, rnd, size=0.055, wet=False):
    """One curled autumn leaf with a midrib (about 5 cm), both sides visible."""
    n, vs, fs = 9, [], []
    curl, twist = rnd.uniform(0.15, 0.5), rnd.uniform(-0.4, 0.4)
    for i in range(n):
        t = i / (n - 1)
        w = math.sin(math.pi * min(1, t * 1.06) ** 0.75) * 0.36 * (1 + 0.18 * (i % 2))
        for k in (-1, -0.5, 0, 0.5, 1):
            vs.append(Vector(((t - 0.5), k * w, curl * (t - 0.5) ** 2 + abs(k) * w * 0.45 + twist * k * w * (t - 0.5))) * size * 1.6)
    for i in range(n - 1):
        for k in range(4):
            fs.append((i * 5 + k, i * 5 + k + 1, i * 5 + k + 6, i * 5 + k + 5))
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.shade_smooth()
    m = principled(name + "M", color, rough=0.12 if wet else 0.6, coat=0.6 if wet else 0.0)
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    nz, mp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 90.0, 6.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mp.data_type = "RGBA"
    mp.inputs[6].default_value, mp.inputs[7].default_value = (*[c * 0.45 for c in color], 1), (*[min(1, c * 1.7) for c in color], 1)
    nt.links.new(nz.outputs["Fac"], mp.inputs[0])
    nt.links.new(mp.outputs[2], b.inputs["Base Color"])
    me.materials.append(m)
    return me


def leaves(name, points, rnd, scale=(0.7, 1.5), wet=False, tilt=0.5):
    """Leaf litter: one leaf per point (shared meshes)."""
    kinds = [leaf_mesh(f"{name}K{i}", c, rnd, wet=wet) for i, c in enumerate(LEAF_COLOURS)]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    out = []
    for i, p in enumerate(points):
        o = bpy.data.objects.new(f"{name}{i}", rnd.choice(kinds))
        o.location = p
        o.rotation_euler = (rnd.gauss(0, tilt), rnd.gauss(0, tilt), rnd.uniform(0, 6.28))
        k = rnd.uniform(*scale)
        o.scale = (k, k, k)
        col.objects.link(o)
        out.append(o)
    return out


def star(name, at, r, mat):
    vs = [(0, -r * 0.22, 0), (0, r * 0.22, 0)] + [((r if i % 2 == 0 else r * 0.45) * math.sin(i * math.pi / 5), 0, (r if i % 2 == 0 else r * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]
    fs = [(0, 2 + i, 2 + (i + 1) % 10) for i in range(10)] + [(1, 2 + (i + 1) % 10, 2 + i) for i in range(10)]
    return qs.mesh_obj(name, vs, fs, mat, loc=at)


def hug_path(points, centre, target_objs, out=0.012):
    """Points pressed onto the surface of objects (current that runs over a car body): each is cast toward `centre`."""
    sc = bpy.context.scene
    names = {o.name for o in target_objs}
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    res = []
    for p in points:
        p = Vector(p)
        c = Vector((p.x, centre.y, min(p.z, centre.z)))
        d = (c - p).normalized()
        o0, hitp = p.copy(), None
        for _ in range(12):
            ok, loc, _n, _i, ob, _m = sc.ray_cast(dg, o0, d, distance=3)
            if not ok:
                break
            if ob.name in names:
                hitp = loc
                break
            o0 = loc + d * 0.002
        res.append(hitp - d * out if hitp else p)
    return res


def apartment(at, cols=7, floors=3, door=3, name="Block"):
    """A closed apartment front put together from the Poly Haven kit (3 x 3 m pieces). `at` = its lower left corner; faces -Y.
    Returns the window objects."""
    root, ms = outdoor._place("modular_urban_apartments_facade", f"{name}Kit", (0, -500))
    bpy.context.view_layer.update()
    kit = {}
    for m in ms:
        kit.setdefault(m.name.split(".")[0], m)
    at, sc, wins = Vector(at), bpy.context.scene, []
    ref = lambda n: Vector([min((kit[n].matrix_world @ Vector(c))[i] for c in kit[n].bound_box) for i in range(3)])   # noqa: E731
    wall_y = ref("wall_standard_standard_01").y

    def copy(n, corner, base):
        """Piece n moved so the kit point `base` lands on `corner`."""
        o = bpy.data.objects.new(f"{name}_{n}", kit[n].data)
        sc.collection.objects.link(o)
        o.matrix_world = Matrix.Translation(corner - base) @ kit[n].matrix_world
        return o

    for c in range(cols):
        for f in range(floors):
            p = at + Vector((3 * c, 0, 3 * f))
            kind = "door_centered_large_01" if f == 0 and c == door else \
                f"window_centered_{('large', 'double', 'small')[(c * 2) % 3]}_0{1 if f == 0 else 2}"
            wb = ref("wall_" + kind)
            b = Vector((wb.x, wall_y, wb.z))
            copy("wall_" + kind, p, b)
            w = copy(kind, p, b)
            if "window" in kind:
                wins.append(w)
        p = at + Vector((3 * c, 0, 0))
        s = ref("wall_standard_standard_01")
        if c != door:
            r = ref("base_standard_01")
            copy("base_standard_01", p, Vector((s.x, wall_y, r.z)))
        for f in range(1, floors):
            r = ref("cornice_standard_standard_01")
            copy("cornice_standard_standard_01", p + Vector((0, 0, 3 * f - 0.1)), Vector((s.x, wall_y, r.z)))
        r = ref("crown_standard_standard_01")
        copy("crown_standard_standard_01", p + Vector((0, 0, 3 * floors - 0.35)), Vector((s.x, wall_y, r.z)))
    inside = principled("BlockInside", (0.03, 0.028, 0.026), rough=0.9)
    side = kit["wall_standard_standard_01"].active_material
    box(f"{name}Body", at + Vector((0.02, 0.35, 0)), at + Vector((3 * cols - 0.02, 7.0, 3 * floors - 0.05)), inside)
    for x in (0.0, 3 * cols - 0.05):
        box(f"{name}Side{x:.0f}", at + Vector((x, 0.005, 0)), at + Vector((x + 0.05, 7.0, 3 * floors)), side)
    for m in ms:
        bpy.data.objects.remove(m)
    return wins


def cloud_ball(name, at, r, heat, size=(1, 1, 1), rough=0.35, seed=0):
    """A boiling fire/smoke ball: noise-displaced sphere, `heat` = Value node material driver [(frame, 0..1)] hot -> cold."""
    q = fx.Nodes(name + "M")
    nz = q.n("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.6, 9.0
    q.link(q.n("ShaderNodeTexCoord").outputs["Object"], nz.inputs["Vector"])
    v = q.n("ShaderNodeValue")
    for f, x in heat:
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    k = q.math("SUBTRACT", q.math("ADD", q.math("MULTIPLY", nz.outputs["Fac"], 1.7), v.outputs[0]), 0.95)
    col = q.ramp(k, [(0.05, (0, 0, 0)), (0.25, (0.35, 0.03, 0.0)), (0.45, (1.0, 0.13, 0.0)), (0.7, (1.0, 0.33, 0.015)), (1.0, (1.0, 0.68, 0.2))])
    b, out = q.n("ShaderNodeBsdfPrincipled"), q.n("ShaderNodeOutputMaterial")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.17, 0.13, 0.11, 1), 1.0
    q.link(col, b.inputs["Emission Color"])
    q.link(q.math("ADD", 0.5, q.math("MULTIPLY", v.outputs[0], 1.7)), b.inputs["Emission Strength"])
    lw, tr, mx = q.n("ShaderNodeLayerWeight"), q.n("ShaderNodeBsdfTransparent"), q.n("ShaderNodeMixShader")      # soft rim, like vapour
    lw.inputs["Blend"].default_value = 0.5
    q.link(q.math("POWER", lw.outputs["Facing"], 2.6), mx.inputs[0])
    q.link(b.outputs[0], mx.inputs[1])
    q.link(tr.outputs[0], mx.inputs[2])
    q.link(mx.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=1.0, location=tuple(at))
    o = bpy.context.active_object
    o.name = name
    o.data.shade_smooth()
    o.scale = Vector(size) * r
    o.data.materials.append(q.m)
    for i, (sc_, st) in enumerate(((0.62, -rough), (0.27, -rough * 0.5), (0.12, -rough * 0.22))):
        t = bpy.data.textures.new(f"{name}T{i}", "VORONOI")                      # distance to a cell centre, turned inside out = round billows
        t.noise_scale = sc_
        d = o.modifiers.new(f"D{i}", "DISPLACE")
        d.texture, d.strength, d.mid_level = t, st, 0.45
    return o


# ---------------------------------------------------------------- fire
def flame_mat(total, name="Flame", strength=1.5, speed=1.0):
    """Flames on a card (object x -0.5..0.5, z 0..1): noise that climbs, a tapering body, black-red-orange-yellow; adds light only.
    Every object burns with its own rhythm (Object Info random) and its own strength (object colour alpha)."""
    q = fx.Nodes(name)
    sep = q.n("ShaderNodeSeparateXYZ")
    tc, oi = q.n("ShaderNodeTexCoord"), q.n("ShaderNodeObjectInfo")
    q.link(tc.outputs["Object"], sep.inputs[0])
    x, z, clk, rn = sep.outputs["X"], sep.outputs["Z"], fx.clock(q, total), oi.outputs["Random"]
    M = q.math

    def noise(sx, sz, sp, detail, off):
        nz, cb = q.n("ShaderNodeTexNoise"), q.n("ShaderNodeCombineXYZ")
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.0, detail
        q.link(M("MULTIPLY", x, sx), cb.inputs[0])
        q.link(M("ADD", M("MULTIPLY", rn, 80.0), M("ADD", off, M("MULTIPLY", clk, 0.012 * speed))), cb.inputs[1])
        q.link(M("SUBTRACT", M("MULTIPLY", z, sz), M("MULTIPLY", clk, sp * speed / 24.0)), cb.inputs[2])
        q.link(cb.outputs[0], nz.inputs["Vector"])
        return M("SUBTRACT", nz.outputs["Fac"], 0.5)

    big, fine = noise(3.0, 2.2, 3.2, 3.0, 0.0), noise(9.0, 5.0, 7.0, 5.0, 9.0)
    xx = M("ABSOLUTE", M("ADD", x, M("MULTIPLY", big, M("MULTIPLY", z, 0.9))))
    width = M("ADD", 0.03, M("MULTIPLY", M("POWER", M("SUBTRACT", 1.0, z, clamp=True), 0.8), 0.4))
    body = M("SUBTRACT", 1.0, M("DIVIDE", xx, width))
    f = M("ADD", M("MULTIPLY", body, 0.95), M("ADD", M("MULTIPLY", big, M("ADD", 0.5, M("MULTIPLY", z, 3.2))), M("MULTIPLY", fine, M("ADD", 0.7, M("MULTIPLY", z, 1.6)))))
    f = M("SUBTRACT", f, M("MULTIPLY", z, 0.45))
    f = M("MULTIPLY", M("MULTIPLY", f, M("MULTIPLY", z, 9.0, clamp=True), clamp=True), M("MULTIPLY", M("SUBTRACT", 0.5, M("ABSOLUTE", x)), 9.0, clamp=True), clamp=True)
    col = q.ramp(f, [(0.0, (0.45, 0.02, 0.0)), (0.25, (0.95, 0.1, 0.0)), (0.5, (1.0, 0.25, 0.008)), (0.78, (1.0, 0.47, 0.05)), (1.0, (1.0, 0.74, 0.26))])
    em, tr, mx, out = q.n("ShaderNodeEmission"), q.n("ShaderNodeBsdfTransparent"), q.n("ShaderNodeMixShader"), q.n("ShaderNodeOutputMaterial")
    q.link(col, em.inputs["Color"])                              # covers what is behind it: fifty added layers turned pink-white
    q.link(M("ADD", 0.5, M("MULTIPLY", f, strength)), em.inputs["Strength"])
    q.link(M("MULTIPLY", M("MULTIPLY", f, 2.4, clamp=True), oi.outputs["Alpha"]), mx.inputs[0])
    q.link(tr.outputs[0], mx.inputs[1])
    q.link(em.outputs[0], mx.inputs[2])
    q.link(mx.outputs[0], out.inputs["Surface"])
    return q.m


CARDS = []


def flame(name, at, w, h, mat, keys=((1, 1.0),)):
    """One flame card w x h metres standing on `at`; keys = [(frame, strength 0-1)]. effects(): face_camera()."""
    me = bpy.data.meshes.get("FlameCard")
    if not me:
        me = bpy.data.meshes.new("FlameCard")
        me.from_pydata([(-0.5, 0, 0), (0.5, 0, 0), (0.5, 0, 1), (-0.5, 0, 1)], [], [(0, 1, 2, 3)])
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.scale = at, (w, 1, h)
    if me.materials[0] != mat:
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mat
    for f, v in keys:
        o.color = (1, 1, 1, v)
        o.keyframe_insert("color", index=3, frame=f)
    o.visible_shadow = o.visible_diffuse = False
    CARDS.append(o)
    return o


def face_camera():
    """Turn every flame card toward the film camera, upright (call it in effects(), after the camera path is baked)."""
    cam = bpy.context.scene.camera
    for o in CARDS:
        c = o.constraints.new("LOCKED_TRACK")
        c.target, c.track_axis, c.lock_axis = cam, "TRACK_NEGATIVE_Y", "LOCK_Z"


def smoke_mat(total, name="Smoke", color=(0.05, 0.035, 0.028), density=0.9, scale=2.0, glow=(0.5, 0.12, 0.02)):
    """Rolling dark smoke on a big card (generated coordinates), lit from below by fire."""
    q = fx.Nodes(name)
    tc, sep, cb, nz = q.n("ShaderNodeTexCoord"), q.n("ShaderNodeSeparateXYZ"), q.n("ShaderNodeCombineXYZ"), q.n("ShaderNodeTexNoise")
    q.link(tc.outputs["Object"], sep.inputs[0])
    clk, M = fx.clock(q, total), q.math
    q.link(M("MULTIPLY", sep.outputs["X"], scale * 1.6), cb.inputs[0])
    q.link(M("MULTIPLY", clk, 0.003), cb.inputs[1])
    q.link(M("SUBTRACT", M("MULTIPLY", sep.outputs["Z"], scale), M("MULTIPLY", clk, 0.009)), cb.inputs[2])
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Distortion"].default_value = 1.4, 8.0, 0.6
    q.link(cb.outputs[0], nz.inputs["Vector"])
    ed = M("MULTIPLY", M("MULTIPLY", M("SUBTRACT", 0.5, M("ABSOLUTE", sep.outputs["X"])), 5.0, clamp=True),
           M("MULTIPLY", M("MULTIPLY", sep.outputs["Z"], 4.0, clamp=True), M("MULTIPLY", M("SUBTRACT", 1.0, sep.outputs["Z"]), 3.0, clamp=True)))
    a = M("MULTIPLY", M("MULTIPLY", M("SUBTRACT", nz.outputs["Fac"], 0.36), 3.2, clamp=True), M("MULTIPLY", ed, M("MULTIPLY", q.n("ShaderNodeObjectInfo").outputs["Alpha"], density)))
    em, tr, mx, out = q.n("ShaderNodeEmission"), q.n("ShaderNodeBsdfTransparent"), q.n("ShaderNodeMixShader"), q.n("ShaderNodeOutputMaterial")
    q.link(q.ramp(M("ADD", sep.outputs["Z"], M("MULTIPLY", M("SUBTRACT", nz.outputs["Fac"], 0.5), 0.8)), [(0.0, glow), (0.45, tuple(0.35 * g + c for g, c in zip(glow, color))), (1.0, color)]), em.inputs["Color"])
    q.link(a, mx.inputs[0])
    q.link(tr.outputs[0], mx.inputs[1])
    q.link(em.outputs[0], mx.inputs[2])
    q.link(mx.outputs[0], out.inputs["Surface"])
    return q.m


def embers(name, n, box, f0, f1, rnd, wind=(1.2, -0.5, 1.1), size=0.009):
    """Glowing sparks carried by the wind through a box ((x0, x1), (y0, y1), (z0, z1)); each loops until f1."""
    q = fx.Nodes(name + "M")
    q.glow((1.0, 0.27, 0.02), q.math("ADD", 4.5, 0.0))
    b = ball(name + "Src", size, (0, 0, -80), q.m, seg=8)
    out = []
    for i in range(n):
        o = bpy.data.objects.new(f"{name}{i}", b.data)
        bpy.context.scene.collection.objects.link(o)
        o.scale = Vector((1, 1, 1)) * rnd.uniform(0.35, 1.3)
        o.visible_shadow = o.visible_diffuse = False
        f = f0 - rnd.randint(0, 50)
        while f < f1:
            life = rnd.randint(40, 80)
            p = Vector([rnd.uniform(*c) for c in box])
            v = Vector(wind) * rnd.uniform(0.6, 1.5)
            a, g = rnd.uniform(0, 6), rnd.uniform(0.1, 0.3)
            for k in range(0, life, 10):
                o.location = p + v * (k / 24) + Vector((math.sin(a + k * 0.12) * g, math.cos(a + k * 0.1) * g, 0))
                o.keyframe_insert("location", frame=f + k)
            f += life
        for fc in fx.fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        out.append(o)
    pl.show(out, f0, f1 + 1)
    return out


def sky_tint(keys):
    """Multiply the whole sky by a colour: keys = [(frame, rgb)] (smoke-filled orange sky)."""
    nt = bpy.context.scene.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    src = bg.inputs["Color"].links[0].from_socket
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1.0
    nt.links.new(src, mx.inputs[6])
    nt.links.new(mx.outputs[2], bg.inputs["Color"])
    for f, c in keys:
        mx.inputs[7].default_value = (*c, 1)
        mx.inputs[7].keyframe_insert("default_value", frame=f)
