"""power_line, better effects (2026-12-22): applied on top of the finished videos/power_line/blend/world.blend, which is
opened and never saved over. Rings = light on the asphalt instead of pink paint, sparks = ballistic hot streaks that
bounce and cool, arcs = branching lightning, shot 6 = glassy see-through trousers with the current inside the legs.

blender.exe -b videos/power_line/blend/world.blend --python scripts/shots/power_line_v2.py -- <out dir> <frames>
  <frames>: global frame numbers and ranges, e.g. 8,30,381-463   (add --samples N / --size WxH / --save FILE)
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import speed  # noqa: E402

TL = json.load(open(os.path.join(ROOT, "videos", "power_line", "timeline.json"), encoding="utf-8"))
SH = {s["shot"]: (s["frame_start"] + 1, s["frame_start"] + s["frames"]) for s in TL["shots"]}
W_END = Vector((0.0, 0.8, 0.0))
TIP = W_END + Vector((0.03, -0.05, 0.04))
FPS = 24.0


# ---------------------------------------------------------------- mesh tubes with a per-point value and brightness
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
    now, st = cam_at(f), []
    for pts, *rest in strands:
        k = len(pts) - 1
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
def ring_material(total):
    """Rewire the VoltageField material in place, keeping its keyed 'phase' and 'alpha' values."""
    m = bpy.data.objects["VoltageField"].active_material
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
    x = q.math("FRACT", q.math("SUBTRACT", q.math("DIVIDE", q.math("ADD", r, wob), 1.1), phase.outputs[0]))
    # x runs 0..1 between two rings, outward: hot thin front at 1, tail trailing inward behind it
    front = q.math("POWER", x, 26.0)
    tail = q.math("MULTIPLY", q.math("POWER", x, 5.0), 0.2)
    lead = q.math("MULTIPLY", q.math("POWER", q.math("SUBTRACT", 1.0, x), 40.0), 1.0)
    core = q.math("MAXIMUM", front, lead)
    fall = q.math("POWER", q.math("SUBTRACT", 1.0, q.math("DIVIDE", r, 10.67), clamp=True), 0.8)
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
                if p.z < ground and v.z < 0:
                    p.z = ground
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


# ---------------------------------------------------------------- lightning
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


def ground_arcs(name, at, f0, f1, mat, seed, reach=(0.07, 0.24), n=3, size=1.0):
    rnd = random.Random(seed)
    src = at
    for f in range(f0, f1 + 1, 2):
        at = src(f) if callable(src) else src
        st = []
        for _ in range(rnd.randint(1, n)):
            a = rnd.uniform(0, 2 * math.pi)
            end = Vector((at.x, at.y, 0.004)) + Vector((math.cos(a), math.sin(a), 0)) * rnd.uniform(*reach)
            pts = bolt(at, end, rnd)
            for p in pts:
                p.z = max(p.z, 0.003)
            st.append(strand(pts, 0.0014 * size, 0.0007 * size))
            for _b in range(rnd.randint(1, 3)):
                i = rnd.randint(6, len(pts) - 6)
                e = pts[i] + (end - at).normalized() * rnd.uniform(0.02, 0.07) + Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 0))
                e.z = 0.003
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
    for f, e in keys:
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    return o


# ---------------------------------------------------------------- shot 6: glassy legs with the current inside
def smooth(pts, it=4):
    for _ in range(it):
        pts = [pts[0]] + [q for a, b in zip(pts, pts[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))] + [pts[-1]]
    return pts


def glass_trousers(obj, f_on, f_off):
    """Mix the trousers' own cloth with a dark glass shell whose folds and outline glow; keyed on and off."""
    m = obj.material_slots[0].material.copy()
    obj.material_slots[0].material = m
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
    """Light that runs along 't' (0 = front shoe, 1 = back shoe): a steady thread plus bright packets, wiped on."""
    q = Nodes(name)
    t, h, clk = q.attr("t"), q.attr("hotness"), clock(q, total)
    run = q.math("DIVIDE", q.math("SUBTRACT", clk, float(f_on)), 14.0)           # leg lengths travelled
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


def leg_current(sc, total, f0, f1):
    sc.frame_set(f0 + 20)
    bpy.context.view_layer.update()
    rig = bpy.data.objects["Object_4.001"]
    B = {b.name: b for b in rig.pose.bones}
    w = lambda n, tail=False: rig.matrix_world @ (B[n].tail if tail else B[n].head)       # noqa: E731
    fl, fr = w("mixamorig_LeftFoot_064"), w("mixamorig_RightFoot_059")
    kl, kr = w("mixamorig_LeftLeg_063"), w("mixamorig_RightLeg_00")
    hl, hr = w("mixamorig_LeftUpLeg_062"), w("mixamorig_RightUpLeg_058")
    mid = (hl + hr) / 2 + Vector((0, 0, -0.03))
    path = smooth([fl + Vector((0, 0, -0.05)), fl.lerp(kl, 0.5), kl, kl.lerp(hl, 0.55), hl.lerp(mid, 0.35) - Vector((0, 0, 0.03)), mid,
                   hr.lerp(mid, 0.35) - Vector((0, 0, 0.03)), kr.lerp(hr, 0.55), kr, fr.lerp(kr, 0.5), fr + Vector((0, 0, -0.05))])
    n = len(path)
    visible(tubes("LegHalo", [(path, [0.05] * n, [i / (n - 1) for i in range(n)], [1.0] * n)],
                  current_material("LegHaloM", total, f0, 1.5, soft=True), sides=24), [(f0, f1)])
    core = current_material("LegCoreM", total, f0, 16.0)
    rnd = random.Random(11)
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
        visible(tubes(f"LegCore{f:04}", st, core), [(f, f + 1)])
    # light it throws on the shoes and road; little arcs where each sole meets the ground
    arc = arc_material("SoleArc", (0.1, 0.42, 1.0), 14.0)
    for i, (nm, foot, toe) in enumerate((("L", fl, w("mixamorig_LeftToeBase_065")), ("R", fr, w("mixamorig_RightToeBase_060")))):
        start = f0 + (2 if i == 0 else 14)
        at = foot.lerp(toe, 0.4)
        keys = [(start - 1, 0.0)] + [(f, rnd.uniform(1.5, 5.0)) for f in range(start, f1, 2)] + [(f1, 0.0)]
        point_light(f"SoleLight{nm}", Vector((at.x - 0.1, at.y - 0.14, 0.1)), (0.2, 0.5, 1.0), 0.05, keys)
        ground_arcs(f"Sole{nm}", Vector((at.x, at.y, max(0.02, min(at.z - 0.06, 0.05)))), start, f1 - 1, arc, 40 + i, reach=(0.1, 0.26), n=3, size=1.5)


def upgrade(sc):
    total = TL["total_frames"]
    D = bpy.data.objects
    ring_material(total)
    # wire end: hook (until just after "danger")
    glow_end = D["WireTipGlow"]
    f_end = 45
    for fc in fcurves(glow_end):
        if fc.data_path == "hide_render":
            f_end = int(next(k.co.x for k in fc.keyframe_points if k.co.y > 0.5 and k.co.x > 1))
    print("[v2] hook sparks end at", f_end, flush=True)
    for o in list(D):
        if o.name.startswith("Arc") and o.type == "CURVE" or o.name in ("SparksA", "CurrentPath", "CurrentBase"):
            off(o)
            for md in o.modifiers:
                md.show_render = False
    tips = {}
    for f in range(1, f_end + 1):
        sc.frame_set(f)
        tips[f] = glow_end.matrix_world.translation.copy()
    tip = lambda f: tips[max(1, min(f_end, f))]                                       # noqa: E731
    glow_end.data.transform(Matrix.Scale(0.55, 4))          # a hot point, not a light bulb
    ballistic("HookSpark", tip, 1, f_end, spark_material(), per_frame=11.0, speed_=1.8, size=1.5, seed=4)
    ground_arcs("HookArc", tip, 1, f_end, arc_material("HookArcM", (0.16, 0.45, 1.0), 26.0), 9)
    rnd = random.Random(5)
    point_light("SparkWarm", TIP + Vector((0.0, -0.03, 0.05)), (1.0, 0.5, 0.18), 0.02,
                [(f, rnd.uniform(0.6, 4.5)) for f in range(1, f_end, 2)] + [(f_end, 0.0)])
    lt = D["ArcLight"].data                                 # it burned a white patch into the road
    for fc in fcurves(lt):
        if fc.data_path == "energy":
            for k in fc.keyframe_points:
                k.co.y *= 0.4
                k.handle_left.y *= 0.4
                k.handle_right.y *= 0.4
    lt.color = (0.35, 0.6, 1.0)
    D["ArcLight"].visible_glossy = False
    f0, f1 = SH[6]
    glass_trousers(D["Object_13.001"], f0, f1)
    leg_current(sc, total, f0, f1)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    opt = {}
    for k in ("--samples", "--size", "--save"):
        if k in a:
            i = a.index(k)
            opt[k] = a[i + 1]
            del a[i:i + 2]
    out, want = os.path.abspath(a[0]), []
    for part in a[1].split(","):
        lo, _, hi = part.partition("-")
        want += range(int(lo), int(hi or lo) + 1)
    sc = bpy.context.scene
    from lib import common
    common.use_gpu()
    upgrade(sc)
    if "--save" in opt:
        os.makedirs(os.path.dirname(os.path.abspath(opt["--save"])), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt["--save"]), copy=True, compress=True, relative_remap=False)
    if "--samples" in opt:
        sc.cycles.samples = int(opt["--samples"])
    if "--size" in opt:
        sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in opt["--size"].split("x"))
    sc.render.use_persistent_data = True
    os.makedirs(out, exist_ok=True)
    segs = speed.segments(sc, TL["total_frames"])
    for f in want:
        sc.render.use_motion_blur = next(b for x, y, b in segs if x <= f <= y)
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out, f"g_{f:04}.png")
        bpy.ops.render.render(write_still=True)
    print("[v2] rendered", len(want), "frames to", out, flush=True)


if __name__ == "__main__":
    main()
