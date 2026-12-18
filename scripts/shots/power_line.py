"""'Never Step Near A Fallen Power Line' (power_line): single set, one camera path (lib/world.py).

First Short on the reusable outdoor kit (lib/outdoor.py "street"): wet asphalt street, a camera-side sidewalk, a
wooden utility pole (SLASH-RENDAR, CC BY) on the far side with three wires. One wire has snapped and lies across the
road, its tip sparking (W_END). Mike walks up with his phone, the ground lights up in magenta voltage rings (a
ripple shader on one disc), a rubber duck (ikki_3d, CC BY) gets zapped out of its puddle, his big stride freezes
with current running up one leg and down the other, the wire naps and an auto switch on the pole turns it back on,
Mike penguin-shuffles away. Then a second wire drops onto the parked Ace '11 with Claudia inside (stay in, call),
a ghost Claudia demonstrates the feet-together hop, Mike calls the power company from far away, and two neighbours
laugh from beyond the 35 ft ring.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, common, outdoor, people, xray
from shots import falling_elevator as fe
from shots import gas_pump as gp
from shots import mosquito_magnet as mm
from shots import saw_stop as st
from shots import stuck_ring as sr
from shots import tornado as tn
from shots import yawn as yw

principled, box, ball, cyl, empty, keep = st.principled, st.box, st.ball, st.cyl, st.empty, st.keep
key, show = tn.key, tn.show

W_END = Vector((0.0, 0.8, 0.0))            # where the snapped wire touches the road (centre of the voltage rings)
POLE_AT = Vector((-2.6, 8.8, 0.0))
POLE_H = 10.0
CAR_AT = Vector((-8.0, 3.2, 0.0))          # Ace '11, turned 180 degrees: front -X, driver door on the camera (-Y) side
R35 = 10.67                                 # 35 ft
M0 = Vector((3.8, -2.3, 0.0))               # Mike's walk: sidewalk -> near the wire
M1 = Vector((1.75, -0.35, 0.0))
M2 = Vector((1.35, -0.05, 0.0))             # after the big stride
M3 = Vector((4.6, -2.4, 0.0))               # after the shuffle / penguin
M4 = Vector((6.2, -3.2, 0.0))
M5 = Vector((8.6, -4.1, 0.0))
K0 = Vector((-1.6, -2.9, 0.0))              # Claudia on the sidewalk
PUDDLE = Vector((4.6, 4.2, 0.0))
MAGENTA = (1.0, 0.035, 0.5)
YELLOW = (1.0, 0.82, 0.05)
CURRENT = (0.06, 0.38, 1.0)


def yaw_to(d):
    """Root yaw (radians) that turns a person who faces -Y at rest toward direction d."""
    return math.atan2(d.x, -d.y)


def hide_keys(objs, keys):
    import shots.sneeze as sneeze
    sneeze.hide_keys(objs, keys)


# ================================================================ set
def wet_street(sc):
    s = outdoor.build("street", seed=4, scatter=True)
    # no stray kit props in the action area (the preset's bench / barrier / covered car)
    for o in list(s["objects"]):
        if o.name.startswith("street_") and not o.name.startswith("street_tree") and not o.name.startswith("street_shrub"):
            for c in [o] + list(o.children_recursive):
                c.hide_render = c.hide_viewport = True
        if o.name.startswith("Path_"):
            o.hide_render = o.hide_viewport = True
    for o in s["objects"]:                      # kit shrubs hang over the road, trees belong behind the far sidewalk
        if o.name.startswith("street_shrub") or (o.name.startswith("street_tree") and o.matrix_world.translation.y < 9.5):
            o.hide_render = o.hide_viewport = True
        if o.type == "LIGHT":                   # front-lit from the camera's left
            o.rotation_euler = (math.radians(50), 0, math.radians(-28))
            o.data.energy = 2.4
    mp = next(n for n in sc.world.node_tree.nodes if n.type == "MAPPING")
    mp.inputs["Rotation"].default_value[2] = math.radians(42)       # trees behind the street, the photo's sun behind us
    # wet asphalt: lower the roughness of the ground texture
    g = next(o for o in s["objects"] if o.name.startswith("Ground_"))
    nt = g.active_material.node_tree
    b = nt.nodes["Principled BSDF"]
    link = b.inputs["Roughness"].links[0] if b.inputs["Roughness"].links else None
    if link:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 0.7
        nt.links.new(link.from_socket, mul.inputs[0])
        nt.links.new(mul.outputs[0], b.inputs["Roughness"])
    for n in nt.nodes:
        if n.type == "NORMAL_MAP":
            n.inputs["Strength"].default_value = 0.45
    grass = outdoor.pbr_material("leafy_grass", 3.0, name="Verge", tint=(0.56, 1.35, 0.8), fade=(38, 58))
    v_ = outdoor.plane("Verge", 0, grass, loc=(0, 0, 0.006), sx=1, sy=1)
    for v, c in zip(v_.data.vertices, ((-60, -60), (60, -60), (60, -5.9), (-60, -5.9))):
        v.co = (*c, 0)
    # camera-side sidewalk with a curb, far-side sidewalk under the pole
    walk_m = outdoor.pbr_material("concrete_pavement", 2.0, name="Sidewalk", fade=(38, 58))
    for nm, y0, y1 in (("SidewalkNear", -5.9, -1.3), ("SidewalkFar", 7.6, 14.0)):
        o = box(nm, (-60, y0, 0.0), (60, y1, 0.13), walk_m)
        o.data.materials[0] = walk_m
    curb_m = principled("Curb", (0.62, 0.61, 0.58), rough=0.7)
    box("CurbNear", (-60, -1.42, 0.0), (60, -1.3, 0.15), curb_m, bevel=0.02)
    box("CurbFar", (-60, 7.6, 0.0), (60, 7.72, 0.15), curb_m, bevel=0.02)
    # centre line (yellow dashes) on the road
    paint = principled("RoadPaint", (0.85, 0.66, 0.08), rough=0.5)
    for x in range(-40, 41, 4):
        box(f"Dash{x}", (x, 3.12, 0.0), (x + 2.2, 3.28, 0.006), paint)
    # puddles (a mirror-ish dark water film), one holds the duck
    water = principled("Puddle", (0.02, 0.025, 0.03), rough=0.03)
    for i, (c, r) in enumerate(((PUDDLE, 0.95), (Vector((-3.4, 1.4, 0)), 0.7), (Vector((6.5, 1.0, 0)), 1.1),
                                (Vector((-5.5, -0.4, 0)), 0.6))):
        rr = random.Random(i + 11)
        ph = [rr.uniform(0, 6.28) for _ in range(3)]
        vs = []
        for k in range(64):
            a = 2 * math.pi * k / 64
            q = r * (1 + 0.14 * math.sin(2 * a + ph[0]) + 0.09 * math.sin(3 * a + ph[1]) + 0.05 * math.sin(5 * a + ph[2]))
            vs.append((q * math.cos(a), 0.7 * q * math.sin(a), 0.0))
        me = bpy.data.meshes.new(f"Puddle{i}")
        me.from_pydata(vs, [], [tuple(range(64))])
        me.materials.append(water)
        o = bpy.data.objects.new(f"Puddle{i}", me)
        sc.collection.objects.link(o)
        o.location = c + Vector((0, 0, 0.005))
    return s


def import_scaled(parts, name, height, at, rot_deg=0.0):
    root, meshes = st.import_any(parts, name)
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(meshes)
    k = height / (mx.z - mn.z)
    root.scale = tuple(v * k for v in root.scale)
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(meshes)
    root.location += Vector(at) - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bpy.context.view_layer.update()
    if rot_deg:
        piv = empty(name + "Pivot", Vector(at))
        keep(root, piv)
        piv.rotation_euler = (0, 0, math.radians(rot_deg))
        bpy.context.view_layer.update()
        return piv, meshes
    return root, meshes


def pole_attach(meshes):
    """World points of the crossarm's insulator tops: highest vertices near each end and the middle."""
    pts = [m.matrix_world @ v.co for m in meshes for v in m.data.vertices]
    top = max(p.z for p in pts)
    cx = sum(p.x for p in pts) / len(pts)
    arm = [p for p in pts if p.z > top - 1.2]
    xs = [p.x for p in arm]
    lo, hi = min(xs), max(xs)
    out = []
    for target in (lo + 0.12, cx, hi - 0.12):
        near = [p for p in arm if abs(p.x - target) < 0.18]
        out.append(max(near, key=lambda p: p.z) if near else Vector((target, POLE_AT.y, top)))
    return out


def sag(a, b, n=14, droop=0.6):
    return [a.lerp(b, i / n) - Vector((0, 0, droop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def wire_curve(name, pts, mat, radius=0.012, hooks=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 3, True
    sp = cu.splines.new("NURBS" if hooks is None else "POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    if hooks is None:
        sp.use_endpoint_u, sp.order_u = True, 3
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(mat)
    if hooks:
        bpy.context.view_layer.update()
        for e in {h for h in hooks if h is not None}:
            idx = [i for i, h in enumerate(hooks) if h is e]
            hk = o.modifiers.new(f"Hook.{e.name}", "HOOK")
            hk.object = e
            hk.vertex_indices_set(idx)
            hk.matrix_inverse = e.matrix_world.inverted()
    return o


def sparks(name, at_obj, f0, f1, rate=90, speed=2.6, seed=0, size=1.0):
    """Orange spark particles from at_obj (follows it) between f0 and f1."""
    sc = bpy.context.scene
    if not bpy.data.objects.get("SparkBit"):
        bit = ball("SparkBit", 0.0022, (0, 0, -50), xray.glow("SparkGlow", (1.0, 0.62, 0.18), strength=40.0, alpha=1.0),
                   seg=6)
        bit.scale = (1, 1, 5.0)
    bit = bpy.data.objects["SparkBit"]
    em = ball(name, 0.01, (0, 0, 0), principled(name + "M", (0, 0, 0)), seg=6)
    em.parent = at_obj
    em.matrix_parent_inverse.identity()
    mod = em.modifiers.new("sparks", "PARTICLE_SYSTEM")
    ps = mod.particle_system.settings
    ps.count = max(10, int((f1 - f0) / sc.render.fps * rate))
    ps.frame_start, ps.frame_end = f0, f1
    ps.lifetime, ps.lifetime_random = 9, 0.5
    ps.normal_factor, ps.factor_random = speed, speed * 0.8
    ps.object_align_factor = (0, 0, speed * 0.6)
    ps.render_type = "OBJECT"
    ps.instance_object = bit
    ps.particle_size, ps.size_random = size, 0.5
    ps.use_rotations, ps.rotation_mode = True, "VEL"
    ps.effector_weights.gravity = 1.0
    mod.particle_system.seed = seed
    em.show_instancer_for_render = False
    for o in (em, bit):                       # blurred sparks smear into tan planks (first final, 2026-12-18)
        o.cycles.use_motion_blur = False
    return em


def ripple_disc(name, center, radius, color):
    """Flat glowing disc: concentric bands that travel outward (keyed 'phase'), brightest at the centre.
    Its 'alpha' input (keyed) fades the whole field."""
    o = cyl(name, radius, 0.002, center + Vector((0, 0, 0.012)), (0, 0, 1), principled(name + "Tmp", (0, 0, 0)), verts=96)
    m = bpy.data.materials.new(name + "Mat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    rn = nt.nodes.new("ShaderNodeMath")
    rn.operation, rn.inputs[1].default_value = "DIVIDE", radius
    nt.links.new(ln.outputs["Value"], rn.inputs[0])
    fall = nt.nodes.new("ShaderNodeMapRange")                 # 1 at the centre -> 0 at the edge, squared
    fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = 0.0, 1.0
    fall.inputs["To Min"].default_value, fall.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(rn.outputs[0], fall.inputs["Value"])
    sq = nt.nodes.new("ShaderNodeMath")
    sq.operation, sq.inputs[1].default_value = "POWER", 1.1
    nt.links.new(fall.outputs["Result"], sq.inputs[0])
    band = nt.nodes.new("ShaderNodeMath")                      # (length / 1.1 m - phase)
    band.operation, band.inputs[1].default_value = "DIVIDE", 1.1
    nt.links.new(ln.outputs["Value"], band.inputs[0])
    phase = nt.nodes.new("ShaderNodeValue")
    phase.name = phase.label = "phase"
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    nt.links.new(band.outputs[0], sub.inputs[0])
    nt.links.new(phase.outputs[0], sub.inputs[1])
    wave = nt.nodes.new("ShaderNodeMath")
    wave.operation = "FRACT"
    nt.links.new(sub.outputs[0], wave.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")                  # thin bright band + faint glow between bands
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (1, 1, 1, 1)
    el[1].position, el[1].color = 0.3, (0.07, 0.07, 0.07, 1)
    e2 = ramp.color_ramp.elements.new(0.9)
    e2.color = (0.07, 0.07, 0.07, 1)
    e3 = ramp.color_ramp.elements.new(1.0)
    e3.color = (1, 1, 1, 1)
    nt.links.new(wave.outputs[0], ramp.inputs["Fac"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(ramp.outputs["Color"], mul.inputs[0])
    nt.links.new(sq.outputs[0], mul.inputs[1])
    alpha = nt.nodes.new("ShaderNodeValue")
    alpha.name = alpha.label = "alpha"
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation, fac.use_clamp = "MULTIPLY", True
    nt.links.new(mul.outputs[0], fac.inputs[0])
    nt.links.new(alpha.outputs[0], fac.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = 2.6
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    o.data.materials.clear()
    o.data.materials.append(m)
    o.visible_shadow = False
    return o, phase.outputs[0], alpha.outputs[0]


def key_socket(sock, keys):
    for f, v in keys:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)


def ring(name, center, radius, width, mat):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = 128
    vin = [bm.verts.new((center.x + (radius - width / 2) * math.cos(2 * math.pi * i / n),
                         center.y + (radius - width / 2) * math.sin(2 * math.pi * i / n), 0.02)) for i in range(n)]
    vout = [bm.verts.new((center.x + (radius + width / 2) * math.cos(2 * math.pi * i / n),
                          center.y + (radius + width / 2) * math.sin(2 * math.pi * i / n), 0.02)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vin[i], vout[i], vout[j], vin[j]))
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    o.visible_shadow = False
    return o


def on_sidewalks(o, center, z=0.125):
    """Copies of a flat ground mark (ring, voltage field) clipped to the raised sidewalks, so it runs over them."""
    import bmesh
    bpy.context.view_layer.update()          # a fresh object has no world position yet
    out = []
    for nm, y, side in (("Near", -1.3, -1), ("Far", 7.6, 1)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        off = o.matrix_world.translation.y
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y - off, 0),
                               plane_no=(0, side, 0), clear_inner=True)
        if side < 0:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -5.9 - off, 0),
                                   plane_no=(0, -1, 0), clear_outer=True)
        me = bpy.data.meshes.new(o.name + nm)
        bm.to_mesh(me)
        bm.free()
        for m in o.data.materials:
            me.materials.append(m)
        c = bpy.data.objects.new(o.name + nm, me)
        bpy.context.scene.collection.objects.link(c)
        c.location = (o.location.x, o.location.y, o.location.z + z)
        c.visible_shadow = False
        out.append(c)
    return out


def turn_to(objs, pivot, yaw=0.0, tilt=0.0):
    """Turn upright labels (they face -Y) about `pivot` so they face another camera side."""
    bpy.context.view_layer.update()
    e = empty(objs[0].name + "Turn", pivot)
    for o in objs:
        keep(o, e)
    e.rotation_euler = (tilt, 0, yaw)
    bpy.context.view_layer.update()
    return objs


def tbox(name, text, loc, size, color, back):
    """fe.text_box with the plate centred on the letters (it sits a third of a letter too high otherwise)."""
    objs = fe.text_box(name, text, loc, size, color, back)
    objs[1].location.z -= size * 0.35
    return objs


def ear_phone(name, actor, side, f, f0, f1):
    """A phone held at the ear: placed beside the head at frame f, pinned to that hand, visible f0..f1."""
    sc = bpy.context.scene
    sc.frame_set(f)
    bpy.context.view_layer.update()
    ph = phone(name)
    yaw = actor.p.root.rotation_euler.z
    sx = 1 if side == "l" else -1
    ph.rotation_euler = (math.radians(18), 0, yaw + math.radians(90))
    ph.location = actor.head_w() + Matrix.Rotation(yaw, 3, "Z") @ Vector((sx * 0.1, -0.06, 0.025))
    bpy.context.view_layer.update()
    mm.pin(ph, actor.rig, actor.p.bone(f"hand_{side}"), f)
    hide_keys([ph] + list(ph.children_recursive), [(1, True), (f0, False), (f1, True)])
    return ph


def phone(name):
    body = box(name, (-0.036, -0.0045, -0.075), (0.036, 0.0045, 0.075), principled(name + "Case", (0.06, 0.06, 0.07),
                                                                                    rough=0.35), bevel=0.008)
    scr = box(name + "Screen", (-0.032, -0.0052, -0.069), (0.032, -0.0044, 0.069),
              principled(name + "Glass", (0.05, 0.08, 0.12), rough=0.05, emit=0.6), bevel=0.004)
    keep(scr, body)
    return body


# ================================================================ people helpers
def ground_z(y):
    """Road 0, raised sidewalk 0.13 (people step up over the curb)."""
    k = max(0.0, min(1.0, (-1.0 - y) / 0.25))
    return 0.13 * k if y > -5.9 else 0.0


class SmoothPoser(people.Poser):
    """Keeps consecutive quaternion keys on the same side (no long-way-round spins between poses)."""

    def __init__(self, person):
        super().__init__(person)
        self.lastq = {}

    def _set(self, short, deg):
        b = super()._set(short, deg)
        q = b.rotation_quaternion.copy()
        if b.name in self.lastq and self.lastq[b.name].dot(q) < 0:
            q.negate()
            b.rotation_quaternion = q
        self.lastq[b.name] = q
        return b


def deg3(q):
    return tuple(math.degrees(v) for v in q.to_euler())


class Actor:
    """A roster person loaded facing -Y at its home, with a Poser; root location/yaw keyed on global frames.
    Arms are posed by a two-joint solver: arm(side, wrist) in the actor's own frame (facing -Y, left = +X)."""

    def __init__(self, key_, at, height):
        self.p = mm.place_person(key_, at, 0.0, height=height)
        self.rig = self.p.rig
        self.P = SmoothPoser(self.p)
        home = Vector((self.p.root.location.x, self.p.root.location.y, 0.0))
        w_ = lambda b: self.rig.matrix_world @ self.p.bone(b).head - home      # noqa: E731
        self.j = {sd: (w_(f"upperarm_{sd}"), w_(f"lowerarm_{sd}"), w_(f"hand_{sd}")) for sd in "lr"}
        self.headp = w_("head")
        self.z0 = self.p.root.location.z

    def arm(self, side, wrist, pole=(0, 1, -0.2)):
        """Pose dict that puts the wrist at `wrist` (metres, actor frame); the elbow points toward `pole`."""
        S, E, H = self.j[side]
        l1, l2 = (E - S).length, (H - E).length
        v = Vector(wrist) - S
        d = max(abs(l1 - l2) + 0.02, min((l1 + l2) * 0.995, v.length))
        n = v.normalized()
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        po = Vector(pole)
        po = (po - n * po.dot(n)).normalized()
        e = S + n * a + po * math.sqrt(max(0.0, l1 * l1 - a * a))
        h = S + n * d
        qu = (E - S).rotation_difference(e - S)
        qf = (H - E).rotation_difference(h - e)
        return {f"upperarm_{side}": deg3(qu), f"lowerarm_{side}": deg3(qu.inverted() @ qf)}

    def off(self, side, out, fwd, up, pole=(0, 1, -0.2)):
        """arm() with the wrist given from the shoulder in arm lengths: outward, forward, up."""
        S, E, H = self.j[side]
        L = (E - S).length + (H - E).length
        sx = 1 if side == "l" else -1
        return self.arm(side, S + Vector((sx * out, -fwd, up)) * L, pole)

    def hang(self, side, swing=0.0):
        return self.off(side, 0.14, 0.1 + 0.42 * swing, -0.95 + 0.1 * abs(swing))

    def arms_down(self):
        return {**self.hang("l"), **self.hang("r")}

    def ear(self, side):
        sx = 1 if side == "l" else -1
        return self.arm(side, self.headp + Vector((sx * 0.125, -0.11, -0.05)), pole=(sx * 0.7, -0.5, -1))

    def penguin(self, flick=0.0):
        return {**self.off("l", 0.5 + flick, -0.05, -0.8), **self.off("r", 0.5 - flick, -0.05, -0.8)}

    def put(self, f, at, yaw=None, roll=0.0, dz=0.0):
        r = self.p.root
        r.location = (at.x, at.y, self.z0 + dz + 0.012 + ground_z(at.y))
        r.keyframe_insert("location", frame=f)
        if yaw is not None:
            r.rotation_euler = (0.0, roll, yaw)
            r.keyframe_insert("rotation_euler", frame=f)

    def relaxed(self, f, head=(0, 0, 0), spine=(0, 0, 0), **kw):
        bones = dict(self.arms_down(), upperleg_l=(0, 0, 0), lowerleg_l=(0, 0, 0), upperleg_r=(0, 0, 0),
                     lowerleg_r=(0, 0, 0), head=head, spine_02=spine)
        bones.update(kw)
        self.P.pose(f, **bones)

    def walk(self, f0, f1, a, b, step=8, swing=24, **upper):
        """Stride from a to b (feet on the ground), arms swinging unless given in `upper`."""
        d = Vector(b) - Vector(a)
        yaw = yaw_to(d)
        n = max(2, round((f1 - f0) / step))
        for i in range(n + 1):
            f = f0 + round((f1 - f0) * i / n)
            sw = 0 if i in (0, n) else (swing if i % 2 else -swing)
            self.put(f, Vector(a).lerp(Vector(b), i / n), yaw, dz=0.0 if sw == 0 else -0.012)
            bones = dict(upperleg_l=(-sw, 0, 0), upperleg_r=(sw, 0, 0),
                         lowerleg_l=(max(0, sw) * 0.9, 0, 0), lowerleg_r=(max(0, -sw) * 0.9, 0, 0))
            if not upper:
                k = sw / max(1, swing)                       # each arm swings against its own leg
                bones.update(**self.hang("l", -0.7 * k), **self.hang("r", 0.7 * k))
            else:
                bones.update(upper)
            self.P.pose(f, **bones)
        return yaw

    def shuffle(self, f0, f1, a, b, step=6, penguin=False, yaw=None):
        """Tiny steps, feet together and on the ground (the safety shuffle); penguin = arms out + waddle roll."""
        d = Vector(b) - Vector(a)
        yaw = yaw if yaw is not None else yaw_to(d)
        n = max(2, round((f1 - f0) / step))
        for i in range(n + 1):
            f = f0 + round((f1 - f0) * i / n)
            s_ = 0 if i in (0, n) else (5 if i % 2 else -5)
            roll = math.radians(7 * (1 if i % 2 else -1)) if penguin and 0 < i < n else 0.0
            self.put(f, Vector(a).lerp(Vector(b), i / n), yaw, roll=roll)
            bones = dict(upperleg_l=(-s_, 0, 0), upperleg_r=(s_, 0, 0), lowerleg_l=(abs(s_), 0, 0),
                         lowerleg_r=(abs(s_), 0, 0))
            if penguin:
                bones.update(**self.penguin(0.07 if i % 2 else -0.07), head=(-4, 0, 0))
            self.P.pose(f, **bones)

    def head_w(self, f=None):
        if f is not None:
            bpy.context.scene.frame_set(f)
        return self.rig.matrix_world @ self.p.bone("head").head

    def bone_w(self, short, f=None, tail=False):
        if f is not None:
            bpy.context.scene.frame_set(f)
        b = self.p.bone(short)
        return self.rig.matrix_world @ (b.tail if tail else b.head)


def ghost_mat():
    return xray.glow("GhostBlue", (0.45, 0.8, 1.0), strength=1.6, alpha=0.38)


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    roster = w.script.get("roster", {"male": "mike", "female": "claudia"})

    wet_street(sc)

    # ------------------------------------------------ pole, wires
    pole, pole_meshes = import_scaled(("models", "utility_pole", "scene.glb"), "Pole", POLE_H, POLE_AT, rot_deg=0.0)
    att = pole_attach(pole_meshes)
    print(f"[power_line] insulators {[tuple(round(v, 2) for v in a) for a in att]}", flush=True)
    wire_m = principled("WireJacket", (0.03, 0.03, 0.035), rough=0.35)
    # intact wires along the street (to poles out of frame, 40 m each way)
    for i, a in enumerate(att[1:], 1):
        for sgn in (-1, 1):
            far = Vector((a.x + sgn * 40.0, a.y, a.z - 0.3))
            if i == 2 and sgn < 0:
                continue                                    # this span is the one that drops on the car (below)
            wire_curve(f"Wire{i}{'L' if sgn < 0 else 'R'}", sag(a, far, droop=1.1), wire_m)
    # the snapped wire: down from the left insulator, across the road to W_END; the tip twitches (hook)
    A = att[0]
    tip = empty("WireTip", W_END + Vector((0, 0, 0.03)))
    pts = [A, A + Vector((0.25, -0.35, -2.6)), Vector((A.x + 0.5, A.y - 1.0, 3.2)), Vector((A.x + 0.7, A.y - 1.6, 0.9)),
           Vector((A.x + 0.9, A.y - 2.3, 0.04)), Vector((A.x + 1.6, 5.2, 0.03)), Vector((-0.9, 3.1, 0.03)),
           Vector((-0.2, 1.9, 0.03)), W_END + Vector((0, 0, 0.03))]
    hooks = [None] * (len(pts) - 2) + [tip, tip]
    hooks[-2] = None
    snapped = wire_curve("SnappedWire", pts, wire_m, radius=0.014, hooks=hooks)
    snapped.data.splines[0].type = "POLY"
    # the bare copper end
    copper = principled("Copper", (0.85, 0.45, 0.25), metal=1.0, rough=0.3)
    cu_end = cyl("WireCopper", 0.012, 0.05, W_END + Vector((0.02, -0.03, 0.03)), (0.5, -0.8, 0.0), copper, verts=12)
    keep(cu_end, tip)
    glow_end = ball("WireTipGlow", 0.011, W_END + Vector((0.03, -0.05, 0.035)),
                    xray.glow("TipGlow", (1.0, 0.7, 0.3), strength=60.0, alpha=1.0), seg=12)
    keep(glow_end, tip)

    # spark windows: the hook (shots 1-2), back on after the auto switch (shot 8)
    f_dang = W("danger", 2)
    f_them = W("themselves", 8)
    sparks("SparksA", tip, 1, f_dang + 10, rate=200, seed=1)
    sparks("SparksB", tip, f_them, s[8][1] + 6, rate=200, seed=2)
    show([glow_end], 1, f_dang + 10)
    hide_keys([glow_end], [(1, False), (f_dang + 10, True), (f_them, False), (s[8][1] + 6, True)])
    rnd = random.Random(3)
    tip_keys = []
    for f0, f1 in ((1, f_dang + 10), (f_them, s[8][1] + 6)):
        for f in range(f0, f1, 3):
            tip_keys.append((f, tuple(W_END + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05),
                                                       0.03 + rnd.uniform(0.0, 0.07))))))
        tip_keys.append((f1 + 2, tuple(W_END + Vector((0, 0, 0.03)))))
    tip_keys.sort()
    anim.keys(tip, "location", tip_keys)

    # jagged electric arcs from the tip to the road, two at a time, plus their flickering light
    arc_m = xray.glow("ArcBlue", (0.55, 0.78, 1.0), strength=45.0, alpha=1.0)
    arcs = []
    for i in range(7):
        a_ = rnd.uniform(0, 2 * math.pi)
        end = Vector((math.cos(a_), math.sin(a_), 0)) * rnd.uniform(0.07, 0.17) + Vector((0, 0, -0.045))
        ap = [end * (k / 7) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 1))) * (0.016 if 0 < k < 7 else 0)
              for k in range(8)]
        arc = sr.tube(f"Arc{i}", [W_END + Vector((0.03, -0.05, 0.06)) + q for q in ap], 0.0015, arc_m)
        keep(arc, tip)
        arcs.append(arc)
    ld = bpy.data.lights.new("ArcLight", "POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (0.6, 0.8, 1.0), 0.03, 0.0
    lo_ = bpy.data.objects.new("ArcLight", ld)
    sc.collection.objects.link(lo_)
    lo_.location = W_END + Vector((0.03, -0.05, 0.16))
    ld.keyframe_insert("energy", frame=1)
    hidden = {a: [(1, True)] for a in range(7)}
    for f0, f1 in ((1, f_dang + 10), (f_them, s[8][1] + 6)):
        if f0 > 1:                              # stay dark until the wire is back on (no slow fade-up)
            ld.energy = 0.0
            ld.keyframe_insert("energy", frame=f0 - 1)
        for f in range(f0, f1, 2):
            on = rnd.sample(range(7), 2)
            for a in range(7):
                hidden[a].append((f, a not in on))
            ld.energy = rnd.uniform(3, 16)
            ld.keyframe_insert("energy", frame=f)
        for a in range(7):
            hidden[a].append((f1, True))
        ld.energy = 0.0
        ld.keyframe_insert("energy", frame=f1)
    for a, arc in enumerate(arcs):
        ks = dict(hidden[a])
        hide_keys([arc], sorted(ks.items()))

    # the auto switch (recloser) on the pole below the crossarm, its lever flips on "switch"
    box_at = Vector((POLE_AT.x, POLE_AT.y - 0.22, A.z - 1.9))
    grey = principled("Recloser", (0.13, 0.15, 0.16), rough=0.5, metal=0.4)
    rbox = box("Recloser", box_at - Vector((0.17, 0.12, 0.22)), box_at + Vector((0.17, 0.12, 0.22)), grey, bevel=0.03)
    seam = principled("RecloserSeam", (0.04, 0.045, 0.05), rough=0.6)
    for k in range(5):                          # cooling ribs on both sides, a door with hinges and a warning plate
        for sx in (-1, 1):
            box(f"Rib{k}{sx}", box_at + Vector((sx * 0.185 - 0.02, -0.1 + k * 0.045, -0.18)),
                box_at + Vector((sx * 0.185 + 0.02, -0.085 + k * 0.045, 0.18)), grey, bevel=0.004)
    box("RecloserDoor", box_at + Vector((-0.13, -0.128, -0.18)), box_at + Vector((0.13, -0.118, 0.18)), seam, bevel=0.006)
    box("RecloserDoorIn", box_at + Vector((-0.12, -0.133, -0.17)), box_at + Vector((0.12, -0.12, 0.17)), grey, bevel=0.006)
    box("RecloserPlate", box_at + Vector((-0.1, -0.137, -0.14)), box_at + Vector((0.0, -0.13, -0.05)),
        principled("WarnPlate", YELLOW, rough=0.4), bevel=0.003)
    lever = box("RecloserLever", (-0.015, -0.02, -0.16), (0.015, 0.02, 0.0), principled("Lever", YELLOW, rough=0.4))
    lever.location = box_at + Vector((0.12, -0.14, 0.1))
    f_sw = W("switch", 8)
    anim.keys(lever, "rotation_euler", [(f_sw - 2, (0, 0, 0)), (f_sw + 2, (0, math.radians(150), 0))])
    lab_sw = tbox("LabSwitch", "AUTO SWITCH", box_at + Vector((0, -0.35, 0.5)), 0.12, (0.05, 0.08, 0.25),
                         principled("SwitchPlate", YELLOW, rough=0.5, emit=0.5))
    sr.pop_in(lab_sw, f_sw - 6, s[8][1] + 2)
    # "Z z" over the napping wire
    zs = []
    for k, (dx, dz, sz) in enumerate(((0.0, 0.17, 0.1), (0.08, 0.29, 0.075), (0.14, 0.39, 0.055))):
        z_ = sr.label(f"Zzz{k}", "Z", W_END + Vector((0.15 + dx, -0.1, dz)), size=sz, color=(1, 1, 1), strength=1.5)
        zs.append(z_)
    f_nap = W("dead", 8) + 8
    sr.pop_in(zs, f_nap - 2, s[8][1] + 4)

    # ------------------------------------------------ voltage rings (x-ray ground)
    disc, phase, alpha = ripple_disc("VoltageField", W_END, R35, MAGENTA)
    on_sidewalks(disc, W_END)
    f_ground = W("ground", 2)
    f_rings = s[3][0]
    f_freeze = W("step", 5)
    key_socket(phase, [(1, 0.0), (f_freeze, (f_freeze - 1) / 14.0)])        # bands move out ~1.7 m/s, then hold
    key_socket(phase, [(s[9][0], (f_freeze - 1) / 14.0), (total, (f_freeze - 1) / 14.0 + (total - s[9][0]) / 14.0)])
    key_socket(alpha, [(1, 0.0), (f_ground - 2, 0.0), (f_ground + 10, 0.35), (f_rings - 4, 0.35), (f_rings + 6, 1.0),
                       (s[10][1] - 6, 1.0), (s[10][1] + 6, 0.0), (s[14][0] - 6, 0.0), (s[14][0] + 8, 0.55)])
    y_m = xray.glow("Ring35", YELLOW, strength=6.0, alpha=0.95)
    ring35 = ring("Ring35", W_END, R35, 0.14, y_m)
    rings35 = [ring35] + on_sidewalks(ring35, W_END)
    p35 = Vector((0.6, -8.6, 1.0))
    lab35 = tbox("Lab35", "35 FT", p35, 1.5, (0.05, 0.08, 0.25),
                        principled("Lab35Plate", YELLOW, rough=0.5, emit=0.5))
    turn_to(lab35, p35, tilt=math.radians(-52))
    f_35 = W("feet", 4)
    sr.pop_in(rings35, f_35 - 2, s[4][1] + 4)
    sr.pop_in(lab35, f_35, s[4][1] + 4)
    hide_keys(rings35, [(1, True), (f_35 - 2, False), (s[4][1] + 4, True), (s[14][0], False)])

    # duck in the puddle: bobs, gets zapped on "bites", scoots off
    duck, duck_m = import_scaled(("models", "rubber_duck", "scene.glb"), "Duck", 0.13, PUDDLE + Vector((0, 0, 0.004)),
                                 rot_deg=200)
    f_bite = W("bites", 4)
    dk = []
    for f in range(1, f_bite, 6):
        dk.append((f, (PUDDLE.x + 0.15 * math.sin(f * 0.05), PUDDLE.y, 0.004 + 0.006 * math.sin(f * 0.4))))
    dk += [(f_bite, (PUDDLE.x, PUDDLE.y, 0.004)), (f_bite + 4, (PUDDLE.x, PUDDLE.y, 0.32)),
           (f_bite + 9, (PUDDLE.x + 0.6, PUDDLE.y + 0.2, 0.004)), (f_bite + 22, (PUDDLE.x + 5.0, PUDDLE.y + 1.3, 0.004))]
    anim.keys(duck, "location", [(f, tuple(Vector(v) - PUDDLE + duck.location)) if False else (f, v) for f, v in dk])
    anim.keys(duck, "rotation_euler", [(f_bite, (0, 0, math.radians(200))), (f_bite + 4, (math.radians(25), 0, math.radians(260))),
                                       (f_bite + 9, (0, 0, math.radians(290)))])
    zap_e = empty("DuckZap", PUDDLE + Vector((0, 0, 0.05)))
    sparks("SparksDuck", zap_e, f_bite - 1, f_bite + 4, rate=420, speed=1.6, seed=5, size=1.8)

    # ------------------------------------------------ the car (and the wire that drops on it)
    car, car_meshes = import_scaled(("models", "ace_11_car", "scene.gltf"), "Car", 1.45, CAR_AT, rot_deg=180)
    for m in {sl.material for o in car_meshes for sl in o.material_slots if sl.material}:
        if "Transperent" in m.name:             # the model's glass is 80 % black: make the windows see-through
            b = m.node_tree.nodes["Principled BSDF"]
            for l in list(b.inputs["Alpha"].links):
                m.node_tree.links.remove(l)
            b.inputs["Alpha"].default_value = 0.16
    cabin = bpy.data.lights.new("Cabin", "AREA")
    cabin.energy, cabin.size = 9.0, 0.5
    cab_o = bpy.data.objects.new("Cabin", cabin)
    sc.collection.objects.link(cab_o)
    cab_o.location = CAR_AT + Vector((-0.55, -0.35, 1.36))
    # second span: from the right insulator toward -X, drops onto the car roof on "falls" (shot 11)
    B = att[2]
    f_fall = W("falls", 11)
    roof = CAR_AT + Vector((0.2, -0.05, 1.47))
    beyond = CAR_AT + Vector((-2.6, -1.4, 0.03))
    h1, h2, h3 = empty("DropA", Vector()), empty("DropB", Vector()), empty("DropC", Vector())
    up1, up2, up3 = (B.lerp(Vector((B.x - 40, B.y, B.z)), t) - Vector((0, 0, 1.1 * 4 * t * (1 - t))) for t in (0.08, 0.16, 0.26))
    dn1 = B.lerp(roof, 0.55) - Vector((0, 0, 1.2))
    for e, a_, b_ in ((h1, up1, dn1), (h2, up2, roof), (h3, up3, beyond)):
        anim.keys(e, "location", [(1, tuple(a_)), (f_fall - 6, tuple(a_)), (f_fall + 4, tuple(b_ + Vector((0, 0, -0.04)))),
                                  (f_fall + 7, tuple(b_ + Vector((0, 0, 0.03)))), (f_fall + 10, tuple(b_))])
    far = Vector((B.x - 40, B.y, B.z - 0.3))
    pts2 = [B, up1, up2, up3, far]
    sc.frame_set(1)                              # bind the hooks with the wire still up (else it never falls)
    drop = wire_curve("DropWire", pts2, wire_m, radius=0.013, hooks=[None, h1, h2, h3, None])
    # after the fall the far end lies on the road beyond the car (the span broke at the next pole)
    far_e = empty("DropFar", far)
    anim.keys(far_e, "location", [(f_fall - 6, tuple(far)), (f_fall + 10, tuple(beyond + Vector((-6.0, 0.6, 0))))])
    sc.frame_set(1)
    bpy.context.view_layer.update()
    hk = drop.modifiers.new("Hook.DropFar", "HOOK")
    hk.object = far_e
    hk.vertex_indices_set([4])
    hk.matrix_inverse = far_e.matrix_world.inverted()
    roof_e = empty("RoofSpark", roof)
    sparks("SparksRoof", roof_e, f_fall + 3, f_fall + 30, rate=260, seed=7, size=2.6)
    gnd_e = empty("GroundSpark", beyond)
    sparks("SparksBeyond", gnd_e, f_fall + 4, s[12][1], rate=90, seed=8, size=2.2)

    # ------------------------------------------------ people
    mike = Actor(roster["male"], M0, 1.8)
    gp.chest_print(mike.p, "@WhyInsideFilms", size=0.019)      # fits between the hoodie zips
    cla = Actor(roster["female"], K0, 1.68)
    f2 = s[2][0]
    yaw_mw = yaw_to(W_END - M0)
    # Mike: shot 1-2 walking up with the phone out (filming the sparks), stops at M1
    ph_m = phone("MikePhone")
    upper_film = dict(**mike.off("r", -0.22, 0.66, 0.04, pole=(-0.5, 0.2, -1)), **mike.hang("l"), head=(10, 0, 0))
    mike.put(1, M0, yaw_mw)
    mike.P.pose(1, **upper_film, upperleg_l=(0, 0, 0), upperleg_r=(0, 0, 0), lowerleg_l=(0, 0, 0), lowerleg_r=(0, 0, 0),
                spine_02=(4, 0, 0))
    f_stop = W("live", 2) - 2
    mike.walk(f2 - 18, f_stop, M0, M1, **upper_film)
    mike.P.pose(f_stop + 6, head=(26, 0, 0), spine_02=(8, 0, 0))                   # looks down at the ground
    # phone in his right hand
    sc.frame_set(f2)
    bpy.context.view_layer.update()
    hr = mike.p.bone("hand_r")
    ph_m.location = mike.rig.matrix_world @ hr.tail
    mm.pin(ph_m, mike.rig, hr, f2)
    # shot 5: the big stride toward the wire, freezes there through shots 6-8
    f5 = s[5][0]
    yaw_s = yaw_to(W_END - M1)
    mike.relaxed(f5 - 4, head=(20, 0, 0), spine=(4, 0, 0))
    mike.put(f5 - 4, M1, yaw_s)
    mike.put(f_freeze + 8, M2, yaw_s, dz=-0.06)
    stride = dict(upperleg_l=(-34, 0, 0), lowerleg_l=(12, 0, 0), upperleg_r=(24, 0, 0), lowerleg_r=(28, 0, 0),
                  **mike.off("l", 0.3, -0.42, -0.78), **mike.off("r", 0.2, 0.55, -0.68))
    mike.P.pose(f_freeze + 8, **stride, head=(14, 0, 0))
    f_cur = W("Current", 6)
    mike.P.pose(f_cur + 2, **stride, head=(4, 0, 0))                                  # eyes up: uh-oh
    mike.P.pose(s[8][1], **stride, head=(10, 0, 0))
    mike.put(s[8][1], M2, yaw_s, dz=-0.06)
    hide_keys([ph_m] + list(ph_m.children_recursive), [(1, False), (f5 - 4, True)])
    # shot 9: feet together, shuffle away (camera on the feet), shot 10: penguin waddle to M3
    f9 = s[9][0]
    mike.relaxed(f9, head=(24, 0, 0), spine=(4, 0, 0))
    mike.put(f9, M2, yaw_s)
    yaw_away = yaw_to(M3 - M2)
    mike.shuffle(f9 + 2, s[9][1], M2, M2.lerp(M3, 0.35), step=6, yaw=yaw_away)
    mike.shuffle(s[10][0], s[10][1] + 6, M2.lerp(M3, 0.35), M3, step=6, penguin=True, yaw=yaw_away)
    # shot 13: calls the power company (phone at the ear), shuffling on; shot 14: still penguin-shuffling
    f13 = s[13][0]
    ear = mike.ear("r")
    mike.shuffle(f13 - 10, s[13][1], M3, M4, step=7, yaw=yaw_away)
    mike.P.pose(f13 - 8, **ear, head=(6, 0, 0))
    mike.P.pose(s[13][1], **ear, head=(6, 0, 0))
    ear_phone("MikeCall", mike, "r", f13 + 4, f13 - 8, s[14][0] - 2)
    mike.shuffle(s[14][0], total, M4, M5, step=6, penguin=True, yaw=yaw_away)

    # Claudia: shot 2 stops on the sidewalk and puts a hand out ("don't"); shot 7 squints at the wire;
    # shot 10 films Mike's penguin walk; whip into shot 11: she sits in the car, on the phone
    yaw_k = yaw_to(W_END - K0)
    cla.put(1, K0 + Vector((-1.2, -0.4, 0)), yaw_to(Vector((1.0, 0.3, 0))))
    cla.relaxed(1)
    cla.walk(1, f_ground - 4, K0 + Vector((-1.2, -0.4, 0)), K0)
    cla.put(f_ground + 2, K0, yaw_k)
    stop_l = cla.off("l", 0.05, 0.9, 0.12)
    cla.P.pose(f_ground + 4, **stop_l, head=(8, 0, 0))
    cla.P.pose(s[2][1], **stop_l, head=(8, 0, 0))
    cla.relaxed(s[3][0] + 6, head=(10, 0, 0))
    f7 = s[7][0]
    cla.relaxed(f7, head=(14, 0, 0), spine=(4, 0, 0))
    cla.relaxed(W("buzzing", 7) - 2, head=(22, 0, 0), spine=(16, 0, 0))                # leans in, squinting
    cla.relaxed(s[7][1] + 4, head=(12, 0, 0), spine=(4, 0, 0))
    ph_k = phone("ClaudiaPhone")
    f10 = s[10][0]
    yaw_km = yaw_to(M3 - K0)
    film_k = cla.off("r", -0.22, 0.66, 0.08, pole=(-0.5, 0.2, -1))
    cla.put(f10 - 6, K0, yaw_km)
    cla.P.pose(f10 - 4, **film_k, head=(4, 0, 0))
    cla.P.pose(s[10][1], **film_k, head=(4, 0, 0))
    sc.frame_set(f10 + 2)
    bpy.context.view_layer.update()
    hrk = cla.p.bone("hand_r")
    ph_k.location = cla.rig.matrix_world @ hrk.tail
    mm.pin(ph_k, cla.rig, hrk, f10 + 2)
    # in the car (driver seat, facing -X): seated legs, phone at her ear
    f11 = s[11][0]
    seat = CAR_AT + Vector((0.16, -0.35, 0.0))
    yaw_car = math.radians(-90)                                  # faces -X
    cla.put(f11 - 5, K0, yaw_km)
    seat_dz = -0.42
    cla.put(f11 - 4, seat, yaw_car, dz=seat_dz)
    wheel = Matrix.Rotation(-yaw_car, 3, "Z") @ (CAR_AT + Vector((-0.36, -0.48, 1.0)) - seat) - Vector((0, 0, seat_dz))
    sit = dict(upperleg_l=(-84, 0, 0), upperleg_r=(-84, 0, 0), lowerleg_l=(48, 0, 0), lowerleg_r=(48, 0, 0),
               **cla.ear("l"), **cla.arm("r", Vector((-wheel.x, wheel.y, wheel.z)), pole=(-0.5, 0.2, -1)))
    cla.P.pose(f11 - 4, **sit, head=(0, 0, 0), spine_02=(0, 0, 0))
    cla.P.pose(f_fall + 2, **sit, head=(-6, 0, 18), spine_02=(-4, 0, 0))              # flinch at the bang
    cla.P.pose(f_fall + 14, **sit, head=(4, 0, -6), spine_02=(0, 0, 0))               # calm, on the call
    cla.P.pose(total, **sit, head=(4, 0, -6), spine_02=(0, 0, 0))

    hide_keys([ph_k] + list(ph_k.children_recursive), [(1, True), (f10 - 8, False), (f11 - 4, True)])
    ear_phone("ClaudiaCall", cla, "l", f_fall + 14, f11 - 4, total + 1)

    # ghost Claudia (shot 12): door, hop out with feet together, land, shuffle off
    ghost = Actor(roster["female"], CAR_AT + Vector((0.3, -1.35, 0)), 1.68)
    gm = ghost_mat()
    for m in ghost.p.meshes:
        m.data.materials.clear() if False else None
        for i in range(len(m.material_slots)):
            m.material_slots[i].material = gm
        m.visible_shadow = False
    f12 = s[12][0]
    g0 = CAR_AT + Vector((0.3, -1.25, 0))
    g1 = g0 + Vector((0, -0.75, 0))
    f_jump, f_tog = W("jump", 12), W("together", 12)
    ghost.put(f12, g0, 0.0)
    ghost.relaxed(f12, **ghost.penguin())
    crouch = dict(upperleg_l=(-40, 0, 0), upperleg_r=(-40, 0, 0), lowerleg_l=(70, 0, 0), lowerleg_r=(70, 0, 0),
                  spine_02=(14, 0, 0))
    ghost.P.pose(f_jump - 4, **crouch)
    ghost.put(f_jump - 4, g0, 0.0, dz=-0.18)
    ghost.put(f_jump + 3, g0.lerp(g1, 0.5), 0.0, dz=0.28)
    ghost.P.pose(f_jump + 3, upperleg_l=(-10, 0, 0), upperleg_r=(-10, 0, 0), lowerleg_l=(20, 0, 0), lowerleg_r=(20, 0, 0),
                 spine_02=(0, 0, 0))
    ghost.put(f_jump + 9, g1, 0.0, dz=-0.12)
    ghost.P.pose(f_jump + 9, **crouch)
    ghost.put(f_jump + 14, g1, 0.0)
    ghost.relaxed(f_jump + 14, **ghost.penguin())
    ghost.shuffle(f_jump + 16, s[12][1], g1, g1 + Vector((0.4, -1.3, 0)), step=6)
    ghost_objs = ghost.p.meshes
    show(ghost_objs, f12 - 2, s[12][1] + 2)
    lab_fire = tbox("LabFire", "ONLY FOR FIRE", g0 + Vector((0.1, -0.4, 2.2)), 0.17, (1, 1, 1),
                           principled("FirePlate", (0.95, 0.35, 0.05), rough=0.5, emit=0.5))
    lab_feet = tbox("LabFeet", "FEET TOGETHER", g1 + Vector((0.2, -0.3, 2.35)), 0.17, (0.05, 0.08, 0.25),
                           principled("FeetPlate", YELLOW, rough=0.5, emit=0.5))
    lab_touch = tbox("LabTouch", "NEVER CAR + GROUND", g1 + Vector((0.2, -0.3, 1.93)), 0.13, (1, 1, 1),
                            principled("TouchPlate", (0.85, 0.1, 0.1), rough=0.5, emit=0.5))
    sr.pop_in(lab_fire, W("fire", 12) - 2, f_jump + 4)
    sr.pop_in(lab_feet, f_tog - 2, s[12][1] + 2)
    sr.pop_in(lab_touch, W("never", 12) - 2, s[12][1] + 2)

    # shot 5-6 labels and the current path up one leg, down the other (built on the frozen stride)
    f_ring = W("ring", 5)
    sc.frame_set(f_freeze + 10)
    bpy.context.view_layer.update()
    foot_l, foot_r = mike.bone_w("foot_l"), mike.bone_w("foot_r")
    knee_l, knee_r = mike.bone_w("lowerleg_l"), mike.bone_w("lowerleg_r")
    hip_l, hip_r = mike.bone_w("upperleg_l"), mike.bone_w("upperleg_r")
    side = Vector((-0.8, -0.72, 0.1)).normalized()
    toward_cam = side * 0.12
    arr_m = xray.glow("Arrow", YELLOW, strength=4.0, alpha=0.95)
    back_ = (foot_r - foot_l)
    back_.z = 0
    back_ = back_.normalized() * 0.3
    lab_hi = tbox("LabHigh", "HIGH", foot_l + side * 0.3 + Vector((0, 0, 0.62)), 0.085, (1, 1, 1),
                         principled("HighPlate", (0.9, 0.1, 0.45), rough=0.5, emit=0.5))
    lab_lo = tbox("LabLow", "LOW", foot_r + side * 0.35 + back_ + Vector((0, 0, 0.5)), 0.085, (1, 1, 1),
                         principled("LowPlate", (0.15, 0.35, 0.95), rough=0.5, emit=0.5))
    turn_to(lab_hi, foot_l + side * 0.3 + Vector((0, 0, 0.62)), yaw_to(side))
    turn_to(lab_lo, foot_r + side * 0.35 + back_ + Vector((0, 0, 0.5)), yaw_to(side))
    arrows = []
    for k, ft in enumerate((foot_l, foot_r)):
        arrows += sr.straight_arrow(f"FootArrow{k}", ft + side * 0.3 + (back_ if k else Vector()) + Vector((0, 0, 0.38 if k else 0.5)), ft + side * 0.16 + Vector((0, 0, 0.06)), arr_m,
                                    thick=0.02)
    sr.pop_in(lab_hi + lab_lo + arrows, f_ring - 2, s[5][1] + 4)
    cur_m = xray.glow("Current", CURRENT, strength=5.0, alpha=0.95)
    path = [foot_l + Vector((0, 0, 0.06)), knee_l, hip_l, (hip_l + hip_r) / 2 + Vector((0, 0, 0.04)), hip_r, knee_r,
            foot_r + Vector((0, 0, 0.06))]
    path = [p + toward_cam for p in path]
    path = [p + Vector((0, 0, 0)) for p in path]
    for _ in range(3):                           # round the knee and hip corners
        path = [path[0]] + [q for a_, b_ in zip(path, path[1:]) for q in (a_.lerp(b_, 0.25), a_.lerp(b_, 0.75))] + [path[-1]]
    cur = sr.tube("CurrentPath", path, 0.016, cur_m)
    cur.data.bevel_factor_mapping_start = cur.data.bevel_factor_mapping_end = "SPLINE"
    f6 = s[6][0]
    dim = sr.tube("CurrentBase", path, 0.02, xray.glow("CurrentDim", CURRENT, strength=1.6, alpha=0.3))
    show([dim], f_cur - 2, s[6][1] + 2)
    for i in range((s[6][1] - f_cur) // 20 + 1):      # three bright pulses run up one leg and down the other
        a0 = f_cur - 2 + i * 21
        for f, (b0, b1) in ((a0, (0.0, 0.0)), (a0 + 8, (0.0, 0.7)), (a0 + 16, (0.3, 1.0)), (a0 + 20, (1.0, 1.0))):
            cur.data.bevel_factor_start, cur.data.bevel_factor_end = b0, b1
            cur.data.keyframe_insert("bevel_factor_start", frame=f)
            cur.data.keyframe_insert("bevel_factor_end", frame=f)
    show([cur], f_cur - 2, s[6][1] + 2)
    sign_at = (knee_l + knee_r) / 2 + side * 0.42 + Vector((0, 0, -0.06))
    sign = tbox("LabShortcut", "SHORTCUT", sign_at, 0.07, (1, 1, 1),
                       principled("ShortcutPlate", (0.05, 0.45, 0.2), rough=0.5, emit=0.4))
    turn_to(sign, sign_at, yaw_to(side))
    f_short = W("shortcut", 6)
    sr.pop_in(sign, f_short - 2, s[6][1] + 2)

    # ------------------------------------------------ neighbours (shot 14)
    nb = []
    for i, (k_, at, h) in enumerate(((("nathan" if roster["male"] != "nathan" else "manuel"), Vector((14.2, -4.6, 0)), 1.8),
                                     (("sophia" if roster["female"] != "sophia" else "carla"), Vector((15.1, -5.1, 0)), 1.68))):
        a_ = Actor(k_, at, h)
        y_ = yaw_to(M5 - at)
        a_.put(1, at, y_)
        a_.relaxed(1)
        f14 = s[14][0]
        f_l = W("laugh", 14)
        for j, f in enumerate(range(f_l - 4, total + 1, 7)):
            a_.relaxed(f, head=(-14 if j % 2 else -4, 0, 6 * (1 if i else -1)), spine=(10 if j % 2 else 2, 0, 0),
                       **(a_.off("r", 0.0, 0.92, 0.02) if i == 0 else
                          a_.arm("r", a_.headp + Vector((-0.02, -0.15, -0.03)), pole=(-0.6, -0.2, -1))))
        hide_keys(a_.p.meshes, [(1, True), (f14 - 10, False)])
        nb.append(a_)

    # ------------------------------------------------ camera anchors
    def mike_pt(off, zv):
        return lambda f: (sc.frame_set(f), Vector((mike.p.root.location.x + off.x, mike.p.root.location.y + off.y, zv)))[1]

    def head_pt(actor, off=Vector()):
        return lambda f: (sc.frame_set(f), actor.head_w() + off)[1]

    w.anchor("wire_end", tuple(W_END + Vector((0.05, -0.05, 0.08))), 0.22)
    w.anchor("approach", tuple(M1.lerp(W_END, 0.45) + Vector((0.3, -0.4, 0.9))), 1.4)
    w.anchor("ground_glow", mike_pt(Vector((-0.4, 0.25, 0)), 0.6), 0.8)
    w.anchor("rings", tuple(W_END + Vector((0.6, -0.8, 0.3))), 3.2)
    w.anchor("rings_wide", tuple(W_END + Vector((1.5, -2.5, 0.0))), 9.0)
    w.anchor("duck", duck, 0.35)
    w.anchor("legs", tuple(((hip_l + hip_r) / 2 + (foot_l + foot_r) / 2) / 2), 0.62)
    w.anchor("sign", sign[1], 0.3)
    w.anchor("claudia_face", head_pt(cla, Vector((0, 0, 0.02))), 0.22)
    w.anchor("pole_box", tuple(box_at + Vector((0, 0, 0.15))), 0.55)
    w.anchor("feet", mike_pt(Vector(), 0.12), 0.4)
    w.anchor("mike", mike_pt(Vector(), 0.95), 0.95)
    w.anchor("car_window", tuple(seat + Vector((0.0, -0.3, 0.95))), 0.6)
    w.anchor("hop", tuple(g0.lerp(g1, 0.5) + Vector((0.2, -0.3, 0.95))), 1.25)
    w.anchor("claudia", head_pt(cla, Vector((0, 0, -0.35))), 0.75)
    w.anchor("neighbors", (14.65, -4.85, 1.3), 1.0)
    w.anchor("mike_call", mike_pt(Vector((0.4, 1.0, 0)), 1.25), 1.4)
    w.anchor("finale", (12.0, -3.9, 1.7), 3.9)
