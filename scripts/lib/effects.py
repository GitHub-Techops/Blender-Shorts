"""Electric and glass effects shared by every video (moved here from power_line_v2, 2026-12-22; the user loved that look).

Everything glows by ADDING light (Emission + Transparent), so it never covers the picture like paint.

  ground_rings(name, centre, keys)            glowing rings running outward over the ground
  ballistic(name, at, f0, f1, spark_material())   hot sparks: gravity, bounces, cooling
  ground_arcs(name, at, f0, f1, arc_material(...))   branching lightning from a point to the ground
  current_along(name, path, total, f0, f1)    electricity along any path; leg_current(rig, ...) = through both legs
  glass_cloth(obj, f_on, f_off)               clothes turn see-through for a while
  glass_figure(obj) + no_inner_parts(obj)     a whole person as clear glass
  point_light(...), face_fill(...)            light the effect throws; soft daylight on a face
  curl_hand(rig, side, keys)                  fingers round a phone / relaxed
  lens_moves(...), finale_tilt(...)           extra push-ins on static holds

WHERE TO CALL: sparks and arcs ride on the camera (camera blur would smear them into planks), so they need the FINISHED
camera path. Put them in `def effects(w):` of scripts/shots/<topic>.py: lib/world.py calls it after the camera is baked.
Example: tests/effects_kit.py. Lens changes go first in effects(), sparks after them.
"""
import math
import random
import re

import bpy
from mathutils import Quaternion, Vector

from . import people

FPS = 24.0


# ---------------------------------------------------------------- meshes, visibility, shader helpers
def tubes(name, strands, mat, sides=6):
    """strands = [(points, radii, t values, brightness values)] merged in one mesh; attributes "t" and "hotness" ("heat" is a reserved volume grid name in Cycles: reads 0)."""
    vs, fs, ts, hs = [], [], [], []
    for pts, rad, tv, hv in strands:
        base = len(vs)
        n = len(pts)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            d = d.normalized() if d.length > 1e-9 else Vector((0, 0, 1))
            u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            v = d.cross(u)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                vs.append(p + (u * math.cos(a) + v * math.sin(a)) * rad[i])
                ts.append(tv[i])
                hs.append(hv[i])
        for i in range(n - 1):
            for k in range(sides):
                j = (k + 1) % sides
                a, b = base + i * sides, base + (i + 1) * sides
                fs.append((a + k, a + j, b + j, b + k))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vs], [], fs)
    for nm, vals in (("t", ts), ("hotness", hs)):
        me.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", vals)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.visible_shadow = False
    o.cycles.use_motion_blur = False
    return o


_CAM = {}


def new_camera_path():
    """Forget remembered camera positions (lib/world.py calls it once the path is baked; lens moves do not matter)."""
    _CAM.clear()


def cam_at(f, sub=0.0):
    k = (f, round(sub, 2))
    if k not in _CAM:
        sc = bpy.context.scene
        g = f + sub
        sc.frame_set(math.floor(g), subframe=g - math.floor(g))
        _CAM[k] = sc.camera.matrix_world.copy()
    return _CAM[k]


def camera_tubes(name, strands, mat, f, sides=6, trail=False):
    """tubes() for one frame, riding on the camera: camera blur can't smear a streak into a plank. trail=True: the
    points of a strand were passed one after another during the shutter, so each is placed as the camera saw it then."""
    st = []
    turn = cam_at(f, -0.2).to_quaternion().rotation_difference(cam_at(f, 0.2).to_quaternion()).angle
    thin = 1 / (1 + turn * 45) if trail else 1.0
    for pts, rad, *rest in strands:
        k = len(pts) - 1
        rest = [[q * thin for q in rad], *rest]
        st.append(([cam_at(f, -0.2 + 0.4 * i / k if trail else 0.0).inverted() @ p for i, p in enumerate(pts)], *rest))
    o = tubes(name, st, mat, sides)
    o.parent = bpy.context.scene.camera
    o.matrix_parent_inverse.identity()
    o.cycles.use_motion_blur = True
    visible(o, [(f, f)])
    return o


def visible(o, spans):
    """Render-visible only inside [(first, last)] frames."""
    ks = {0: True}
    for a, b in spans:
        ks[a] = False
        ks.setdefault(b + 1, True)
    for f in sorted(ks):
        o.hide_render = o.hide_viewport = ks[f]
        o.keyframe_insert("hide_render", frame=f)
        o.keyframe_insert("hide_viewport", frame=f)


def off(o):
    o.animation_data_clear()
    o.hide_render = o.hide_viewport = True


class Nodes:
    """Small shader-writing helper."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.nt.nodes.clear()
        self.m.cycles.emission_sampling = "NONE"

    def n(self, kind, **props):
        x = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(x, k, v)
        return x

    def math(self, op, a, b=None, c=None, clamp=False):
        x = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                self.nt.links.new(v, x.inputs[i])
        return x.outputs[0]

    def link(self, a, b):
        self.nt.links.new(a, b)

    def attr(self, name):
        return self.n("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]

    def ramp(self, fac, stops):
        r = self.n("ShaderNodeValToRGB")
        el = r.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (p, c) in zip(el, stops):
            e.position, e.color = p, (*c, 1)
        self.link(fac, r.inputs["Fac"])
        return r.outputs["Color"]

    def glow(self, color, strength, through=(1, 1, 1)):
        """Added light over what is behind (never covers it like paint)."""
        em, tr, add = self.n("ShaderNodeEmission"), self.n("ShaderNodeBsdfTransparent"), self.n("ShaderNodeAddShader")
        out = self.n("ShaderNodeOutputMaterial")
        if isinstance(color, tuple):
            em.inputs["Color"].default_value = (*color, 1)
        else:
            self.link(color, em.inputs["Color"])
        self.link(strength, em.inputs["Strength"])
        if isinstance(through, tuple):
            tr.inputs["Color"].default_value = (*through, 1)
        else:
            self.link(through, tr.inputs["Color"])
        self.link(em.outputs[0], add.inputs[0])
        self.link(tr.outputs[0], add.inputs[1])
        self.link(add.outputs[0], out.inputs["Surface"])
        self.m.surface_render_method = "BLENDED"
        return self.m


def clock(nodes, total):
    """Value node that equals the frame number."""
    v = nodes.n("ShaderNodeValue")
    s = v.outputs[0]
    for f in (0, total):
        s.default_value = float(f)
        s.keyframe_insert("default_value", frame=f)
    for fc in fcurves(nodes.nt):
        if v.name in fc.data_path:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    return s


def fcurves(idb):
    act = idb.animation_data and idb.animation_data.action
    if not act:
        return []
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [fc for l in act.layers for st in l.strips for b in st.channelbags for fc in b.fcurves]


# ---------------------------------------------------------------- rings
def ring_material(m, total, radius=10.67, spacing=1.1):
    """Rings of light on the ground, not paint. Rewires material `m`, keeping its keyed Value nodes 'phase' (+1 = the
    rings moved out by one spacing) and 'alpha' (0-1). ground_rings() makes the disc and the material."""
    q = Nodes.__new__(Nodes)
    q.m, q.nt = m, m.node_tree
    phase, alpha = q.nt.nodes["phase"], q.nt.nodes["alpha"]
    for x in list(q.nt.nodes):
        if x not in (phase, alpha):
            q.nt.nodes.remove(x)
    t = clock(q, total)
    pos = q.n("ShaderNodeTexCoord").outputs["Object"]

    def noise(scale, w_speed, detail=3.0):
        x = q.n("ShaderNodeTexNoise", noise_dimensions="4D")
        x.inputs["Scale"].default_value, x.inputs["Detail"].default_value = scale, detail
        q.link(pos, x.inputs["Vector"])
        q.link(q.math("MULTIPLY", t, w_speed), x.inputs["W"])
        return x.outputs["Fac"]
    ln = q.n("ShaderNodeVectorMath", operation="LENGTH")
    q.link(pos, ln.inputs[0])
    r = ln.outputs["Value"]
    # the ring edge crackles a little, so it reads as electricity and not as a printed target
    wob = q.math("MULTIPLY", q.math("SUBTRACT", noise(2.6, 0.05, 5.0), 0.5), 0.17)
    x = q.math("FRACT", q.math("SUBTRACT", q.math("DIVIDE", q.math("ADD", r, wob), spacing), phase.outputs[0]))
    # x runs 0..1 between two rings, outward: hot thin front at 1, tail trailing inward behind it
    front = q.math("POWER", x, 26.0)
    tail = q.math("MULTIPLY", q.math("POWER", x, 5.0), 0.2)
    lead = q.math("MULTIPLY", q.math("POWER", q.math("SUBTRACT", 1.0, x), 40.0), 1.0)
    core = q.math("MAXIMUM", front, lead)
    fall = q.math("POWER", q.math("SUBTRACT", 1.0, q.math("DIVIDE", r, radius), clamp=True), 0.8)
    pulse = q.math("ADD", 0.8, q.math("MULTIPLY", q.math("SINE", q.math("SUBTRACT", q.math("MULTIPLY", r, 1.4),
                                                                      q.math("MULTIPLY", t, 0.32))), 0.3))
    spark = q.math("ADD", 0.55, q.math("MULTIPLY", noise(9.0, 0.12), 0.9))
    amp = q.math("MULTIPLY", q.math("MULTIPLY", fall, pulse), q.math("MULTIPLY", spark, alpha.outputs[0]))
    col = q.ramp(core, [(0.0, (1.0, 0.02, 0.42)), (0.55, (1.0, 0.05, 0.5)), (1.0, (1.0, 0.42, 0.78))])
    hot = q.math("MULTIPLY", q.math("ADD", q.math("MULTIPLY", core, 4.2), tail), amp)
    # the daylight on the asphalt drops slightly under a ring so the glow has something to stand against
    shade = q.math("SUBTRACT", 1.0, q.math("MULTIPLY", q.math("MULTIPLY", q.math("ADD", core, tail), alpha.outputs[0]), 0.4),
                   clamp=True)
    comb = q.n("ShaderNodeCombineColor")
    for i in range(3):
        q.link(shade, comb.inputs[i])
    q.glow(col, hot, comb.outputs[0])
    m.cycles.emission_sampling = "AUTO"


def ground_rings(name, centre, total, alpha, radius=10.67, spacing=1.1, period=22.0):
    """A flat disc of rings running outward from `centre`, one spacing every `period` frames.
    alpha = [(frame, 0-1), ...]. Returns the object (its material holds the keyed 'phase' and 'alpha' nodes)."""
    n = 96
    me = bpy.data.meshes.new(name)
    me.from_pydata([(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), 0) for i in range(n)],
                   [], [tuple(range(n))])
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = Vector(centre) + Vector((0, 0, 0.012))
    o.visible_shadow = False
    m = bpy.data.materials.new(name + "Mat")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    me.materials.append(m)
    for key, keys in (("phase", [(0, 0.0), (total, total / period)]), ("alpha", alpha)):
        v = m.node_tree.nodes.new("ShaderNodeValue")
        v.name = v.label = key
        for f, x in keys:
            v.outputs[0].default_value = x
            v.outputs[0].keyframe_insert("default_value", frame=f)
    for fc in fcurves(m.node_tree):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    ring_material(m, total, radius, spacing)
    m.surface_render_method = "BLENDED"
    return o


# ---------------------------------------------------------------- sparks
def spark_material():
    q = Nodes("HotSpark")
    h = q.attr("hotness")
    col = q.ramp(h, [(0.0, (0.75, 0.05, 0.005)), (0.4, (1.0, 0.24, 0.02)), (0.75, (1.0, 0.5, 0.07)), (1.0, (1.0, 0.8, 0.4))])
    return q.glow(col, q.math("ADD", 0.6, q.math("MULTIPLY", q.math("POWER", h, 1.6), 26.0)))


def ballistic(name, at, f0, f1, mat, per_frame=5.0, speed_=2.0, size=1.0, seed=0, ground=0.004, up=0.9):
    """Sparks thrown from `at`: gravity, drag, bounces on the ground, cooling. One streak mesh per frame."""
    rnd = random.Random(seed)
    frames = {f: [] for f in range(f0, f1 + 14)}
    for b in range(f0 - 16, f1):
        burst = per_frame * (3.0 if rnd.random() < 0.16 else 0.75)
        for _ in range(int(burst + rnd.random())):
            a, z = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.1, 1.0) * up
            h = math.sqrt(max(0.05, 1 - min(1, z) ** 2))
            v = Vector((math.cos(a) * h, math.sin(a) * h, z)) * speed_ * rnd.uniform(0.35, 1.5)
            p, life, t = (at(max(b, f0)) if callable(at) else at).copy(), rnd.uniform(0.2, 0.75), rnd.random() / FPS
            r = rnd.uniform(0.0006, 0.0013) * size
            dt, trail, age = 1 / (FPS * 8), [p.copy()], 0.0
            step = 0
            f = b
            while age < life and f < f1 + 13:
                v += Vector((0, 0, -9.8)) * dt - v * 1.3 * dt
                p = p + v * dt
                fl = ground(p) if callable(ground) else ground
                if p.z < fl and v.z < 0 and p.z > fl - 0.25:
                    p.z = fl
                    v = Vector((v.x * 0.6 + rnd.uniform(-.2, .2), v.y * 0.6 + rnd.uniform(-.2, .2), -v.z * rnd.uniform(0.25, 0.5)))
                trail.append(p.copy())
                age += dt
                step += 1
                if step % 8 == 0:
                    f += 1
                    if f in frames:
                        heat = max(0.0, 1 - age / life) ** 0.8 * rnd.uniform(0.75, 1.0)
                        tr = trail[-5:]                       # half a frame of travel, like a 180 degree shutter
                        k = len(tr)
                        frames[f].append((tr, [r * (0.25 + 0.75 * i / (k - 1)) for i in range(k)], [0.0] * k,
                                          [heat * (0.45 + 0.55 * i / (k - 1)) for i in range(k)]))
    out = []
    for f, st in frames.items():
        if st:
            out.append(camera_tubes(f"{name}{f:04}", st, mat, f, sides=5, trail=True))
    return out


# ---------------------------------------------------------------- lightning and light
def bolt(a, b, rnd, rough=0.22, depth=5):
    pts = [a, b]
    amp = (b - a).length * rough
    for _ in range(depth):
        new = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            m = (p + q) / 2 + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.8))) * amp * 0.5
            new += [m, q]
        pts, amp = new, amp * 0.55
    return pts


def strand(pts, r0, r1, h0=1.0, h1=0.6):
    k = len(pts) - 1
    return (pts, [r0 + (r1 - r0) * i / k for i in range(k + 1)], [i / k for i in range(k + 1)],
            [h0 + (h1 - h0) * i / k for i in range(k + 1)])


def arc_material(name, color, strength):
    q = Nodes(name)
    h = q.attr("hotness")
    col = q.ramp(h, [(0.0, color), (0.7, color), (1.0, (0.82, 0.93, 1.0))])
    return q.glow(col, q.math("MULTIPLY", h, strength))


def ground_arcs(name, at, f0, f1, mat, seed, reach=(0.07, 0.24), n=3, size=1.0, floor=0.0):
    rnd = random.Random(seed)
    src = at
    for f in range(f0, f1 + 1, 2):
        at = src(f) if callable(src) else src
        st = []
        for _ in range(rnd.randint(1, n)):
            a = rnd.uniform(0, 2 * math.pi)
            end = Vector((at.x, at.y, floor + 0.004)) + Vector((math.cos(a), math.sin(a), 0)) * rnd.uniform(*reach)
            pts = bolt(at, end, rnd)
            for p in pts:
                p.z = max(p.z, floor + 0.003)
            st.append(strand(pts, 0.0014 * size, 0.0007 * size))
            for _b in range(rnd.randint(1, 3)):
                i = rnd.randint(6, len(pts) - 6)
                e = pts[i] + (end - at).normalized() * rnd.uniform(0.02, 0.07) + Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 0))
                e.z = floor + 0.003
                st.append(strand(bolt(pts[i], e, rnd, depth=4), 0.0006 * size, 0.0002 * size, 0.8, 0.25))
        for g in (f, f + 1):
            camera_tubes(f"{name}{g:04}", st, mat, g)


def point_light(name, at, color, size, keys):
    ld = bpy.data.lights.new(name, "POINT")
    ld.color, ld.shadow_soft_size = color, size
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.visible_glossy = False            # its mirror image on the wet road sat half a metre from the source
    o.visible_camera = o.visible_transmission = False      # no white disc seen through a car window
    for f, e in keys:
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    return o


def face_fill(face, cam, keys, name="FaceFill", size=0.8):
    """Soft daylight on a face, from just above the lens. face, cam = world points; keys = [(frame, watts)]."""
    ld = bpy.data.lights.new(name, "AREA")
    ld.size, ld.color = size, (1.0, 0.96, 0.9)
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = face.lerp(cam, 0.75) + Vector((0, 0, 0.45))
    lo.rotation_euler = (face - lo.location).to_track_quat("-Z", "Y").to_euler()
    for f, e in keys:
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    return lo


# ---------------------------------------------------------------- see-through clothes and people, current inside
def smooth(pts, it=4):
    for _ in range(it):
        pts = [pts[0]] + [q for a, b in zip(pts, pts[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))] + [pts[-1]]
    return pts


def glass_cloth(obj, f_on, f_off, slot=0):
    """See-through clothes or skin: mix the material of `slot` with a dark glass shell whose folds and outline glow; keyed on and off."""
    m = obj.material_slots[slot].material.copy()
    obj.material_slots[slot].material = m
    q = Nodes.__new__(Nodes)
    q.m, q.nt = m, m.node_tree
    out = next(n for n in q.nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    cloth = out.inputs["Surface"].links[0].from_socket
    k = q.n("ShaderNodeValue")
    for f, v in ((f_on - 1, 0.0), (f_on + 7, 1.0), (f_off - 6, 1.0), (f_off, 0.0)):
        k.outputs[0].default_value = v
        k.outputs[0].keyframe_insert("default_value", frame=f)
    lw = q.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    rim = q.math("POWER", lw.outputs["Facing"], 2.4)
    back = q.n("ShaderNodeNewGeometry").outputs["Backfacing"]
    rim = q.math("MULTIPLY", rim, q.math("SUBTRACT", 1.0, q.math("MULTIPLY", back, 0.75)))
    em, tr, add, mix = (q.n(x) for x in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeMixShader"))
    em.inputs["Color"].default_value = (0.22, 0.62, 1.0, 1)
    q.link(q.math("MULTIPLY", rim, 1.1), em.inputs["Strength"])
    tr.inputs["Color"].default_value = (0.3, 0.38, 0.52, 1)
    gl = q.n("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.22
    gm = q.n("ShaderNodeMixShader")
    gm.inputs["Fac"].default_value = 0.07
    q.link(tr.outputs[0], gm.inputs[1])
    q.link(gl.outputs[0], gm.inputs[2])
    q.link(em.outputs[0], add.inputs[0])
    q.link(gm.outputs[0], add.inputs[1])
    q.link(k.outputs[0], mix.inputs["Fac"])
    q.link(cloth, mix.inputs[1])
    q.link(add.outputs[0], mix.inputs[2])
    q.link(mix.outputs[0], out.inputs["Surface"])


def current_material(name, total, f_on, strength, soft=False):
    """Light that runs along 't' (0 = start of the path, 1 = its end): a steady thread plus bright packets, wiped on."""
    q = Nodes(name)
    t, h, clk = q.attr("t"), q.attr("hotness"), clock(q, total)
    run = q.math("DIVIDE", q.math("SUBTRACT", clk, float(f_on)), 14.0)           # path halves travelled
    pk = q.math("POWER", q.math("FRACT", q.math("SUBTRACT", q.math("MULTIPLY", t, 2.0), q.math("MULTIPLY", run, 1.35))), 5.0)
    wipe = q.math("MULTIPLY", q.math("SUBTRACT", run, t), 12.0, clamp=True)
    amp = q.math("MULTIPLY", q.math("MULTIPLY", q.math("ADD", 0.3, pk), wipe), h)
    if soft:                                                                    # halo: bright in the middle, soft edge
        lw = q.n("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.5
        face = q.math("POWER", q.math("SUBTRACT", 1.0, lw.outputs["Facing"]), 3.0)
        front = q.math("SUBTRACT", 1.0, q.n("ShaderNodeNewGeometry").outputs["Backfacing"])
        amp = q.math("MULTIPLY", amp, q.math("MULTIPLY", face, front))
    col = q.ramp(amp, [(0.0, (0.02, 0.2, 1.0)), (0.45, (0.05, 0.38, 1.0)), (1.0, (0.45, 0.8, 1.0))])
    return q.glow(col, q.math("MULTIPLY", amp, strength))


def current_along(name, path, total, f0, f1, rnd=None):
    """Electricity running along a smooth world-space path (inside a leg, an arm, a wire) from f0 to f1: a soft halo, a
    bright thread and jittering side threads, wiped on from the path's start."""
    rnd = rnd or random.Random(11)
    n = len(path)
    visible(tubes(f"{name}Halo", [(path, [0.05] * n, [i / (n - 1) for i in range(n)], [1.0] * n)],
                  current_material(f"{name}HaloM", total, f0, 1.5, soft=True), sides=24), [(f0, f1)])
    core = current_material(f"{name}CoreM", total, f0, 16.0)
    for f in range(f0, f1 + 1, 2):                      # threads re-strike every 2 frames
        st = []
        for k in range(5):
            amp = 0.007 if k == 0 else 0.022
            o_, pts = Vector(), []
            for i, p in enumerate(path):
                o_ = o_ * 0.72 + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.6))) * amp * 0.55
                pts.append(p + o_)
            r = 0.0042 if k == 0 else 0.0017
            st.append((pts, [r] * n, [i / (n - 1) for i in range(n)], [1.0 if k == 0 else 0.6] * n))
        visible(tubes(f"{name}Core{f:04}", st, core), [(f, f + 1)])


def find_bone(rig, short):
    """Pose bone by the short name of lib/people.py ("foot_l", "ball_r", "head") on Renderpeople and Mixamo rigs."""
    for name in (short, {**people.MIXAMO, "ball_l": "LeftToeBase", "ball_r": "RightToeBase"}.get(short)):
        for b in rig.pose.bones if name else ():
            if re.search(rf"(^|_){re.escape(name)}(_\d+)?$", b.name):
                return b
    raise KeyError(f"{rig.name}: no bone '{short}'")


def leg_current(rig, total, f0, f1, floor=0.0, seed=11):
    """Step voltage: current up one leg and down the other of a standing or slow-motion person, light on the shoes, small
    arcs under each sole. The path is taken at f0 + 20, so the legs must hold still from f0 to f1."""
    sc = bpy.context.scene
    sc.frame_set(f0 + 20)
    bpy.context.view_layer.update()
    w = lambda n: rig.matrix_world @ find_bone(rig, n).head                                 # noqa: E731
    fl, fr = w("foot_l"), w("foot_r")
    kl, kr = w("lowerleg_l"), w("lowerleg_r")
    hl, hr = w("upperleg_l"), w("upperleg_r")
    mid = (hl + hr) / 2 + Vector((0, 0, -0.03))
    path = smooth([fl + Vector((0, 0, -0.05)), fl.lerp(kl, 0.5), kl, kl.lerp(hl, 0.55), hl.lerp(mid, 0.35) - Vector((0, 0, 0.03)), mid,
                   hr.lerp(mid, 0.35) - Vector((0, 0, 0.03)), kr.lerp(hr, 0.55), kr, fr.lerp(kr, 0.5), fr + Vector((0, 0, -0.05))])
    rnd = random.Random(seed)
    current_along("Leg", path, total, f0, f1, rnd)
    # light it throws on the shoes and road; little arcs where each sole meets the ground
    arc = arc_material("SoleArc", (0.1, 0.42, 1.0), 14.0)
    for i, (nm, foot, toe) in enumerate((("L", fl, w("ball_l")), ("R", fr, w("ball_r")))):
        start = f0 + (2 if i == 0 else 14)
        at = foot.lerp(toe, 0.4)
        keys = [(start - 1, 0.0)] + [(f, rnd.uniform(1.5, 5.0)) for f in range(start, f1, 2)] + [(f1, 0.0)]
        point_light(f"SoleLight{nm}", Vector((at.x - 0.1, at.y - 0.14, floor + 0.1)), (0.2, 0.5, 1.0), 0.05, keys)
        ground_arcs(f"Sole{nm}", Vector((at.x, at.y, max(floor + 0.02, min(at.z - 0.06, floor + 0.05)))), start, f1 - 1, arc, 40 + i, reach=(0.1, 0.26), n=3, size=1.5, floor=floor)


def glass_figure(o):
    """Clear glass figure: glowing outline and folds, the street visible through it."""
    q = Nodes("GhostGlass")
    lw = q.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    front = q.math("SUBTRACT", 1.0, q.n("ShaderNodeNewGeometry").outputs["Backfacing"])
    rim = q.math("MULTIPLY", q.math("ADD", 0.05, q.math("POWER", lw.outputs["Facing"], 2.0)), front)
    q.glow((0.25, 0.7, 1.0), q.math("MULTIPLY", rim, 2.6), (0.62, 0.78, 0.9))
    for sl in o.material_slots:
        sl.material = q.m


def no_inner_parts(o, limit=0.075):
    """Eyeballs, teeth and tongue show through a glass body: delete the small loose parts inside the head."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    k = 1.7 / max(max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3))   # mesh units -> m
    todo, gone = set(bm.verts), []
    while todo:
        stack, isl = [todo.pop()], []
        while stack:
            v = stack.pop()
            isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in todo:
                    todo.discard(w)
                    stack.append(w)
        d = max(max(v.co[i] for v in isl) - min(v.co[i] for v in isl) for i in range(3)) * k
        if d < limit:
            gone += isl
    print("[effects] inner verts removed:", len(gone), "of", len(bm.verts), flush=True)
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


# ---------------------------------------------------------------- hands and lens
FINGER = re.compile(r"(thumb|index|middle|ring|pinky)_?0?([123])(?=_|$)", re.I)


def curl_hand(rig, side, keys):
    """Curl one hand's fingers: keys = [(frame, degrees)] (15 = relaxed, 50 = round a phone)."""
    rig = bpy.data.objects[rig] if isinstance(rig, str) else rig
    root = rig
    while root.parent:
        root = root.parent
    ax = (rig.matrix_world.to_3x3().inverted() @ (root.matrix_world.to_3x3() @ Vector((0, 1, 0)))).normalized()
    k = 1 if side == "l" else -1
    for b in rig.pose.bones:
        n = b.name.lower()
        m = FINGER.search(n)
        on_side = ("lefthand" if side == "l" else "righthand") in n or re.search(rf"_{side}(_|$)", n)
        if not m or not on_side or m.group(1).lower() == "thumb":
            continue
        a = (b.bone.matrix_local.to_3x3().inverted() @ ax).normalized()
        b.rotation_mode = "QUATERNION"
        q0 = b.rotation_quaternion.copy()
        for f, deg in keys:
            b.rotation_quaternion = q0 @ Quaternion(a, math.radians(k * deg * {"1": 0.8, "2": 1.1, "3": 0.8}[m.group(2)]))
            b.keyframe_insert("rotation_quaternion", frame=f)


def lens_moves(sc, total, moves):
    """Extra push-ins on holds that were too static: moves = [(first, full, back, end, factor)]."""
    cam, vals = sc.camera, []
    for f in range(1, total + 1):
        sc.frame_set(f)
        vals.append(cam.data.lens)
    ease = lambda x: x * x * (3 - 2 * x)                                      # noqa: E731
    for f, v in enumerate(vals, 1):
        m = 1.0
        for a, b, c, d, k in moves:
            if a < f < d:
                m *= 1 + (k - 1) * (ease((f - a) / (b - a)) if f < b else 1.0 if f <= c else ease((d - f) / (d - c)))
        cam.data.lens = v * m
        cam.data.keyframe_insert("lens", frame=f)


def finale_tilt(sc, f_from, total):
    """Last framing: look a little higher (lens shift, no perspective change), so less empty lawn."""
    cam = sc.camera.data
    for f, v in ((1, 0.0), (f_from, 0.0), (f_from + 12, 0.09), (total, 0.09)):
        cam.shift_y = v
        cam.keyframe_insert("shift_y", frame=f)
