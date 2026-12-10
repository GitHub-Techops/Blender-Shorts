"""Video 3: 'Why You Get Goosebumps' - one build function per shot (frames from timeline.json).

Real downloaded models carry the video (all CC BY 4.0, Sketchfab; credits via common.asset):
  - 'Human Anatomy Skin_3D Model_ELT Assignment' by yessyekaa: the skin cutaway (shots 3-8, 12). Its hairs
    are split into single strands so they can swing upright; we add the glowing highlights on top
    (arrector pili muscle, nerve pulse, goosebump domes, arrows, cold air).
  - 'Curious Cat 3d model free' by iRahulRajput: shots 9-11 (static model: the puff-up is our own,
    fur swells along the normals and a Simple Deform bend arches the back).
  - the MPFB woman (CC0) for shots 1, 2, 11, 13."""
import importlib
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from lib import anim, character, common, joint, room, skin, stage, xray
for _m in (anim, common, character, room, xray, joint, stage, skin):
    importlib.reload(_m)
from shots import knuckles as k1
from shots import wrinkles as k2
importlib.reload(k1)
importlib.reload(k2)

COLD = (0.55, 0.85, 1.0)
WARM = (1.0, 0.55, 0.15)
MUSCLE = (0.7, 0.03, 0.015)       # glowing red: magenta vanished on the magenta dermis and bloomed to white
NERVE_GLOW = (1.0, 0.85, 0.2)
DIAG_SCALE = 2.5                 # skin diagram is ~2.4 units wide; scaled to ~6 like the wrinkles block
LEAN = 55                        # degrees a surface hair lies over before goosebumps
UP = 4
ARMS_DEG = 75                     # shot 11: arms down from the A-pose


def linear(obj):
    for fc in k2._fcurves(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def cold_air(frames, n=14, x0=-9.0, x1=9.0, y=(-2.5, 2.5), z=(0.3, 1.8), length=2.6, radius=0.025,
             color=COLD, seed=4, speed=1.0, parent=None):
    """Glowing wisps that sweep across in +X (looping); optional parent empty to turn/move the whole flow."""
    random.seed(seed)
    mat = xray.glow("ColdAir" + str(seed), color, strength=3.0, alpha=0.55)
    for i in range(n):
        zz = random.uniform(*z)
        yy = random.uniform(*y)
        k = length / 2.6                                    # wave height scales with the wisp (tiny wisps looped)
        pts = [(0, 0, 0), (length * 0.33, 0, 0.12 * k), (length * 0.66, 0, -0.08 * k), (length, 0, 0.05 * k)]
        c = skin._tube(f"Wisp.{seed}.{i}", pts, radius * random.uniform(0.6, 1.3), mat, resolution=10)
        c.data.bevel_resolution = 2
        start = random.uniform(-frames, 0)
        travel = (x1 - x0) / speed
        anim.keys(c, "location", [(int(start), (x0, yy, zz)), (int(start + travel * 24 / 9), (x1, yy, zz))])
        c.parent = parent
        for fc in k2._fcurves(c):
            fc.modifiers.new("CYCLES")
        linear(c)


def load_cat(length=0.46):
    """Import the cat, join its pieces, put its feet on z=0 at the origin, scale to `length` metres nose-tail.
    Returns the object (faces -X after import; see shot10)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("models", "cat", "scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    empties = [o.name for o in new if o.type != "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        mw = m.matrix_world.copy()
        m.parent = None
        m.matrix_world = mw
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    cat = bpy.context.active_object
    cat.name = "Cat"
    for nm in empties:
        if nm in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [v.co for v in cat.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    centre = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    for v in cat.data.vertices:
        v.co -= centre
    # turn the mesh so the head (centroid of the top 15 % of vertices) points +X from the body centre
    top = max(v.co.z for v in cat.data.vertices)
    hv = [v.co for v in cat.data.vertices if v.co.z > top * 0.85]
    head = sum(hv, Vector()) / len(hv)
    body = sum((v.co for v in cat.data.vertices), Vector()) / len(cat.data.vertices)
    yaw = math.atan2(head.y - body.y, head.x - body.x)
    rot = Matrix.Rotation(-yaw, 4, "Z")
    cat.data.transform(rot)
    vs = [v.co for v in cat.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    c2 = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0))
    for v in cat.data.vertices:
        v.co -= c2
    s = length / (mx.x - mn.x)
    cat.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)
    for mat in cat.data.materials:                     # hashed alpha on whiskers renders fine in Cycles
        mat.surface_render_method = "DITHERED"
    return cat


CAT_LONG_AXIS = "X"   # load_cat turns the mesh so the head points +X


ARCH = 50


CAT_YAW = 0.0         # camera at -Y sees it side-on, head to the right


def puff_cat(cat, f0, f1, fluff=0.0035, arch=ARCH):
    """Fur swells along the normals (noisy, spiky) and the back arches; keyframed f0 -> f1."""
    tex = bpy.data.textures.new("CatFluff", "CLOUDS")
    tex.noise_scale = 0.004
    d = cat.modifiers.new("Fluff", "DISPLACE")
    d.texture = tex
    d.texture_coords = "LOCAL"
    d.mid_level = 0.3
    d.strength = 0.0
    piv = bpy.data.objects.new("ArchAxis", None)
    bpy.context.scene.collection.objects.link(piv)
    vs = [v.co for v in cat.data.vertices]
    top = max(v.z for v in vs)
    piv.location = (0, 0, top * 0.15)
    along = Vector((1, 0, 0)) if CAT_LONG_AXIS == "X" else Vector((0, 1, 0))   # bend runs along the spine
    across = along.cross(Vector((0, 0, 1)))                                     # bend axis: horizontal, across
    piv.rotation_euler = Matrix((along, across.cross(along), across)).transposed().to_euler()
    piv.parent = cat
    bend = cat.modifiers.new("Arch", "SIMPLE_DEFORM")
    bend.deform_method = "BEND"
    bend.origin = piv
    bend.deform_axis = "Z"
    bend.angle = 0.0
    anim.keys(d, "strength", [(f0, 0.0), (f1, fluff)])
    anim.keys(bend, "angle", [(f0, 0.0), (f1, math.radians(arch))])
    anim.keys(cat, "scale", [(f0, (1, 1, 1)), (f1, (1.08, 1.08, 1.14))])
    return d, bend


def shot10(frames):
    """'and it also makes them look bigger to scare off enemies.': the cat puffs up and arches its back."""
    stage.cyclorama(color=k1.CUTAWAY_BLUE)
    stage.studio_lights(target=(0, 0, 0.2), scale=0.4)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.3)
    cat = load_cat()
    cat.rotation_euler = (0, 0, math.radians(CAT_YAW))
    f0 = int(frames * 0.25)
    puff_cat(cat, f0, f0 + 9)
    look = Vector((0, 0, 0.17))
    s = look + Vector((0.05, -1.05, 0.06))
    e = look + Vector((0.03, -0.85, 0.05))
    cam, tgt = common.add_camera(tuple(s), tuple(look), lens=45)
    anim.dolly(cam, tgt, tuple(s), tuple(e), 1, frames)
    anim.shake(cam, f0, f0 + 10, amount=0.012)


def headphones(rig):
    head = room.bone_world(rig, "head")
    tail = room.bone_world(rig, "head", tail=True)
    c = head.lerp(tail, 0.55)
    side = Vector((0, 1, 0))                     # she faces +X, so her ears are at +-Y
    mat = skin._principled("PhonesMat", (0.08, 0.08, 0.1), rough=0.3, coat=0.6)
    pad = skin._principled("PadMat", (0.9, 0.35, 0.25), rough=0.6)
    for s in (1, -1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.045, depth=0.035,
                                            location=tuple(c + side * s * 0.088), rotation=(math.radians(90), 0, 0))
        cup = bpy.context.active_object
        cup.name = f"Cup.{s}"
        bpy.ops.object.modifier_add(type="BEVEL")
        cup.modifiers[-1].width = 0.01
        cup.modifiers[-1].segments = 4
        bpy.ops.object.shade_smooth()
        xray.assign(cup, mat)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.011, location=tuple(c + side * s * 0.07),
                                         rotation=(math.radians(90), 0, 0))
        xray.assign(bpy.context.active_object, pad)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.098, minor_radius=0.008, major_segments=64,
                                     location=tuple(c + Vector((0, 0, 0.005))), rotation=(0, math.radians(90), 0))
    band = bpy.context.active_object
    band.name = "Band"
    bisect = band.modifiers.new("Half", "BOOLEAN")
    bpy.ops.mesh.primitive_cube_add(size=0.3, location=tuple(c + Vector((0, 0, -0.15))))
    cutter = bpy.context.active_object
    cutter.hide_render = True
    cutter.hide_viewport = True
    bisect.object = cutter
    bisect.operation = "DIFFERENCE"
    xray.assign(band, mat)
    return c


def note(name, location, mat, size=0.03):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=size * 0.35, location=(0, 0, 0))
    h = bpy.context.active_object
    h.scale = (1.3, 0.6, 0.9)
    h.rotation_euler = (0, math.radians(-25), 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(size * 0.4, 0, size * 0.5))
    st = bpy.context.active_object
    st.scale = (size * 0.06, size * 0.06, size * 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(size * 0.6, 0, size * 0.92))
    fl = bpy.context.active_object
    fl.scale = (size * 0.4, size * 0.06, size * 0.12)
    fl.rotation_euler = (0, math.radians(-30), 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    for o in (st, fl, h):
        o.select_set(True)
    bpy.context.view_layer.objects.active = h
    bpy.ops.object.join()
    n = bpy.context.active_object
    n.name = name
    n.location = location
    n.rotation_euler = (0, 0, math.radians(90))
    xray.assign(n, mat)
    return n


def shot13(frames):
    """'...the same signal now fires even when a song gives you chills.': headphones, eyes closed, notes."""
    body, rig = k1.woman_on_sofa(face=True)
    c = headphones(rig)
    character.face_keys(body, [
        (1, {"eyeBlinkLeft": 0.0, "eyeBlinkRight": 0.0, "mouthSmileLeft": 0.1, "mouthSmileRight": 0.1,
             "browInnerUp": 0.0}),
        (int(frames * 0.3), {"eyeBlinkLeft": 0.9, "eyeBlinkRight": 0.9, "mouthSmileLeft": 0.45,
                             "mouthSmileRight": 0.45, "browInnerUp": 0.4}),
        (frames, {"eyeBlinkLeft": 0.9, "eyeBlinkRight": 0.9, "mouthSmileLeft": 0.5, "mouthSmileRight": 0.5,
                  "browInnerUp": 0.45}),
    ])
    mat = xray.glow("NoteGlow", (1.0, 0.85, 0.3), strength=6.0, alpha=1.0)
    random.seed(21)
    for i in range(9):
        s = c + Vector((random.uniform(0.0, 0.15), random.choice((-1, 1)) * random.uniform(0.1, 0.2),
                        random.uniform(-0.12, 0.0)))
        n = note(f"Note.{i}", tuple(s), mat, size=random.uniform(0.025, 0.04))
        f0 = int(random.uniform(1, frames * 0.6))
        anim.keys(n, "location", [(f0, tuple(s)), (f0 + 50, tuple(s + Vector((0, 0, 0.22))))])
        anim.keys(n, "scale", [(f0, (0.001,) * 3), (f0 + 6, (1, 1, 1)), (f0 + 40, (1, 1, 1)), (f0 + 50, (0.001,) * 3)])
    look = c + Vector((0, 0, -0.02))
    s = look + Vector((0.8, 0.3, 0.02))
    e = look + Vector((0.55, 0.2, 0.0))
    cam, tgt = common.add_camera(tuple(s), tuple(look), lens=45)
    anim.dolly(cam, tgt, tuple(s), tuple(e), 1, frames)



# ---------------------------------------------------------------- the real skin model (shots 3-8, 12)
def skin_diagram():
    """Import the skin diagram scaled x2.5 with its top surface at z=0 and cut face towards -Y.
    Splits the hair object into single strands, each on a pivot at its root on the surface.
    Returns dict: top_z, front_y, hairs [pivots], big (pivot of the big hair), big_x, top_mat."""
    k1.cutaway_stage(light_target=(0, -1, -1.2), light_scale=1.6)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "skin_diagram", "scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    root = next(o for o in new if o.parent is None)
    root.scale = (DIAG_SCALE,) * 3
    root.location = (0, 0, -0.64 * DIAG_SCALE)
    bpy.context.view_layer.update()
    hair = bpy.data.objects["Object_1"]
    bpy.ops.object.select_all(action="DESELECT")
    hair.select_set(True)
    bpy.context.view_layer.objects.active = hair
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    # each strand is stored as ~300 unconnected quads: weld them so LOOSE gives whole strands (5, not 4,737)
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = [o for o in bpy.context.selected_objects]
    out = {"top_z": 0.0, "front_y": -0.34 * DIAG_SCALE, "hairs": [],
           "top_mat": bpy.data.objects["Object_3"].material_slots[0].material}
    # 5 whole strands after welding: the longest is the big hair on the cut face, the rest are surface hairs.
    # All root deep in the dermis, so each pivots where it leaves the skin surface (z ~ 0).
    strands = []
    for p in parts:
        vs = [p.matrix_world @ v.co for v in p.data.vertices]
        strands.append((max(v.z for v in vs) - min(v.z for v in vs), p, vs))
    # the big hair is the one standing in the cut face (smallest y where it leaves the skin)
    def exit_y(c):
        pts = [v for v in c[2] if abs(v.z) < 0.12] or c[2]
        return sum(v.y for v in pts) / len(pts)
    strands.sort(key=exit_y)
    best = strands[0]
    for _, p, vs in strands[1:]:
        exit_pts = [v for v in vs if abs(v.z) < 0.12] or vs
        ex = sum(exit_pts, Vector()) / len(exit_pts)
        # trim the part under the skin: tilted, the deep root swung out through the side of the block
        bm = bmesh.new()
        bm.from_mesh(p.data)
        mw0 = p.matrix_world
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mw0 @ v.co).z < -0.08], context="VERTS")
        bm.to_mesh(p.data)
        bm.free()
        piv = bpy.data.objects.new(f"HairPivot.{len(out['hairs'])}", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (ex.x, ex.y, 0.0)
        mw = p.matrix_world.copy()                          # valid: copied from the hair at separation
        p.parent = piv
        p.matrix_parent_inverse = Matrix.Identity(4)
        p.matrix_basis = Matrix.Translation(piv.location).inverted() @ mw   # pivot: translation only
        out["hairs"].append(piv)
    _, big, vs = best
    exit_pts = [v for v in vs if abs(v.z) < 0.12] or vs
    ex = sum(exit_pts, Vector()) / len(exit_pts)
    piv = bpy.data.objects.new("BigHairPivot", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = (ex.x, ex.y, 0.0)
    bpy.context.view_layer.update()
    mw = big.matrix_world.copy()
    big.parent = piv
    big.matrix_world = mw
    out["big"] = piv
    out["big_x"] = ex.x
    out["big_root_z"] = min(v.z for v in vs)
    zmin = out["big_root_z"]
    low = [v for v in vs if v.z < zmin + 0.3]
    out["big_exit"] = Vector((ex.x, ex.y, 0.0))
    out["big_bulb_rel"] = sum(low, Vector()) / len(low) - out["big_exit"]   # bulb, relative, untilted
    return out


def follicle_at(d, frac, lean=22):
    """Point on the big hair's follicle axis: frac 0 = where it leaves the skin, 1 = the bulb; tilted by lean."""
    r = Matrix.Rotation(math.radians(lean), 3, "Y")
    return d["big_exit"] + r @ (d["big_bulb_rel"] * frac)


def lean_hairs(d, f0=None, f1=None, spread=0, big=True):
    """Hairs start lying over (+X) and, if frames are given, swing upright in a left-to-right wave."""
    pivs = list(d["hairs"]) + ([d["big"]] if big else [])
    for p in pivs:
        lean = LEAN if p is not d["big"] else 22
        if f0 is None:
            p.rotation_euler = (0, math.radians(lean), 0)
            continue
        t = (p.location.x + 3.0) / 6.0
        s = int(f0 + t * spread)
        anim.keys(p, "rotation_euler", [(s, (0, math.radians(lean), 0)), (s + (f1 - f0), (0, math.radians(UP), 0))])


def domes(d, f0=None, f1=None, spread=0, height=0.4):
    """A goosebump dome at the root of every surface hair (and the big hair); grows f0 -> f1 if given."""
    out = []
    meshes = {}
    for key, r in (("small", 0.26), ("big", 0.42)):         # two shared meshes, one object per hair (fast)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r)
        t = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        xray.assign(t, d["top_mat"])
        meshes[key] = t.data
        bpy.data.objects.remove(t)
    coll = bpy.context.scene.collection
    for p in list(d["hairs"]) + [d["big"]]:
        big = p is d["big"]
        b = bpy.data.objects.new("Dome", meshes["big" if big else "small"])
        coll.objects.link(b)
        b.location = (p.location.x, p.location.y, 0.0)
        full = (1.0, 0.8, height)
        if f0 is None:
            b.scale = full
        else:
            t = (p.location.x + 3.0) / 6.0
            s = int(f0 + t * spread)
            anim.keys(b, "scale", [(s, (1.0, 0.8, 0.001)), (s + (f1 - f0), full)])
        out.append(b)
    return out


def muscle(d, glow=0.6, lean=22):
    """Arrector pili: a glowing magenta spindle from the big follicle up to just under the epidermis,
    drawn on the cut face. Origin at the surface end, so scaling local Z shortens it towards the top."""
    x = d["big_x"]
    y = d["front_y"] - 0.12
    f = follicle_at(d, 0.5, lean)                          # on the (tilted) follicle, about halfway down
    a = Vector((f.x + 0.3, y, f.z))
    b = Vector((x + 1.25, y, -0.55))                       # just under the epidermis
    L = (a - b).length
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
    m = bpy.context.active_object
    m.name = "Muscle"
    for v in m.data.vertices:                             # spindle along -Z from the origin
        v.co = Vector((v.co.x * 0.14, v.co.y * 0.14, (v.co.z - 1.0) * L / 2))
    bpy.ops.object.shade_smooth()
    m.location = b
    m.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    mat = skin._principled("MuscleMat", MUSCLE, rough=0.35, sss=0.2, emit=glow)
    # set the glow colour even when glow starts at 0 (otherwise it stays white and the fade-in washes it out)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.06, 0.02, 1)
    xray.assign(m, mat)
    return m, mat, a, b


def nerve(d, glow=0.6):
    """Glowing nerve along the cut face low in the dermis, with a twig up to the muscle's lower end."""
    y = d["front_y"] - 0.14
    z = d["big_root_z"] + 0.35
    mat = skin._principled("NerveGlowMat", NERVE_GLOW, rough=0.35, emit=glow)
    main = skin._tube("NerveMain", [(-3.2, y, z + 0.1), (-1.6, y, z - 0.1), (0.0, y, z + 0.08), (1.6, y, z - 0.08),
                                    (3.3, y, z + 0.05)], 0.07, mat)
    return main, mat, y, z


def diagram_cam(frames, start, end, look, look_end=None, lens=40):
    cam, tgt = common.add_camera(start, look, lens=lens)
    cam.data.clip_start = 0.05
    anim.dolly(cam, tgt, start, end, 1, frames, target_start=look, target_end=look_end or look)
    return cam, tgt


# ---------------------------------------------------------------- 1: cold, she hugs herself
def shot01(frames):
    """'When you get cold,': a cold draught sweeps past; she hugs herself and rubs her upper arms."""
    body, rig = k1.woman_on_sofa(face=True)
    # Self-hug: forearms cross in front of the chest, each hand on the opposite upper arm. The wrist aims 13 cm inside
    # the opposite shoulder (the hand then lands on the arm, not past it); pole targets far in front keep the
    # elbows forward on their own side (measured: 12 cm out, 17 cm forward, 16 cm down). L forearm sits higher.
    S = {s: room.bone_world(rig, f"upperarm01.{s}").copy() for s in "LR"}
    for side, other in (("L", "R"), ("R", "L")):
        out = 1 if side == "L" else -1
        rub = S[other] + Vector((0.19, 0.13 * out, -0.10 + (0.03 if side == "L" else -0.02)))
        tgt = character.arm_ik(rig, side, rub, pole=S[side] + Vector((0.8, 0.1 * out, -0.3)), pole_angle=90)
        phase = 0.0 if side == "L" else 1.6
        k1._driver(tgt, "location", 2, f"{rub.z:.4f} + 0.025 * sin(frame * 0.6 + {phase})")
        character.curl_fingers(rig, side, 50)
        wb = rig.pose.bones[f"wrist.{side}"]               # bend the hand back onto the arm (tested -40 deg on X)
        wb.rotation_mode = "XYZ"
        wb.rotation_euler = (math.radians(-40), 0, 0)
    character.face_keys(body, [
        (1, {"browInnerUp": 0.0, "eyeSquintLeft": 0.0, "eyeSquintRight": 0.0, "mouthStretchLeft": 0.0,
             "mouthStretchRight": 0.0}),
        (int(frames * 0.4), {"browInnerUp": 0.7, "eyeSquintLeft": 0.5, "eyeSquintRight": 0.5,
                             "mouthStretchLeft": 0.45, "mouthStretchRight": 0.45}),
    ])
    head = room.bone_world(rig, "head")
    chest = room.bone_world(rig, "spine01")
    look = head.lerp(chest, 0.55)
    flow = bpy.data.objects.new("ColdFlow", None)          # thin wisps sweep sideways in front of her
    bpy.context.scene.collection.objects.link(flow)
    flow.location = tuple(look + Vector((0.3, 0, 0)))
    flow.rotation_euler = (0, 0, math.radians(-90))
    cold_air(frames, n=8, x0=-1.0, x1=1.0, y=(-0.1, 0.1), z=(-0.25, 0.1), length=0.25, radius=0.0015,
             speed=1.4, parent=flow)
    cam_s = look + Vector((1.45, 0.5, 0.05))
    cam_e = look + Vector((1.05, 0.36, 0.0))
    cam, ct = common.add_camera(tuple(cam_s), tuple(look), lens=45)
    anim.dolly(cam, ct, tuple(cam_s), tuple(cam_e), 1, frames)
    anim.shake(cam, int(frames * 0.3), int(frames * 0.3) + 10, amount=0.006)


# ---------------------------------------------------------------- 2: goosebumps on her real forearm
def goose_skin(body, f0, f1, strength=1.0):
    """Add Voronoi goosebumps to every skin material of the character (bump only, world-space cells)."""
    def bsdfs(nt, seen):
        # MPFB skin = a node group wrapping the BSDF: look inside groups too.
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                yield nt, n
            elif n.type == "GROUP" and n.node_tree and n.node_tree.name not in seen:
                seen.add(n.node_tree.name)
                yield from bsdfs(n.node_tree, seen)

    found = []
    seen = set()
    for slot in body.material_slots:
        mat = slot.material
        if mat and mat.use_nodes:
            found += list(bsdfs(mat.node_tree, seen))
    print("[goose_skin] BSDFs found:", len(found), flush=True)
    for nt, bsdf in found:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 260.0          # ~4 mm cells
        vor.inputs["Randomness"].default_value = 0.8
        # rounded dome per cell: height = 1 - smoothstep(0, 0.45, distance)
        inv = nt.nodes.new("ShaderNodeMapRange")
        inv.interpolation_type = "SMOOTHSTEP"
        inv.inputs["From Min"].default_value = 0.0
        inv.inputs["From Max"].default_value = 0.45
        inv.inputs["To Min"].default_value = 1.0
        inv.inputs["To Max"].default_value = 0.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.0025
        nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], inv.inputs["Value"])
        nt.links.new(inv.outputs["Result"], bump.inputs["Height"])
        old = bsdf.inputs["Normal"].links
        if old:
            nt.links.new(old[0].from_socket, bump.inputs["Normal"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        anim.socket_keys(bump.inputs["Strength"], [(f0, 0.0), (f1, strength)])


def shot02(frames):
    """'tiny bumps suddenly pop up all over your arms,': macro along her forearm, bumps rise."""
    body, rig = k1.woman_on_sofa()
    f0 = int(frames * 0.15)
    goose_skin(body, f0, f0 + 14)
    a = room.bone_world(rig, "lowerarm01.R")
    b = room.bone_world(rig, "lowerarm02.R", tail=True)
    look = a.lerp(b, 0.5)
    s = look + Vector((0.16, -0.26, 0.2))
    e = look + Vector((0.1, -0.17, 0.13))
    cam, tgt = common.add_camera(tuple(s), tuple(look), lens=50)
    cam.data.clip_start = 0.01
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = tgt
    cam.data.dof.aperture_fstop = 8.0                    # f/2.8 left the whole forearm soft
    anim.dolly(cam, tgt, tuple(s), tuple(e), 1, frames, target_start=tuple(a.lerp(b, 0.35)), target_end=tuple(look))
    # low grazing light so the bumps throw small shadows
    common.add_area_light(tuple(look + Vector((0.6, 0.4, 0.08))), tuple(look), power=90, size=0.25, name="Graze")


# ---------------------------------------------------------------- 3-8, 12: inside the skin (real model)
def shot03(frames):
    """'and the hairs on them stand straight up.': low on the skin surface, the hairs swing upright."""
    d = skin_diagram()
    domes(d)
    lean_hairs(d, int(frames * 0.08), int(frames * 0.08) + 12, int(frames * 0.4))
    diagram_cam(frames, (0.6, -6.5, 0.9), (0.5, -5.0, 0.75), (0.3, 0, 0.9), (0.3, 0, 0.8))


def shot04(frames):
    """'every hair grows from a pocket in your skin,': zoom-through into the skin; the follicle glows blue."""
    d = skin_diagram()
    lean_hairs(d)
    x, y = d["big_x"], d["front_y"] - 0.1
    pts = [follicle_at(d, 1.12), follicle_at(d, 0.5), follicle_at(d, -0.03)]
    outline = skin._tube("FollicleGlow", [(q.x, y, q.z) for q in pts],
                         0.38, xray.glow("FollicleGlowMat", (0.3, 0.65, 1.0), strength=2.5, alpha=0.15))
    anim.keys(outline, "scale", [(int(frames * 0.35), (0.001, 0.001, 1)), (int(frames * 0.55), (1, 1, 1))])
    look0, look1 = Vector((0.2, -1, -1.2)), Vector((x, -1, -1.6))
    cam, tgt = common.add_camera((0.4, -40.0, 4.0), tuple(look0), lens=40)
    cam.data.clip_start = 0.05
    anim.keys(cam, "location", [(1, (0.4, -40.0, 4.0)), (int(frames * 0.35), (x + 0.3, -10.5, -0.6)),
                                (frames, (x + 0.3, -9.0, -1.0))])
    anim.keys(tgt, "location", [(1, tuple(look0)), (frames, tuple(look1))])
    anim.shake(cam, int(frames * 0.34), int(frames * 0.34) + 6, amount=0.05)


def shot05(frames):
    """'with a tiny muscle attached to its side.': slow push, the muscle lights up magenta."""
    d = skin_diagram()
    lean_hairs(d)
    m, mat, a, b = muscle(d, glow=0.0)
    anim.socket_keys(skin.emission_socket(mat), [(int(frames * 0.25), 0.0), (int(frames * 0.55), 1.2)])
    anim.keys(m, "scale", [(int(frames * 0.2), (0.001, 0.001, 1)), (int(frames * 0.4), (1, 1, 1))])
    c = a.lerp(b, 0.5)
    diagram_cam(frames, (c.x, -7.5, c.z + 0.2), (c.x, -6.0, c.z + 0.1), (c.x - 0.2, -1, c.z))


def shot06(frames):
    """'When your body senses cold, nerves tell these muscles to tighten,': a pulse runs along the nerve,
    up the twig to the muscle, which flashes."""
    d = skin_diagram()
    lean_hairs(d)
    m, mmat, a, b = muscle(d, glow=0.3)
    main, nmat, y, z = nerve(d, glow=0.6)
    twig = skin._tube("NerveTwig", [(a.x - 0.1, y, z + 0.05), (a.x + 0.05, y, (z + a.z) / 2), (a.x, y, a.z)], 0.045, nmat)
    pulse_mat = xray.glow("Pulse", (1.0, 0.95, 0.6), strength=25.0, alpha=1.0)
    f_a, f_b = int(frames * 0.08), int(frames * 0.45)
    reach = (a.x + 3.2) / 6.5                               # where along the main nerve the twig branches off
    for curve, k0, k1_, s0, s1 in ((main, f_a, f_b, 0.0, reach), (twig, f_b, f_b + 10, 0.0, 1.0)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.13)
        p = bpy.context.active_object
        xray.assign(p, pulse_mat)
        con = p.constraints.new("FOLLOW_PATH")
        con.target = curve
        con.use_fixed_location = True
        for f, v in ((k0, s0), (k1_, s1)):
            con.offset_factor = v
            con.keyframe_insert("offset_factor", frame=f)
        anim.keys(p, "scale", [(k0 - 1, (0.001,) * 3), (k0, (1, 1, 1)), (k1_, (1, 1, 1)), (k1_ + 1, (0.001,) * 3)])
    anim.socket_keys(skin.emission_socket(nmat), [(1, 0.6), (f_a + 4, 5.0), (frames, 3.0)])
    anim.socket_keys(skin.emission_socket(mmat), [(1, 0.3), (f_b + 9, 0.3), (f_b + 12, 2.0), (frames, 1.2)])
    c = Vector((a.x - 0.4, -1, (a.z + z) / 2))
    diagram_cam(frames, (c.x, -11.0, c.z + 0.6), (c.x, -9.0, c.z + 0.3), tuple(c))


def shot07(frames):
    """'pulling each hair upright': the muscle shortens (yellow arrow) and the hair swings upright."""
    d = skin_diagram()
    lean_hairs(d)
    m, mat, a, b = muscle(d, glow=1.2)
    f0, f1 = int(frames * 0.1), int(frames * 0.7)
    f_up = follicle_at(d, 0.5, UP)
    a1 = Vector((f_up.x + 0.3, a.y, f_up.z))              # muscle end once the hair stands up
    r0 = m.rotation_euler.copy()
    r1 = (b - a1).to_track_quat("Z", "Y").to_euler()
    anim.keys(m, "rotation_euler", [(f0, tuple(r0)), (f1, tuple(r1))])
    anim.keys(m, "scale", [(f0, (1, 1, 1)), (f1, (1.25, 1.25, (b - a1).length / (b - a).length))])
    for p in [d["big"]] + d["hairs"]:
        lean = 22 if p is d["big"] else LEAN
        anim.keys(p, "rotation_euler", [(f0, (0, math.radians(lean), 0)), (f1, (0, math.radians(UP), 0))])
    direction = (b - a).normalized()
    side = Vector((direction.z, 0, -direction.x)) * 0.35    # beside the muscle, on the camera side
    arr = joint.arrow("PullArrow", length=0.9, location=tuple(a.lerp(b, 0.25) + side + Vector((0, -0.25, 0))),
                      rotation=direction.to_track_quat("Z", "Y").to_euler())
    anim.keys(arr, "scale", [(f0 - 1, (0.001,) * 3), (f0 + 4, (1, 1, 1))])
    c = a.lerp(b, 0.5)
    diagram_cam(frames, (c.x - 0.3, -8.0, c.z + 0.9), (c.x - 0.3, -6.8, c.z + 0.7), (c.x - 0.4, -1, c.z + 0.6))


def shot08(frames):
    """'and lifting the skin into a bump.': the surface swells into domes around every hair."""
    d = skin_diagram()
    lean_hairs(d)
    for p in [d["big"]] + d["hairs"]:
        p.rotation_euler = (0, math.radians(UP), 0)
    m, mat, a, b = muscle(d, glow=1.2, lean=UP)
    m.scale = (1.25, 1.25, 1.0)
    domes(d, int(frames * 0.12), int(frames * 0.12) + 12, int(frames * 0.3))
    x = d["big_x"]
    diagram_cam(frames, (x + 1.8, -7.0, 3.2), (x + 1.3, -5.6, 2.5), (x, -0.5, 0.0))


def shot12(frames):
    """'the bumps barely help,': bumps up, short hairs standing, but the cold air flows straight over."""
    d = skin_diagram()
    for p in [d["big"]] + d["hairs"]:
        p.rotation_euler = (0, math.radians(UP), 0)
    domes(d)
    cold_air(frames, n=24, x0=-6, x1=6, y=(-0.9, 0.9), z=(0.35, 1.4), length=1.6, radius=0.02, seed=6, speed=1.3)
    diagram_cam(frames, (0.0, -8.5, 2.4), (0.0, -7.0, 1.9), (0, 0, 0.3))


# ---------------------------------------------------------------- 9, 11: the cat (real model)
def cat_stage(light=(0, 0, 0.2), scale=0.4):
    stage.cyclorama(color=k1.CUTAWAY_BLUE)
    stage.studio_lights(target=light, scale=scale)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.3)


def shot09(frames):
    """'For furry animals, this traps a thick layer of warm air,': close on the cat's back, a warm orange
    layer glows inside the fur while cold blue air streams over it."""
    cat_stage()
    cat = load_cat()
    shell = cat.copy()
    shell.data = cat.data.copy()
    bpy.context.scene.collection.objects.link(shell)
    shell.name = "WarmAir"
    xray.assign(shell, xray.glow("WarmAirMat", WARM, strength=2.5, alpha=0.3))
    sol = shell.modifiers.new("Puff", "DISPLACE")
    sol.mid_level = 0.0
    anim.keys(sol, "strength", [(int(frames * 0.15), 0.0), (int(frames * 0.5), 0.018)])
    top = max(v.co.z for v in cat.data.vertices)
    cold_air(frames, n=16, x0=-0.5, x1=0.5, y=(-0.12, 0.12), z=(top + 0.03, top + 0.1), length=0.14,
             radius=0.0018, seed=7, speed=0.12)
    xs = [(cat.matrix_world @ v.co).x for v in cat.data.vertices]
    look = Vector(((min(xs) + max(xs)) / 2, 0, top * 0.7))  # centred on the whole cat (head was cut off)
    diagram_cam(frames, tuple(look + Vector((0.05, -1.25, 0.2))), tuple(look + Vector((0.04, -1.0, 0.15))), tuple(look))


def shot11(frames):
    """'But since humans lost most of their fur,': the woman stands beside the furry cat."""
    cat_stage(light=(0, 0, 0.8), scale=0.7)
    body, rig = character.build_character("woman", location=(0.25, 0, 0))
    character.relax_arms(rig, degrees=ARMS_DEG)
    cat = load_cat()
    cat.location = (-0.45, -0.1, 0)
    cat.rotation_euler = (0, 0, math.radians(-15))
    s, e = (-0.1, -3.6, 0.95), (-0.05, -3.0, 0.85)
    diagram_cam(frames, s, e, (-0.05, 0, 0.75), (-0.05, 0, 0.72), lens=40)


SHOTS = {1: shot01, 2: shot02, 3: shot03, 4: shot04, 5: shot05, 6: shot06, 7: shot07, 8: shot08, 9: shot09,
         10: shot10, 11: shot11, 12: shot12, 13: shot13}


def build(n, frames, quality="final"):
    k1.clear()
    common.setup_render("CYCLES", samples=48)
    SHOTS[n](frames)
    anim.shot_render_settings(frames, quality=quality)
