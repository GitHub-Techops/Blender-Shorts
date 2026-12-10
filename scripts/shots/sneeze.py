"""Video 9: 'What Happens When You Sneeze' - the first single-set video (lib/world.py).

ONE scene for the whole video: the white living room, the man on the sofa, the coffee table, the TV stand with
the remote, the boy by the TV stand. Everything acts on the global timeline (w.word(...) frames). The camera is
not built here: script.json world_cam per shot -> lib/world.camera_path. The hero object that carries the
camera between subjects is the droplet cloud (anchor "cloud").

Layout (room model metres): sofa seat front x=-1.66 (the man sits at y=0.2 facing +X; his left = +Y),
coffee table x -0.57..0.11 / y -0.69..0.69 / top z 0.11, TV stand x -0.62..1.53 / y 2.21..2.46 / top z 0.61,
floor z -0.21. The boy stands at the stand's -X end facing +X (his left = +Y, towards the stand), so his
close-ups look back into the room (the open +X side of the model shows the HDRI lawn).
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from lib import anim, bio, character, common, fx, room, xray

FLOOR = room.FLOOR_Z
TABLE = (-0.57, 0.11, -0.69, 0.69, 0.11)       # x0, x1, y0, y1, top z
STAND_TOP = 0.61
REMOTE_AT = Vector((-0.40, 2.30, STAND_TOP))
CHILD_AT = Vector((-0.75, 2.05, FLOOR))
YELLOW = (1.0, 0.82, 0.18)
RED = (1.0, 0.12, 0.08)
MAGENTA = (1.0, 0.15, 0.75)
DROP_TINT = (0.75, 0.9, 1.0)
AH = {"browInnerUp": 0.7, "eyeSquintLeft": 0.6, "eyeSquintRight": 0.6, "noseSneerLeft": 0.8, "noseSneerRight": 0.8,
      "jawOpen": 0.28, "mouthUpperUpLeft": 0.4, "mouthUpperUpRight": 0.4, "eyeBlinkLeft": 0.3, "eyeBlinkRight": 0.3}
CHOO = {"browInnerUp": 0.2, "browDownLeft": 0.9, "browDownRight": 0.9, "eyeSquintLeft": 1.0, "eyeSquintRight": 1.0,
        "eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "noseSneerLeft": 1.0, "noseSneerRight": 1.0, "jawOpen": 0.12,
        "mouthUpperUpLeft": 0.2, "mouthUpperUpRight": 0.2}
REST = {k: 0.0 for k in set(AH) | set(CHOO)}


def _log(msg):
    print(f"[sneeze] {msg}", flush=True)


# ================================================================ small helpers
def mat_drop(name="Droplet"):
    """Water bead that still reads small on screen: clear, glossy, a faint cool self-glow."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*DROP_TINT, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Emission Color"].default_value = (*DROP_TINT, 1)
    b.inputs["Emission Strength"].default_value = 1.5
    return m


def mat_plastic(name, color, rough=0.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def sphere(name, r, loc, mat, seg=24, data=None):
    if data is None:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=tuple(loc), segments=seg, ring_count=seg // 2)
        o = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        o.data.materials.append(mat)
    else:
        o = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(o)
        o.location = tuple(loc)
        o.scale = (r, r, r)
    o.name = name
    return o


def bend(rig, bone, axis, degrees_by_frame):
    """Key a bone's rotation as extra turns about a WORLD axis on top of its current pose.
    degrees_by_frame = [(frame, degrees), ...]."""
    b = rig.pose.bones[bone]
    if b.rotation_mode != "QUATERNION":
        q0 = b.rotation_euler.to_quaternion()
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = q0
    q0 = b.rotation_quaternion.copy()
    bpy.context.view_layer.update()
    m = (rig.matrix_world @ b.matrix).to_quaternion()
    for f, deg in degrees_by_frame:
        qw = Matrix.Rotation(math.radians(deg), 4, Vector(axis)).to_quaternion()
        b.rotation_quaternion = (m.inverted() @ qw @ m) @ q0
        b.keyframe_insert("rotation_quaternion", frame=f)
    b.rotation_quaternion = q0


def eyes(rig):
    return (room.bone_world(rig, "eye.L") + room.bone_world(rig, "eye.R")) / 2


def face_light(look, offset, power, name):
    o = Vector(look)
    lt = common.add_area_light(tuple(o + Vector(offset)), tuple(o), power=power, size=0.5,
                               color=(1.0, 0.95, 0.9), name=name)
    lt.visible_camera = False
    return lt


def hide_keys(objs, frames_hidden):
    """Keyframe hide_render: frames_hidden = [(frame, hidden), ...] (constant between keys)."""
    for o in objs:
        for f, h in frames_hidden:
            o.hide_render = h
            o.keyframe_insert("hide_render", frame=f)
        anim.set_interpolation(o, "CONSTANT", "hide_render")


def glow_fade(mat, keys, alpha=0.9):
    """Key a glow material's strength AND its opacity: xray.glow at strength 0 would render as a black blob."""
    em = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
    mix = next(n for n in mat.node_tree.nodes if n.type == "MIX_SHADER")
    anim.socket_keys(em.inputs["Strength"], keys)
    anim.socket_keys(mix.inputs["Fac"], [(f, alpha * min(1.0, v / 0.5)) for f, v in keys])


def glow_keys(name, location, radius, color, keys, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=tuple(location), segments=32, ring_count=16)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    mat = xray.glow(name + ".mat", color, strength=keys[0][1], alpha=0.9)
    xray.assign(o, mat)
    glow_fade(mat, keys)
    if parent is not None:                          # HeadFrame: location is in its (fit-time world) space
        o.parent = parent
        o.matrix_parent_inverse.identity()
        o.location = tuple(location)
    return o


def ring_pop(name, loc, r, f, color=YELLOW, normal_z=True):
    """Yellow ring that pops out flat on a surface at frame f and fades (marks a landing / the thing named)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.12, location=tuple(loc),
                                     major_segments=48, minor_segments=8)
    o = bpy.context.active_object
    o.name = name
    mat = xray.glow(name + ".mat", color, strength=6.0, alpha=0.95)
    xray.assign(o, mat)
    anim.keys(o, "scale", [(f - 1, (0.01, 0.01, 0.01)), (f, (0.3, 0.3, 0.3)), (f + 6, (1, 1, 1)), (f + 22, (1.5, 1.5, 1.5))])
    glow_fade(mat, [(f - 1, 0.0), (f, 8.0), (f + 10, 5.0), (f + 22, 0.0)], alpha=0.95)
    return o


# ================================================================ the man
def build_man(w):
    body, rig = character.build_character("man")
    character.load_face_units(body)
    bpy.context.view_layer.update()
    head = xray_head(body, rig)                      # fitted standing at the origin, then follows the head bone
    room.seat(rig)
    bpy.context.view_layer.update()
    return body, rig, head


def xray_head(body, rig):
    """Skull + brain fitted to the man's head (standing, facing -Y), parented to his head bone through
    HeadFrame (identity at fit time, so children keep world-at-fit coordinates). Returns a dict of parts."""
    gi = body.vertex_groups["head"].index
    be = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = be.to_mesh()
    hv = [body.matrix_world @ v.co for v in me.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    be.to_mesh_clear()
    mn = Vector([min(v[i] for v in hv) for i in range(3)])
    mx = Vector([max(v[i] for v in hv) for i in range(3)])
    frame = bpy.data.objects.new("HeadFrame", None)
    bpy.context.scene.collection.objects.link(frame)

    def bounds(o):
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "skull", "scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    sk = bpy.data.objects[next(o.name for o in new if o.name.startswith("Object_3"))]
    mw = sk.matrix_world.copy()
    sk.parent = None
    sk.matrix_world = mw
    for o in new:
        if o is not sk:
            bpy.data.objects.remove(o)
    eye_z = eyes(rig).z
    crown = mx.z
    back = max(v.y for v in hv if v.z > eye_z)
    smn, smx = bounds(sk)
    sk.scale = sk.scale * (2 * (crown - eye_z) * 0.97 / (smx.z - smn.z))
    smn, smx = bounds(sk)
    hc = (mn + mx) / 2
    sk.location += Vector((hc.x - (smn.x + smx.x) / 2, back - 0.007 - smx.y, crown - 0.007 - smx.z))
    smn, smx = bounds(sk)
    from shots import fever                          # the ghost-bone material from video 7
    xray.assign(sk, fever.Head._ghost_bone())
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "brain", "scene.gltf"))
    br = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
    mw = br.matrix_world.copy()
    br.parent = None
    br.matrix_world = Euler((0, math.radians(-90), math.radians(180))).to_matrix().to_4x4() @ mw
    bmn, bmx = bounds(br)
    br.scale = br.scale * ((smx.x - smn.x) * 0.80 / (bmx.x - bmn.x))
    bmn, bmx = bounds(br)

    def p(u, v, wv):
        cx, hw = (smn.x + smx.x) / 2, (smx.x - smn.x) / 2
        return Vector((cx + u * hw, smn.y + v * (smx.y - smn.y), smn.z + wv * (smx.z - smn.z)))
    top = p(0, 0.55, 0.965)
    br.location += Vector((top.x - (bmn.x + bmx.x) / 2, top.y - (bmn.y + bmx.y) / 2, top.z - bmx.z))
    for o in (sk, br):
        mw = o.matrix_world.copy()
        o.parent = frame
        o.matrix_world = mw
    # HeadFrame follows the head bone from here on
    frame.parent = rig
    frame.parent_type = "BONE"
    frame.parent_bone = "head"
    frame.matrix_world = Matrix.Identity(4)
    return {"frame": frame, "skull": sk, "brain": br, "p": p,
            "nose": p(0, 0.04, 0.36), "stem": p(0, 0.62, 0.33), "brain_mid": p(0, 0.5, 0.78)}


def xray_swap(body, rig, head, f_on, f_off):
    """The man's skin turns to glass between f_on and f_off: a glassy copy of the body is shown, clothes, hair
    and the normal body hidden; skull and brain only show in that window."""
    xb = body.copy()
    xb.data = body.data.copy()
    xb.name = "ManXray"
    bpy.context.scene.collection.objects.link(xb)
    for m in xb.modifiers:
        if m.type == "MASK" and m.name.startswith("Delete."):
            m.show_render = False
    xb.data.materials.clear()
    xray.assign(xb, xray.xray_skin(edge_glow=1.3, opacity=0.0, blend=0.25))
    normal = [o for o in rig.children if o.type == "MESH" and o is not xb]
    hide_keys(normal, [(1, False), (f_on, True), (f_off, False)])
    hide_keys([xb, head["skull"], head["brain"]], [(1, True), (f_on, False), (f_off, True)])
    return xb


def sneeze_moves(rig, body, f_ah, f_peak, f_choo, f_back, intensity=1.0):
    """Head and chest tip back on the in-breath, snap forward on the sneeze, settle. The man faces +X, so a
    forward nod is a turn about +Y."""
    k = intensity
    for bone, a_back, a_fwd in (("spine03", -6, 10), ("neck01", -8, 12), ("head", -10, 16)):
        bend(rig, bone, (0, 1, 0), [(f_ah, 0), (f_peak, a_back * k), (f_choo - 1, a_back * k), (f_choo + 2, a_fwd * k),
                                     (f_choo + 7, a_fwd * 0.8 * k), (f_back, 0)])
    character.face_keys(body, [(f_ah, REST), (f_peak, AH), (f_choo - 1, AH), (f_choo + 1, CHOO), (f_choo + 8, CHOO),
                               (f_back, REST)])


# ================================================================ droplets
def nose_point(rig, f):
    bpy.context.scene.frame_set(f)
    e = eyes(rig)
    return e + Vector((0.085, 0, -0.05))             # he faces +X: tip of the nose / mouth


def big_drops(f_s, nose, data, n=34, seed=11):
    """Ballistic drops from the sneeze: most land on the coffee table, a few on the floor. Returns the drops
    that landed on the table [(obj, landing point, radius)]."""
    rnd = random.Random(seed)
    x0, x1, y0, y1, top = TABLE
    landed = []
    for i in range(n):
        r = rnd.uniform(0.009, 0.016)
        on_table = i < n - 6
        if on_table:
            L = Vector((rnd.uniform(x0 + 0.06, x0 + 0.5), rnd.uniform(-0.35, 0.45), top + r * 0.45))
        else:
            L = Vector((rnd.uniform(-1.3, -0.7), rnd.uniform(-0.6, 0.8), FLOOR + r * 0.45))
        S = nose + Vector((0, rnd.uniform(-0.02, 0.02), rnd.uniform(-0.03, 0.0)))
        f0 = f_s + rnd.randint(0, 2)
        T = rnd.uniform(0.30, 0.45)                   # seconds of flight
        g = Vector((0, 0, -9.81))
        v = (L - S - 0.5 * g * T * T) / T
        o = sphere(f"BigDrop.{i:02}", r, S, None, data=data)
        hide_keys([o], [(1, True), (f0, False)])
        nf = max(2, round(T * 24))
        o.keyframe_insert("scale", frame=f0)
        o.scale = (0.001, 0.001, 0.001)
        o.keyframe_insert("scale", frame=f0 - 1)
        o.scale = (r, r, r)
        for k in range(nf + 1):
            t = T * k / nf
            o.location = S + v * t + 0.5 * g * t * t
            o.keyframe_insert("location", frame=f0 + k)
        o.scale = (r * 1.25, r * 1.25, r * 0.5)        # splats into a bead
        o.keyframe_insert("scale", frame=f0 + nf + 1)
        anim.set_interpolation(o, "LINEAR", "location")
        if on_table:
            landed.append((o, L, r))
    return landed


class Cloud:
    """The droplet cloud: an empty on a slow path (camera anchor) with small glittering drops around it and a
    faint haze. Drops settle onto the remote, the stand and the floor by f_land."""

    def __init__(self, w, path_keys, radius_keys, data, f_settle, f_land, n=170, seed=5):
        self.c = bpy.data.objects.new("Cloud", None)
        bpy.context.scene.collection.objects.link(self.c)
        anim.keys(self.c, "location", [(f, tuple(p)) for f, p in path_keys])
        self.rad = bpy.data.objects.new("CloudRadius", None)   # scale.x carries the cloud radius
        bpy.context.scene.collection.objects.link(self.rad)
        anim.keys(self.rad, "scale", [(f, (r, r, r)) for f, r in radius_keys])
        f_s = path_keys[0][0]
        rnd = random.Random(seed)
        self.drops = []
        sc = bpy.context.scene
        # read the cloud centre/radius once per frame
        frames = list(range(f_s, f_land + 1, 2))
        if frames[-1] != f_land:
            frames.append(f_land)
        cr = {}
        for f in frames:
            sc.frame_set(f)
            cr[f] = (self.c.matrix_world.translation.copy(), self.rad.scale.x)
        targets = self._targets(rnd, n)
        for i in range(n):
            r = rnd.uniform(0.008, 0.014) if i >= 22 else rnd.uniform(0.002, 0.0035)
            off = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.7)))
            off = off.normalized() * (rnd.random() ** 0.5)
            spin = rnd.uniform(-0.012, 0.012)
            ph = rnd.uniform(0, 6.28)
            land, where = targets[i]
            t_land = f_settle + int((f_land - f_settle) * rnd.uniform(0.35, 1.0))
            o = sphere(f"CloudDrop.{i:03}", r, cr[f_s][0], None, data=data)
            hide_keys([o], [(1, True), (f_s, False)])
            o.scale = (0.001,) * 3
            o.keyframe_insert("scale", frame=f_s - 1)
            o.scale = (r,) * 3
            o.keyframe_insert("scale", frame=f_s + 1 + i % 3)
            for f in frames:
                c, R = cr[f]
                a = spin * (f - f_s)
                rot = Matrix.Rotation(a, 3, "Z")
                wob = Vector((math.sin(f * 0.05 + ph), math.cos(f * 0.043 + ph), math.sin(f * 0.037 + ph * 2))) * 0.03 * R
                pos = c + rot @ off * R + wob
                if f >= f_settle:
                    u = min(1.0, (f - f_settle) / max(1, t_land - f_settle))
                    u = u * u * (3 - 2 * u)
                    pos = pos.lerp(land, u)
                o.location = pos
                o.keyframe_insert("location", frame=f)
            o.scale = (r * 1.2, r * 1.2, r * 0.55)
            o.keyframe_insert("scale", frame=t_land + 2)
            self.drops.append((o, land, where, t_land, r))

    @staticmethod
    def _targets(rnd, n):
        """Landing points: 22 on the remote's top, 40 on the stand top around it, the rest on the floor."""
        out = []
        for i in range(n):
            if i < 22:
                while True:                          # keep 1.4 cm clear of the hero drop (macro shots)
                    q = Vector((rnd.uniform(-0.075, 0.075), rnd.uniform(-0.018, 0.018), 0.0195))
                    if Vector((q.x - 0.001, q.y)).length > 0.014:
                        break
                out.append((REMOTE_AT + q, "remote"))
            elif i < 62:
                p = Vector((rnd.uniform(-0.6, 0.3), rnd.uniform(2.24, 2.42), STAND_TOP + 0.004))
                out.append((p, "stand"))
            else:
                p = Vector((rnd.uniform(-1.3, 0.3), rnd.uniform(0.7, 1.95), FLOOR + 0.004))
                out.append((p, "floor"))
        return out

    def haze(self, f_s, f_fade0, f_fade1, n=9, seed=8):
        """Faint glassy puffs around the centre so the cloud reads as a volume."""
        rnd = random.Random(seed)
        mat = xray.xray_skin("CloudHaze", tint=(0.8, 0.92, 1.0), edge_glow=0.5, opacity=0.0, blend=0.12)
        mul = next(nd for nd in mat.node_tree.nodes if nd.type == "MATH" and nd.operation == "MULTIPLY")
        anim.socket_keys(mul.inputs[1], [(f_s, 0.0), (f_s + 4, 1.0), (f_fade0, 0.8), (f_fade1, 0.0)])
        for i in range(n):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
            o = bpy.context.active_object
            o.name = f"Haze.{i}"
            bpy.ops.object.shade_smooth()
            xray.assign(o, mat)
            off = Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3)))
            k = rnd.uniform(0.45, 0.7)
            o.parent = self.c
            o.location = off * 0.8
            dr = o.driver_add("scale")
            for j, d in enumerate(dr):
                var = d.driver.variables.new()
                var.name = "r"
                var.targets[0].id = self.rad
                var.targets[0].data_path = "scale[0]"
                d.driver.expression = f"r*{k:.3f}"
            # offsets scale with the radius too
            for j in range(3):
                d = o.driver_add("location", j)
                var = d.driver.variables.new()
                var.name = "r"
                var.targets[0].id = self.rad
                var.targets[0].data_path = "scale[0]"
                d.driver.expression = f"r*{off[j] * 0.8:.4f}"


# ================================================================ props
def build_remote():
    """Procedural TV remote on the stand: dark rounded body, rubbery buttons, a red power button."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(REMOTE_AT + Vector((0, 0, 0.009))))
    rm = bpy.context.active_object
    rm.name = "Remote"
    # scale the mesh itself (bpy.ops.object.transform_apply in Blender 5.2 also baked the location in here)
    rm.data.transform(Matrix.Diagonal((0.17, 0.045, 0.018, 1.0)))
    bev = rm.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.008, 4
    rm.data.materials.append(mat_plastic("RemotePlastic", (0.03, 0.03, 0.035), rough=0.3))   # dark on the white stand
    btn = mat_plastic("RemoteButton", (0.12, 0.12, 0.13), rough=0.6)
    red = mat_plastic("RemoteRed", (0.7, 0.05, 0.04), rough=0.5)
    parts = [rm]
    for i in range(5):
        for j in (-1, 0, 1):
            x = REMOTE_AT.x + 0.045 - i * 0.022
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0055, depth=0.004, vertices=64,
                                                location=(x, REMOTE_AT.y + j * 0.013, REMOTE_AT.z + 0.0185))
            b = bpy.context.active_object
            b.name = f"RemoteBtn.{i}{j + 1}"
            b.data.materials.append(btn)
            parts.append(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.004, vertices=64,
                                        location=(REMOTE_AT.x + 0.07, REMOTE_AT.y, REMOTE_AT.z + 0.0185))
    p = bpy.context.active_object
    p.name = "RemotePower"
    p.data.materials.append(red)
    parts.append(p)
    bpy.context.view_layer.update()                  # else the remote's matrix is stale and the buttons double its offset
    for o in parts[1:]:
        mw = o.matrix_world.copy()
        o.parent = rm
        o.matrix_world = mw
    return rm, parts


def outline(obj, color, keys, thickness=0.003):
    """Glowing outline around an object (inverted hull: a slightly bigger copy whose front faces are clear and
    back faces glow, so only a rim shows past the object's silhouette). keys = [(frame, strength), ...]."""
    o = obj.copy()
    o.data = obj.data.copy()
    o.name = obj.name + ".Outline"
    bpy.context.scene.collection.objects.link(o)
    o.animation_data_clear()
    o.parent = obj                                   # follows the object (the remote is picked up later)
    o.matrix_parent_inverse.identity()
    o.location, o.rotation_euler, o.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    o.data.materials.clear()
    d = o.modifiers.new("Grow", "DISPLACE")
    d.strength = thickness
    d.mid_level = 0.0
    m = bpy.data.materials.new(o.name + ".mat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    o.data.materials.append(m)
    anim.socket_keys(em.inputs["Strength"], keys)
    o.visible_shadow = False
    return o


def macro_drop(rm, f_on):
    """One hero droplet on a button with glowing virus particles inside it (seen only in the macro shots)."""
    spot = REMOTE_AT + Vector((0.001, 0.0, 0.0205))
    d = sphere("HeroDrop", 0.0048, spot, mat_drop("HeroDropMat"), seg=64)
    d.scale = (1.0, 1.0, 0.62)
    anim.keys(d, "scale", [(f_on - 1, (0.001, 0.001, 0.001)), (f_on, (1.0, 1.0, 0.62))])
    core_m = xray.glow("VirusCore", (1.0, 0.25, 0.18), strength=1.5, alpha=1.0)
    spike_m = xray.glow("VirusSpike", RED, strength=3.0, alpha=1.0)
    rnd = random.Random(4)
    viruses = []
    for i in range(6):
        v = bio.virus(f"Virus.{i}", diameter=0.0015, spikes=40)
        v.data.materials.clear()
        v.data.materials.append(core_m)
        for ch in v.children:
            ch.data.materials.clear()
            ch.data.materials.append(spike_m)
        a = i * 2 * math.pi / 6 + rnd.uniform(-0.3, 0.3)
        base = spot + Vector((math.cos(a) * 0.0019, math.sin(a) * 0.0019, rnd.uniform(0.0009, 0.0016)))   # upper half: the lower half is inside the button
        c0 = base - Vector((0, 0, 0.00055))
        ks = []
        for f in range(f_on, f_on + 400, 12):
            wob = Vector((0.0004 * math.sin(f * 0.07 + i), 0.0004 * math.cos(f * 0.06 + i * 2),
                          0.0002 * math.sin(f * 0.05 + i)))
            ks.append((f, tuple(c0 + wob)))
        anim.keys(v, "location", ks)
        anim.keys(v, "rotation_euler", [(f_on, (0, 0, 0)), (f_on + 400, (1.5 + i, 2.0, 0.7 * i))])
        hide_keys([v] + list(v.children), [(1, True), (f_on, False)])
        viruses.append(v)
    return d, viruses, (core_m, spike_m)


# ================================================================ the boy
def build_child(w, f_reach, f_grab, f_lift, f_rub0, f_rub1, remote):
    """The boy faces +X (his left = +Y, the stand side): the LEFT hand takes the remote, the RIGHT hand rubs
    his right eye (the side the camera sees)."""
    body, rig = character.build_character("child")
    character.load_face_units(body)
    character.arms_down(rig)
    rig.location = CHILD_AT
    rig.rotation_euler = (0, 0, math.radians(90))      # faces +X
    bpy.context.view_layer.update()
    sh_g = room.bone_world(rig, "upperarm01.L").copy()
    sh_r = room.bone_world(rig, "upperarm01.R").copy()
    rest_g = room.bone_world(rig, "lowerarm02.L", tail=True).copy()
    grab = REMOTE_AT + Vector((-0.03, 0.0, 0.05))
    hold = sh_g + Vector((0.2, -0.06, -0.36))        # low: a raised arm pulls the sleeve off the shoulder
    tg = character.arm_ik(rig, "L", rest_g, pole=sh_g + Vector((-0.3, 0.5, -0.4)), pole_angle=90)
    ik_g = rig.pose.bones["lowerarm02.L"].constraints[-1]
    anim.keys(tg, "location", [(f_reach, tuple(rest_g)), (f_grab, tuple(grab)), (f_grab + 4, tuple(grab)),
                               (f_lift, tuple(hold))])
    for f, v in ((1, 0.0), (f_reach, 0.0), (f_reach + 4, 1.0)):
        ik_g.influence = v
        ik_g.keyframe_insert("influence", frame=f)
    character.curl_fingers(rig, "L", 10, frame=f_grab - 2)
    character.curl_fingers(rig, "L", 55, frame=f_grab + 2)
    e_r = room.bone_world(rig, "eye.R").copy()
    rub = e_r + Vector((0.05, -0.012, 0.0))
    rest_r = room.bone_world(rig, "lowerarm02.R", tail=True).copy()
    tr = character.arm_ik(rig, "R", rest_r, pole=sh_r + Vector((-0.1, -0.5, -0.5)), pole_angle=90)
    ik_r = rig.pose.bones["lowerarm02.R"].constraints[-1]
    ks = [(f_rub0 - 8, tuple(rest_r)), (f_rub0, tuple(rub))]
    for f in range(f_rub0 + 2, f_rub1, 3):
        ks.append((f, tuple(rub + Vector((0, 0.008 * math.sin(f * 1.1), 0.007 * math.cos(f * 1.1))))))
    ks += [(f_rub1, tuple(rub)), (f_rub1 + 16, tuple(rub + Vector((0.06, -0.02, -0.08))))]
    anim.keys(tr, "location", ks)
    for f, v in ((1, 0.0), (f_rub0 - 9, 0.0), (f_rub0 - 4, 1.0)):
        ik_r.influence = v
        ik_r.keyframe_insert("influence", frame=f)
    character.curl_fingers(rig, "R", 35, frame=f_rub0)
    character.face_keys(body, [(1, {"eyeSquintRight": 0.0, "eyeBlinkRight": 0.0, "browDownRight": 0.0}),
                               (f_rub0, {"eyeSquintRight": 0.8, "eyeBlinkRight": 0.9, "browDownRight": 0.5}),
                               (f_rub1 + 10, {"eyeSquintRight": 0.25, "eyeBlinkRight": 0.15, "browDownRight": 0.2})])
    # the remote follows his left hand from the grab on (baked; a Child Of switch would jump)
    sc = bpy.context.scene
    sc.frame_set(f_grab)
    hand0 = room.bone_world(rig, "wrist.L")
    rm_rest = REMOTE_AT + Vector((0, 0, 0.009))     # explicit: the object's location was not reliable here
    remote.location = rm_rest
    rel = rm_rest - hand0
    remote.keyframe_insert("location", frame=f_grab)
    for f in range(f_grab + 1, w.total + 1, 2):
        sc.frame_set(f)
        remote.location = room.bone_world(rig, "wrist.L") + rel * min(1.0, 1.0 - 0.4 * (f - f_grab) / 8)
        remote.keyframe_insert("location", frame=f)
    remote.location = rm_rest
    return body, rig


# ================================================================ world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    room.import_room()
    room.daylight()
    vs = sc.view_settings
    try:
        vs.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    vs.exposure = -0.6

    # ---- times (global frames, from the aligned voice)
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    F_S = w.word("up", shot=2) + 1                    # the sneeze lands right on the first word after "sneeze"
    F_AH = s[1][0]
    x_on, x_off = s[3][0] - 3, s[5][0] - 2           # x-ray window (inside the whips)
    F_SETTLE = s[7][0] - 12
    F_LAND = w.word("remote", shot=7) + 6
    F_E = w.word("sneeze", shot=13)
    _log(f"sneeze {F_S}, x-ray {x_on}-{x_off}, settle {F_SETTLE}-{F_LAND}, elbow sneeze {F_E}")

    # ---- the man
    body, rig, head = build_man(w)
    sneeze_moves(rig, body, F_AH, F_S - 6, F_S, F_S + 30)
    eye_c = eyes(rig).copy()
    face_light(eye_c, (0.9, -0.55, 0.35), 25, "ManFaceKey")
    xray_swap(body, rig, head, x_on, x_off)
    hf = head["frame"]
    glow_keys("NoseGlow", head["nose"], 0.02, MAGENTA,
              [(1, 0.0), (x_on, 0.0), (w.word("tickle", shot=3), 0.0), (w.word("tickle", shot=3) + 6, 9.0),
               (s[4][1], 5.0), (x_off, 0.0)], parent=hf)
    glow_keys("StemGlow", head["stem"], 0.018, MAGENTA,
              [(1, 0.0), (w.word("fires", shot=4) + 4, 0.0), (w.word("fires", shot=4) + 9, 10.0), (x_off, 0.0)], parent=hf)
    # yellow spark nose -> brainstem (on 'brain') and brainstem -> down the neck (on 'reflex')
    f_b = w.word("brain", shot=4)
    f_r = w.word("reflex", shot=4)
    for name, pts, f0, f1 in (("SparkUp", [head["nose"], head["p"](0, 0.3, 0.42), head["stem"]], f_b - 2, f_b + 8),
                              ("SparkDown", [head["stem"], head["stem"] + Vector((0, 0.01, -0.16))], f_r, f_r + 10)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, segments=16, ring_count=8, location=tuple(pts[0]))
        sp = bpy.context.active_object
        sp.name = name
        xray.assign(sp, xray.glow(name + ".mat", YELLOW, strength=25.0, alpha=1.0))
        sp.parent = hf
        sp.matrix_parent_inverse.identity()
        seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
        tot, acc, ks = sum(seg), 0.0, []
        for i, pt in enumerate(pts):
            ks.append((round(f0 + (f1 - f0) * acc / tot), tuple(pt)))
            if i < len(seg):
                acc += seg[i]
        anim.keys(sp, "location", ks)
        anim.keys(sp, "scale", [(f0 - 1, (0.01,) * 3), (f0, (1, 1, 1)), (f1, (1, 1, 1)), (f1 + 3, (0.01,) * 3)])
    # elbow sneeze at the end (his right arm; he faces +X, his right = -Y)
    sc.frame_set(F_E - 20)
    sh = room.bone_world(rig, "upperarm01.R").copy()
    e_now = eyes(rig)
    hand_rest = room.bone_world(rig, "lowerarm02.R", tail=True).copy()
    up = e_now + Vector((0.07, 0.22, -0.05))
    te = character.arm_ik(rig, "R", hand_rest, pole=e_now + Vector((0.5, -0.5, 0.3)), pole_angle=90)
    ik_e = rig.pose.bones["lowerarm02.R"].constraints[-1]
    f_lift0 = s[13][0] + 2
    anim.keys(te, "location", [(f_lift0, tuple(hand_rest)), (F_E - 6, tuple(up)), (w.total, tuple(up))])
    for f, v in ((1, 0.0), (f_lift0, 0.0), (f_lift0 + 5, 1.0)):
        ik_e.influence = v
        ik_e.keyframe_insert("influence", frame=f)
    character.curl_fingers(rig, "R", 10, frame=f_lift0)
    character.curl_fingers(rig, "R", 50, frame=F_E - 6)
    sneeze_moves(rig, body, F_E - 14, F_E - 3, F_E + 1, min(w.total, F_E + 28), intensity=0.8)

    # ---- props, drops, cloud
    remote, parts = build_remote()
    drop_data = bpy.data.meshes.new("DropMesh")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
    bm.to_mesh(drop_data)
    bm.free()
    for poly in drop_data.polygons:
        poly.use_smooth = True
    drop_data.materials.append(mat_drop())
    nose = nose_point(rig, F_S)
    landed = big_drops(F_S, nose, drop_data)
    f5 = w.word("biggest", shot=5)
    for i, (o, L, r) in enumerate(landed[:14]):
        ring_pop(f"LandRing.{i}", L + Vector((0, 0, 0.002)), r * 1.6, f5 + 2 * i)
    tc = sum((L for _, L, _ in landed), Vector()) / len(landed)
    s6a, s6b = s[6]
    path = [(F_S, nose), (F_S + 5, nose + Vector((0.45, 0.02, -0.03))), (F_S + 16, nose + Vector((0.85, 0.08, -0.08))),
            (F_S + 40, nose + Vector((1.05, 0.2, -0.1))), (s6a, Vector((-0.5, 0.75, 0.9))),
            (s6b, Vector((-0.5, 1.75, 0.92))), (F_LAND, REMOTE_AT + Vector((0.05, -0.12, 0.2)))]
    radius = [(F_S, 0.04), (F_S + 6, 0.16), (F_S + 24, 0.26), (s6b, 0.34), (F_LAND, 0.2)]
    cloud = Cloud(w, path, radius, drop_data, F_SETTLE, F_LAND)
    f7 = w.word("remote", shot=7)
    outline(remote, YELLOW, [(1, 0.0), (f7 - 1, 0.0), (f7 + 3, 9.0), (f7 + 30, 6.0), (s[8][0] + 18, 0.0)], thickness=0.0035)
    hero, viruses, vmats = macro_drop(remote, F_LAND - 10)
    fv = w.word("viruses", shot=8)
    for m, lo, hi in ((vmats[0], 1.5, 5.0), (vmats[1], 4.0, 16.0)):
        em = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
        anim.socket_keys(em.inputs["Strength"], [(1, lo), (fv - 2, lo), (fv + 6, hi)])

    # ---- the boy
    f_g = w.word("grabs", shot=10)
    f_rub = w.word("rubs", shot=11)
    child_body, child = build_child(w, f_g - 10, f_g + 2, f_g + 16, f_rub, s[11][1] + 8, remote)
    gone = [hero] + [o for v in viruses for o in [v] + list(v.children)] + [d[0] for d in cloud.drops if d[2] == "remote"]
    for o in gone:
        o.keyframe_insert("hide_render", frame=f_g + 2)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f_g + 3)
        anim.set_interpolation(o, "CONSTANT", "hide_render")
        o.hide_render = False
    for rg in (rig, child):                          # tops sit 4 mm out: no skin poking through at the shoulders
        for o in rg.children:
            if o.type == "MESH" and "casualsuit" in o.name:
                d = o.modifiers.new("ClothOut", "DISPLACE")
                d.strength, d.mid_level = 0.004, 0.0
    ce = eyes(child).copy()
    face_light(ce, (0.9, -0.4, 0.3), 20, "ChildFaceKey")
    f_germ = w.word("germs", shot=12)
    sc.frame_set(f_germ)
    eye_l = room.bone_world(child, "eye.R").copy()      # his right eye: the side the camera sees
    glow_keys("EyeGerms", eye_l + Vector((0.012, 0.012, -0.004)), 0.007, RED,
              [(1, 0.0), (f_germ, 0.0), (f_germ + 6, 6.0), (s[12][1], 4.0), (s[12][1] + 4, 0.0)])

    # elbow highlight
    sc.frame_set(F_E)
    elbow = room.bone_world(rig, "lowerarm01.R").copy()
    f_el = w.word("elbow", shot=13)
    glow_keys("ElbowGlow", elbow, 0.045, YELLOW, [(1, 0.0), (f_el, 0.0), (f_el + 5, 2.2), (w.total, 1.6)])
    rnd = random.Random(9)
    n2 = nose_point(rig, F_E + 1)
    for i in range(16):                               # the elbow sneeze's drops stop on the sleeve
        o = sphere(f"ElbowDrop.{i}", 0.006, n2, None, data=drop_data)
        stop = n2.lerp(elbow, 0.75) + Vector((rnd.uniform(-0.02, 0.02), rnd.uniform(-0.03, 0.03), rnd.uniform(-0.02, 0.03)))
        anim.keys(o, "scale", [(F_E, (0.001,) * 3), (F_E + 1, (0.006,) * 3)])
        anim.keys(o, "location", [(F_E + 1, tuple(n2)), (F_E + 4, tuple(stop))])
        hide_keys([o], [(1, True), (F_E + 1, False)])

    # ---- camera anchors
    w.anchor("man_face", lambda f: (sc.frame_set(f), eyes(rig))[1] + Vector((0.02, 0, -0.03)), 0.13)
    w.anchor("man_head", lambda f: (sc.frame_set(f), eyes(rig))[1] + Vector((-0.02, 0, 0.01)), 0.15)
    w.anchor("man_upper", lambda f: (sc.frame_set(f), eyes(rig).lerp(room.bone_world(rig, "spine01"), 0.4))[1], 0.3)
    w.anchor("cloud", cloud.c, 0.25)
    w.anchor("table_drops", tc + Vector((0, 0, 0.03)), 0.2)
    w.anchor("remote", lambda f: (sc.frame_set(f), remote.matrix_world.translation + Vector((0, 0, 0.01)))[1], 0.11)
    w.anchor("drop_macro", hero.location.copy(), 0.0048)
    w.anchor("child_upper", lambda f: (sc.frame_set(f), eyes(child).lerp(room.bone_world(child, "spine01"), 0.45))[1], 0.3)
    w.anchor("child_face", lambda f: (sc.frame_set(f), eyes(child))[1] + Vector((0, 0, -0.02)), 0.13)
    w.anchor("child_eye", eye_l + Vector((0.01, 0.005, 0)), 0.045)
    sc.frame_set(1)
