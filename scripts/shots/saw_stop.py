"""Video 12: 'The Saw That Refuses To Cut Fingers' (saw_stop): single-set garage workshop (lib/world.py).

ONE scene: a bright garage workshop in daylight. A generic table saw (built here in code: no brand, a blade
that spins, stops and drops, a brake cartridge with pawl, spring and fuse wire for the x-ray) stands at the
origin. The dad (the man, safety glasses) works it from -X, facing +X (his left = +Y). The recurring kid
(purple tee, oversized goggles) stands on a little step stool on the far side (+Y), facing the saw, so a camera
from -Y sees the dad in 3/4 and the kid's face behind the saw.

Story (see script.json): finger touches the blade -> CLUNK, blade drops, tiny nick. The signal (blue sparkles
on the teeth + a meter above the saw), wood keeps it steady, the hand (a "bag of salty water" gag) soaks it up
-> the saw panics (cartoon eyes) -> x-ray: current melts the wire, the spring slams the aluminum pawl into the
teeth, a stopwatch reads 0.005 s, the blade drops. Hot dog test, the spent brake + blade float up, price tag
vs PRICELESS finger, 4,000 a year counter, and the kid eats the tested hot dog.

Improves on yawn (PLAN.md notes): the x-ray is on the SAW (an object), not a ghost person, and short; faces get
close-ups on reaction beats; glows stay small; a new bright set.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from lib import anim, character, common, fx, limb, xray
from shots import ear_water as ew
from shots import sneeze
from shots import yawn as yw

FWD = Vector((1, 0, 0))            # the dad faces +X
LEFT = Vector((0, 1, 0))           # the dad's left
UP = Vector((0, 0, 1))
YELLOW = (1.0, 0.82, 0.18)
MAGENTA = (1.0, 0.15, 0.75)
RED = (1.0, 0.12, 0.06)
BLUE = (0.3, 0.75, 1.0)
GREEN = (0.3, 1.0, 0.4)

TABLE_Z = 0.88                     # saw table top
BLADE_C = Vector((0.0, 0.0, 0.815))  # arbor centre; the blade spins in the XZ plane (axis Y)
BLADE_R = 0.127                    # 10-inch blade
DROP = 0.115                       # how far the arbor drops when the brake fires
TEETH = 40
DAD_AT = Vector((-0.66, 0.11, 0.0))
KID_AT = Vector((-0.02, 0.64, 0.0))
KID_TURN = -24.0                   # degrees: the kid (fit pose faces -Y) turned to look toward the dad's hands
STOOL_H = 0.18

FACE = {"eyeWideLeft", "eyeWideRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight", "jawOpen",
        "mouthSmileLeft", "mouthSmileRight", "eyeSquintLeft", "eyeSquintRight", "eyeBlinkLeft", "eyeBlinkRight",
        "mouthPressLeft", "mouthPressRight", "browDownLeft", "browDownRight", "cheekPuff", "mouthFunnel",
        "eyeLookDownLeft", "eyeLookDownRight", "mouthRollLower", "noseSneerLeft", "noseSneerRight",
        "mouthFrownLeft", "mouthFrownRight", "mouthPucker", "cheekSquintLeft", "cheekSquintRight"}


def _log(msg):
    print(f"[saw_stop] {msg}", flush=True)


def face(**units):
    """Full face-unit dict (every unit of this video, 0 unless given)."""
    d = {k: 0.0 for k in FACE}
    d.update(units)
    return d


def face_of(base, **extra):
    d = face(**base)
    d.update(extra)
    return d


FOCUS = {"browDownLeft": 0.35, "browDownRight": 0.35, "mouthPressLeft": 0.3, "mouthPressRight": 0.3,
         "eyeSquintLeft": 0.2, "eyeSquintRight": 0.2}
SHOCK = {"eyeWideLeft": 0.9, "eyeWideRight": 0.9, "browInnerUp": 0.8, "browOuterUpLeft": 0.7,
         "browOuterUpRight": 0.7, "jawOpen": 0.35, "mouthFunnel": 0.25}
RELIEF = {"mouthSmileLeft": 0.45, "mouthSmileRight": 0.45, "browInnerUp": 0.35, "eyeSquintLeft": 0.25,
          "eyeSquintRight": 0.25}
SIGH = {"eyeBlinkLeft": 0.85, "eyeBlinkRight": 0.85, "mouthFrownLeft": 0.35, "mouthFrownRight": 0.35,
        "browInnerUp": 0.5}
STARE = {"eyeWideLeft": 0.6, "eyeWideRight": 0.6, "mouthPressLeft": 0.4, "mouthPressRight": 0.4,
         "browDownLeft": 0.2, "browDownRight": 0.2}
SCARED = {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0, "noseSneerLeft": 0.5, "noseSneerRight": 0.5,
          "mouthPressLeft": 0.6, "mouthPressRight": 0.6, "cheekSquintLeft": 0.6, "cheekSquintRight": 0.6}
PEEK = {"eyeWideLeft": 0.5, "eyeWideRight": 0.5, "browInnerUp": 0.6, "mouthFunnel": 0.3}
SERIOUS = {"mouthPressLeft": 0.55, "mouthPressRight": 0.55, "browDownLeft": 0.3, "browDownRight": 0.3}
HAPPY = {"mouthSmileLeft": 0.8, "mouthSmileRight": 0.8, "cheekSquintLeft": 0.5, "cheekSquintRight": 0.5,
         "eyeSquintLeft": 0.35, "eyeSquintRight": 0.35}
CHEW = {"cheekPuff": 0.55, "mouthSmileLeft": 0.5, "mouthSmileRight": 0.5, "mouthPressLeft": 0.3,
        "mouthPressRight": 0.3, "eyeSquintLeft": 0.4, "eyeSquintRight": 0.4}


# ================================================================ materials
def principled(name, color, metal=0.0, rough=0.5, emit=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


XR_FACS = []                       # every saw-body material's x-ray mix input (keyed together)


def xr_material(name, color, metal=0.0, rough=0.5, coat=0.0):
    """Solid saw material that can fade to light-blue glass (the saw x-ray): Mix(solid, glass) by a keyed Fac."""
    m = principled(name, color, metal, rough, coat=coat)
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    solid = nt.nodes["Principled BSDF"]
    fres = nt.nodes.new("ShaderNodeLayerWeight")
    fres.inputs["Blend"].default_value = 0.35
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.55, 0.85, 1.0, 1)
    ramp = nt.nodes.new("ShaderNodeMath")
    ramp.operation = "MULTIPLY_ADD"
    ramp.inputs[1].default_value = 2.6
    ramp.inputs[2].default_value = 0.08
    nt.links.new(fres.outputs["Facing"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], emit.inputs["Strength"])
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.8, 0.93, 1.0, 1)
    glass = nt.nodes.new("ShaderNodeMixShader")
    alpha = nt.nodes.new("ShaderNodeMath")
    alpha.operation = "MULTIPLY_ADD"
    alpha.inputs[1].default_value = 0.55
    alpha.inputs[2].default_value = 0.12
    nt.links.new(fres.outputs["Facing"], alpha.inputs[0])
    nt.links.new(alpha.outputs[0], glass.inputs["Fac"])
    nt.links.new(trans.outputs[0], glass.inputs[1])
    nt.links.new(emit.outputs[0], glass.inputs[2])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.0
    nt.links.new(solid.outputs[0], mix.inputs[1])
    nt.links.new(glass.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    XR_FACS.append(mix.inputs["Fac"])
    return m


def keep(o, parent):
    """parent_keep with a fresh matrix_world (a just-created object's matrix_world is stale until an update)."""
    bpy.context.view_layer.update()
    yw.parent_keep(o, parent)


def _prim(name, fill, loc=(0, 0, 0), smooth=False):
    """A primitive built with bmesh and linked like the bpy.ops adders do (active collection, selected, active).
    bpy.ops primitives cost ~0.2 s each in a big scene (undo push + full update): 208 balls were 46 s of the
    soda_tab build (2026-12-15). Same vertices, faces and UVs as the ops versions."""
    import bmesh
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    fill(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = tuple(loc)
    vl = bpy.context.view_layer
    for x in vl.objects.selected:
        x.select_set(False)
    o.select_set(True)
    vl.objects.active = o
    return o


def box(name, lo, hi, mat, parent=None, bevel=0.0):
    import bmesh
    lo, hi = Vector(lo), Vector(hi)
    size = hi - lo

    def fill(bm):
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        for v in bm.verts:
            v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z))
    o = _prim(name, fill, (lo + hi) / 2)
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 3
        bv.limit_method = "ANGLE"
    o.data.materials.append(mat)
    if parent is not None:
        keep(o, parent)
    return o


def cyl(name, r, depth, loc, axis, mat, verts=48, parent=None):
    import bmesh
    rot = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()

    def fill(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r,
                              depth=depth, calc_uvs=True)
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    o = _prim(name, fill, loc, smooth=True)
    o.rotation_mode = "QUATERNION"                          # as the ops version left it (identity, applied)
    o.data.materials.append(mat)
    if parent is not None:
        keep(o, parent)
    return o


def ball(name, r, loc, mat, parent=None, seg=24):
    import bmesh

    def fill(bm):
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r, calc_uvs=True)
    o = _prim(name, fill, loc, smooth=True)
    o.data.materials.append(mat)
    if parent is not None:
        keep(o, parent)
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = tuple(loc)
    if parent is not None:
        keep(e, parent)
    return e


def _cached_import(src):
    """Objects of a glTF/GLB, appended from a .blend cache (assets/_cache/blend) that is written on the first import:
    appending is several times faster than the glTF importer (2026-12-17, user asked why scene builds are slow).
    The cache name carries the source's size and mtime, so a changed model is imported again."""
    import hashlib
    st_ = os.stat(src)
    tag = hashlib.md5(f"{os.path.abspath(src)}|{st_.st_size}|{int(st_.st_mtime)}".encode()).hexdigest()[:12]
    cdir = os.path.join(common.ROOT, "assets", "_cache", "blend")
    cache = os.path.join(cdir, f"{os.path.splitext(os.path.basename(os.path.dirname(src)))[0]}_{tag}.blend")
    if os.path.exists(cache):
        with bpy.data.libraries.load(cache, link=False) as (src_d, dst_d):
            dst_d.objects = list(src_d.objects)
        new = [o for o in dst_d.objects if o is not None]
        for o in new:
            bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        return new
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=src)
    new = [o for o in bpy.data.objects if o not in before]
    try:
        os.makedirs(cdir, exist_ok=True)
        bpy.data.libraries.write(cache, set(new), path_remap="ABSOLUTE", fake_user=False, compress=False)
    except Exception as e:                                   # a cache miss only costs time
        print(f"[import_any] cache write failed: {e}", flush=True)
    return new


def import_any(path_parts, name):
    """Import a glTF/GLB (through common.asset so credits are tracked) under one root empty."""
    new = _cached_import(common.asset(*path_parts))
    root = empty(name)
    for o in new:
        if o.parent is None:
            keep(o, root)
    meshes = [o for o in new if o.type == "MESH"]
    return root, meshes


def place_prop(folder, name, loc, rot_z=0.0, scale=1.0, drop=None):
    """A Poly Haven prop (real-world scale) standing on its base at loc, turned rot_z degrees."""
    root, meshes = import_any(("models", "polyhaven", folder, f"{folder}_2k.gltf"), name)
    for o in meshes:                                 # Poly Haven 'Icosphere' helpers etc. are not part of the prop
        if o.name.lower().startswith("icosphere"):
            o.hide_render = True
    vis = [o for o in meshes if not o.hide_render]
    root.scale = (scale,) * 3
    root.rotation_euler = (0, 0, math.radians(rot_z))
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(vis)
    root.location += Vector(loc) - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bpy.context.view_layer.update()
    return root, vis


# ================================================================ the room
def pegboard_mat():
    m = bpy.data.materials.new("Pegboard")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 40.0
    vor.inputs["Randomness"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (0.08, 0.06, 0.05, 1)
    ramp.color_ramp.elements[1].position = 0.17
    ramp.color_ramp.elements[1].color = (0.62, 0.44, 0.27, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def concrete_mat():
    m = bpy.data.materials.new("Concrete")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.75
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 3.0
    n.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.26, 0.25, 0.24, 1)
    ramp.color_ramp.elements[1].color = (0.36, 0.35, 0.33, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def build_room():
    sc = bpy.context.scene
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.45)
    floor = box("Floor", (-5, -5, -0.02), (5, 5, 0.0), concrete_mat())
    wall = principled("Wall", (0.62, 0.66, 0.7), rough=0.85)
    box("BackWall", (-4.5, 2.3, 0), (4.5, 2.36, 3.2), wall)
    box("LeftWall", (-3.2, -3, 0), (-3.14, 2.36, 3.2), wall)
    box("RightWall", (3.14, -3, 0), (3.2, 2.36, 3.2), wall)
    box("Ceiling", (-4.5, -3.2, 3.2), (4.5, 2.36, 3.25), principled("Ceiling", (0.9, 0.9, 0.88), rough=0.9))
    box("Skirting", (-4.5, 2.27, 0), (4.5, 2.3, 0.12), principled("Skirt", (0.3, 0.32, 0.35), rough=0.6))
    # big daylight window on the back wall (right of the pegboard): emissive "outside" + white frame
    box("WindowSky", (1.0, 2.28, 1.0), (2.6, 2.29, 2.3), principled("Sky", (0.75, 0.88, 1.0), emit=1.4))
    frame_m = principled("WinFrame", (0.95, 0.95, 0.93), rough=0.4)
    for lo, hi in (((0.95, 2.24, 0.95), (2.65, 2.3, 1.0)), ((0.95, 2.24, 2.3), (2.65, 2.3, 2.35)),
                   ((0.95, 2.24, 0.95), (1.0, 2.3, 2.35)), ((2.6, 2.24, 0.95), (2.65, 2.3, 2.35)),
                   ((1.78, 2.25, 1.0), (1.82, 2.29, 2.3))):
        box("WinFrame", lo, hi, frame_m)
    pb = box("Pegboard", (-2.3, 2.26, 1.0), (0.7, 2.28, 2.25), pegboard_mat())
    pb.data.materials[0] = pb.data.materials[0]
    # tools hanging on the pegboard (Poly Haven CC0)
    for folder, loc, rz, rx in (("cross_pein_hammer", (-1.9, 2.22, 1.55), 0, 0),
                                ("pipe_wrench", (-1.55, 2.22, 1.6), 0, 0),
                                ("screwdrivers_02", (-1.15, 2.22, 1.62), 0, 90)):
        r, ms = place_prop(folder, folder, loc, rot_z=rz)
        if rx:
            r.rotation_euler.x = math.radians(rx)
            bpy.context.view_layer.update()
            mn, mx = yw.bounds(ms)
            r.location += Vector(loc) - (mn + mx) / 2
    # wooden workbench at the back wall with a tool chest on it; tool cart + drill press; shelves; boxes
    place_prop("wooden_table_02", "Workbench", (-1.15, 1.9, 0.0))
    place_prop("metal_tool_chest", "ToolChest", (-1.45, 1.92, 0.8), rot_z=180)
    place_prop("tool_cart", "ToolCart", (0.35, 1.88, 0.0), rot_z=180, scale=0.85)
    place_prop("drill_press_01", "DrillPress", (0.55, 1.9, 0.82), rot_z=200)
    place_prop("painted_wooden_shelves", "Shelves", (2.85, 1.95, 0.0), rot_z=180)
    place_prop("cardboard_box_01", "Box1", (2.2, 1.9, 0.0), rot_z=12)
    place_prop("cardboard_box_01", "Box2", (2.25, 1.88, 0.34), rot_z=-8, scale=0.8)
    for x in (-0.9, 0.9):
        r, ms = place_prop("hanging_industrial_lamp", f"Lamp{x}", (x, 0.3, 2.05))
    # lights: daylight through the window + a soft camera-side key + warm fill
    common.add_area_light((1.8, 2.0, 1.7), (0.0, 0.0, 0.9), power=450, size=1.6, color=(1.0, 0.97, 0.92),
                          name="WindowLight")
    common.add_area_light((-0.6, -2.2, 2.4), (0.0, 0.3, 1.0), power=380, size=2.2, color=(1.0, 0.95, 0.88),
                          name="Key")
    common.add_area_light((2.2, -1.2, 1.8), (-0.3, 0.4, 1.1), power=140, size=2.0, color=(1.0, 0.86, 0.7),
                          name="WarmFill")
    common.add_area_light((0.0, 0.0, 2.9), (0.0, 0.0, 0.0), power=260, size=2.5, name="TopSoft")
    return floor


# ================================================================ the saw
def blade_mesh(name, r=BLADE_R, n=TEETH, gullet=0.013):
    """A flat saw-blade outline (teeth leaning into the spin) in the XZ plane, centred at the origin."""
    pts = []
    d = 2 * math.pi / n
    for i in range(n):
        a = i * d
        for k, rr in ((0.0, r - gullet * 0.55), (0.62, r), (0.7, r - 0.003), (0.86, r - gullet)):
            ang = a + k * d
            pts.append((rr * math.cos(ang), rr * math.sin(ang)))
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0.0, z)) for x, z in pts]
    bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    return me


def build_saw(sc):
    S = {}
    paint = xr_material("SawPaint", (0.02, 0.1, 0.28), rough=0.35, coat=0.4)
    iron = xr_material("SawTop", (0.2, 0.21, 0.23), metal=0.3, rough=0.6)
    alu = xr_material("SawAlu", (0.78, 0.79, 0.8), metal=0.9, rough=0.25)
    black = xr_material("SawBlack", (0.03, 0.03, 0.035), rough=0.45)
    root = empty("Saw")
    S["body"] = [
        box("Cabinet", (-0.27, -0.27, 0.07), (0.27, 0.27, 0.85), paint, root, bevel=0.01),
        box("Base", (-0.31, -0.31, 0.0), (0.31, 0.31, 0.08), black, root, bevel=0.006),
        box("Top", (-0.42, -0.36, 0.85), (0.42, 0.36, TABLE_Z), iron, root, bevel=0.003),
        box("Fence", (-0.42, 0.2, TABLE_Z), (0.42, 0.25, TABLE_Z + 0.065), alu, root, bevel=0.004),
        box("FenceHead", (-0.48, 0.17, 0.8), (-0.42, 0.28, TABLE_Z + 0.065), black, root, bevel=0.005),
        box("FrontRail", (-0.46, -0.4, 0.8), (-0.42, 0.42, 0.85), alu, root, bevel=0.004),
        box("ThroatPlate", (-0.17, -0.04, TABLE_Z - 0.002), (0.17, 0.04, TABLE_Z + 0.0008),
            xr_material("Plate", (0.85, 0.62, 0.08), rough=0.4), root),
        box("Slot", (-0.16, -0.0035, TABLE_Z + 0.0002), (0.16, 0.0035, TABLE_Z + 0.0011),
            principled("SlotBlack", (0.01, 0.01, 0.01)), root),
        box("RivingKnife", (0.07, -0.0012, 0.83), (0.16, 0.0012, 0.955), alu, root, bevel=0.002),
    ]
    # operator side (-X): power paddle + height wheel; camera side (-Y): a second wheel
    S["body"] += [box("Paddle", (-0.3, -0.14, 0.7), (-0.27, -0.04, 0.78), principled("Paddle", (0.85, 0.08, 0.06), rough=0.4), root, bevel=0.005)]
    for nm, loc, ax in (("WheelFront", (-0.29, 0.1, 0.55), (1, 0, 0)), ("WheelSide", (0.0, -0.29, 0.5), (0, 1, 0))):
        wheel = ew.torus(nm, 0.07, 0.008, loc, ax, black)
        keep(wheel, root)
        S["body"].append(wheel)
    # status light (green -> red when it panics)
    S["light_mat"] = principled("StatusLight", GREEN, emit=4.0)
    S["light"] = ball("StatusLight", 0.014, (-0.12, -0.275, 0.78), S["light_mat"], root)

    # ---- arbor: pivot (drops) -> spinner (rotates about Y) -> sharp blade + teeth sparkles; blur disc on arbor
    arbor = empty("Arbor", BLADE_C, root)
    spin = empty("Spinner", BLADE_C, arbor)
    steel = principled("BladeSteel", (0.55, 0.56, 0.6), metal=1.0, rough=0.22)
    blade = bpy.data.objects.new("Blade", blade_mesh("Blade"))
    sc.collection.objects.link(blade)
    blade.location = BLADE_C
    blade.data.materials.append(steel)
    sol = blade.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0028, 0.0
    keep(blade, spin)
    tip_m = principled("Carbide", (0.18, 0.18, 0.2), metal=0.7, rough=0.35)
    for i in range(TEETH):                               # carbide tips (make the teeth read)
        a = (i + 0.62) * 2 * math.pi / TEETH
        p = BLADE_C + Vector((math.cos(a), 0, math.sin(a))) * (BLADE_R - 0.002)
        t = box(f"Tip.{i}", p - Vector((0.0025, 0.0021, 0.0025)), p + Vector((0.0025, 0.0021, 0.0025)), tip_m)
        keep(t, spin)
    hub = cyl("Hub", 0.03, 0.012, BLADE_C, (0, 1, 0), principled("Nut", (0.4, 0.4, 0.42), metal=1, rough=0.3))
    keep(hub, spin)
    cyl("Washer", 0.05, 0.005, BLADE_C, (0, 1, 0), principled("Washer", (0.62, 0.62, 0.64), metal=1, rough=0.3),
        parent=spin)
    # the blur disc: what a 4000 rpm blade looks like to a camera (motion blur is off on most frames)
    bm = principled("BladeBlur", (0.42, 0.43, 0.47), metal=0.9, rough=0.3)
    nt = bm.node_tree
    out, bs = nt.nodes["Material Output"], nt.nodes["Principled BSDF"]
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / BLADE_R, 1 / BLADE_R, 1 / BLADE_R)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")         # 1 at the centre -> 0 at the rim: teeth zone see-through
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.6, 0.6, 0.6, 1)
    els[1].position, els[1].color = 0.06, (0.75, 0.75, 0.75, 1)
    e2 = els.new(0.6)
    e2.color = (0.97, 0.97, 0.97, 1)
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(bs.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    bm.surface_render_method = "BLENDED"
    blur = cyl("BladeBlur", BLADE_R - 0.001, 0.0024, BLADE_C, (0, 1, 0), bm, verts=96)
    keep(blur, arbor)
    rim = ew.torus("BlurRim", BLADE_R - 0.004, 0.0035, BLADE_C, (0, 1, 0),
                   principled("BlurRim", (0.2, 0.2, 0.22), metal=0.8, rough=0.5))
    keep(rim, arbor)
    S.update(root=root, arbor=arbor, spin=spin, blade=blade, blur=[blur, rim], sharp=[blade, hub] +
             [c for c in spin.children if c.name.startswith(("Tip.", "Washer"))])

    # ---- brake cartridge at the back of the blade, under the table (only seen in the x-ray)
    hit = BLADE_C + Vector((math.cos(math.radians(-28)), 0, math.sin(math.radians(-28)))) * (BLADE_R + 0.004)
    cart = empty("Cartridge", hit, root)
    cart.rotation_euler = (0, math.radians(-28 - 90 + 180), 0)   # its local +Z points at the blade centre
    bpy.context.view_layer.update()
    cm = principled("CartridgeCase", (0.95, 0.5, 0.08), rough=0.45, coat=0.3)
    # case (open toward the blade), built in cartridge space: +Z toward the blade, X along the blade tangent
    case = box("Case", (-0.035, -0.022, -0.16), (0.035, 0.022, -0.035), cm)
    case_glass = xr_material("CaseGlass", (0.95, 0.5, 0.08), rough=0.45)
    case.data.materials[0] = case_glass
    for o in (case,):
        o.parent = cart
        o.matrix_parent_inverse.identity()
    pawl_m = principled("Pawl", (0.82, 0.84, 0.86), metal=1.0, rough=0.28)
    pawl = box("Pawl", (-0.03, -0.012, -0.05), (0.03, 0.012, -0.012), pawl_m)
    pawl.parent = cart
    pawl.matrix_parent_inverse.identity()
    # spring: a helix from the case bottom up to the pawl (squashed; it extends when the wire lets go)
    spring_m = xray.glow("Spring.glow", YELLOW, strength=0.0, alpha=0.0)
    spring_solid = principled("SpringSteel", (0.75, 0.72, 0.6), metal=1, rough=0.3)
    cu = bpy.data.curves.new("SpringCu", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.0022
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    turns, n = 7, 7 * 16
    sp.points.add(n)
    for i in range(n + 1):
        a = i / 16 * 2 * math.pi
        sp.points[i].co = (0.014 * math.cos(a), 0.014 * math.sin(a), -0.15 + 0.1 * i / n, 1)
    spring = bpy.data.objects.new("Spring", cu)
    sc.collection.objects.link(spring)
    spring.data.materials.append(spring_solid)
    spring.data.materials.append(spring_m)
    spring.parent = cart
    spring.matrix_parent_inverse.identity()
    # fuse wire: a thin wire across the case holding the pawl back (glows magenta, then melts in two)
    wire_m = xray.glow("Wire.glow", MAGENTA, strength=0.0, alpha=0.0)
    wires = []
    for i, sgn in enumerate((-1, 1)):
        w_ = cyl(f"Wire.{i}", 0.0012, 0.03, (sgn * 0.015, 0, -0.06), (1, 0, 0),
                 principled(f"WireCopper.{i}", (0.85, 0.45, 0.2), metal=1, rough=0.3))
        w_.data.materials.append(wire_m)
        w_.parent = cart
        w_.matrix_parent_inverse.identity()
        wires.append(w_)
    S.update(cart=cart, case=case, pawl=pawl, spring=spring, spring_glow=spring_m, wires=wires, wire_glow=wire_m,
             hit=hit)
    S["body"].append(case)
    return S


def spin_keys(S, segments):
    """segments = [(f0, f1, deg_per_frame)]: the spinner turns at that rate between f0 and f1 (constant speed)."""
    sp = S["spin"]
    sp.rotation_mode = "XYZ"
    ang = 0.0
    sp.rotation_euler = (0, 0, 0)
    sp.keyframe_insert("rotation_euler", index=1, frame=1)
    last = 1
    for f0, f1, rate in segments:
        if f0 > last:
            sp.rotation_euler = (0, math.radians(ang), 0)
            sp.keyframe_insert("rotation_euler", index=1, frame=f0)
        ang += rate * (f1 - f0)
        sp.rotation_euler = (0, math.radians(ang), 0)
        sp.keyframe_insert("rotation_euler", index=1, frame=f1)
        last = f1
    anim.set_interpolation(sp, "LINEAR", "rotation_euler")


# ================================================================ fx
def sparkles(S, n=26, seed=3):
    """Blue signal sparkles riding the teeth (children of the spinner, so they travel with the blade)."""
    random.seed(seed)
    mat = xray.glow("Spark.mat", BLUE, strength=7.0, alpha=0.95)
    out = []
    for i in range(n):
        a = i / n * 2 * math.pi + random.uniform(-0.05, 0.05)
        p = BLADE_C + Vector((math.cos(a), random.choice((-1, 1)) * 0.0025, math.sin(a))) * 1.0
        p = BLADE_C + (p - BLADE_C).normalized() * (BLADE_R + 0.001)
        p.y = random.choice((-0.0024, 0.0024))
        s = ball(f"Spark.{i}", 0.0032, p, mat, parent=S["spin"], seg=8)
        out.append(s)
        ph = random.randint(0, 12)
        ks = [(f, ((1.4 if (f + ph) % 12 < 4 else 0.5),) * 3) for f in range(1, 2400, 4)]
        anim.keys(s, "scale", ks)
    return out, mat


def meter(loc, cam_dir, w=0.36, h=0.17):
    """A floating signal meter: dark glass panel, glowing frame, a scrolling line (shader) that can drop.
    Returns (root, keys dict): 'drop' 0..1 (line dips and turns red), 'phase' scroll."""
    root = empty("Meter", loc)
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = Vector(cam_dir).normalized().to_track_quat("Z", "Y")
    bpy.ops.mesh.primitive_plane_add(size=1)
    panel = bpy.context.active_object
    panel.name = "MeterPanel"
    panel.scale = (w, h, 1)
    bpy.ops.object.transform_apply(scale=True)
    keep(panel, root)
    panel.parent, panel.matrix_parent_inverse = root, Matrix.Identity(4)
    panel.location = (0, 0, 0)
    panel.rotation_euler = (0, 0, 0)
    m = bpy.data.materials.new("MeterLine")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])

    def node(op, a=None, b=None, va=None, vb=None):
        n_ = nt.nodes.new("ShaderNodeMath")
        n_.operation = op
        for i, (lnk, val) in enumerate(((a, va), (b, vb))):
            if lnk is not None:
                nt.links.new(lnk, n_.inputs[i])
            elif val is not None:
                n_.inputs[i].default_value = val
        return n_.outputs[0]
    phase = nt.nodes.new("ShaderNodeValue")
    phase.name = "phase"
    drop = nt.nodes.new("ShaderNodeValue")
    drop.name = "drop"
    x, y = sep.outputs["X"], sep.outputs["Y"]
    wave = node("SINE", node("ADD", node("MULTIPLY", x, None, vb=46.0), phase.outputs[0]))
    wave2 = node("SINE", node("ADD", node("MULTIPLY", x, None, vb=17.0), node("MULTIPLY", phase.outputs[0], None, vb=0.6)))
    line = node("ADD", node("MULTIPLY", wave, None, vb=0.05), node("MULTIPLY", wave2, None, vb=0.025))
    # the drop: the right part of the trace (the newest) falls by 0.3 * drop
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.interpolation_type = "SMOOTHSTEP"
    nt.links.new(x, ramp.inputs["Value"])
    ramp.inputs["From Min"].default_value = 0.55
    ramp.inputs["From Max"].default_value = 0.72
    dip = node("MULTIPLY", ramp.outputs["Result"], drop.outputs[0])
    centre = node("SUBTRACT", node("ADD", line, None, vb=0.55), node("MULTIPLY", dip, None, vb=0.32))
    dist = node("ABSOLUTE", node("SUBTRACT", y, centre))
    core = node("LESS_THAN", dist, None, vb=0.028)
    halo = node("MULTIPLY", node("LESS_THAN", dist, None, vb=0.08), None, vb=0.3)
    border = node("MAXIMUM", node("GREATER_THAN", node("ABSOLUTE", node("SUBTRACT", x, None, vb=0.5)), None, vb=0.485),
                  node("GREATER_THAN", node("ABSOLUTE", node("SUBTRACT", y, None, vb=0.5)), None, vb=0.47))
    glow_amt = node("MAXIMUM", node("ADD", core, halo), border)
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs["A"].default_value = (*BLUE, 1)
    col.inputs["B"].default_value = (*RED, 1)
    nt.links.new(drop.outputs[0], col.inputs["Factor"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col.outputs["Result"], em.inputs["Color"])
    nt.links.new(node("MULTIPLY", glow_amt, None, vb=5.0), em.inputs["Strength"])
    bg = nt.nodes.new("ShaderNodeEmission")
    bg.inputs["Color"].default_value = (0.02, 0.05, 0.12, 1)
    bg.inputs["Strength"].default_value = 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    bgmix = nt.nodes.new("ShaderNodeMixShader")
    bgmix.inputs["Fac"].default_value = 0.75
    nt.links.new(tr.outputs[0], bgmix.inputs[1])
    nt.links.new(bg.outputs[0], bgmix.inputs[2])
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(bgmix.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    panel.data.materials.append(m)
    label = ew.facing_text("MeterLabel", "SIGNAL", (0, 0, 0), (0, 0, 1), 0.035, color=BLUE, strength=5.0)
    label.parent, label.matrix_parent_inverse = root, Matrix.Identity(4)
    label.location = (0, h / 2 + 0.03, 0.002)
    label.rotation_quaternion = (1, 0, 0, 0)
    return root, {"phase": phase.outputs[0], "drop": drop.outputs[0]}


def socket_keys(sock, keys, interp="BEZIER"):
    for f, v in keys:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)


def sausage(name, length=0.15, r=0.0115):
    """A hot dog: a slightly bent capsule with a glossy, subsurface sausage skin (procedural)."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=24)
    o = bpy.context.active_object
    o.name = name
    me = o.data
    for v in me.vertices:                                # stretch the sphere into a capsule along X
        x = v.co.x
        v.co.x = x + (length / 2 - r) * (1 if x > 0 else -1) if abs(x) > 1e-6 else 0.0
    for v in me.vertices:                                # a gentle banana bend
        v.co.z += 0.9 * (v.co.x / length) ** 2 * 0.03
    bpy.ops.object.shade_smooth()
    m = principled(name + ".mat", (0.62, 0.2, 0.11), rough=0.32)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.35
    b.inputs["Subsurface Radius"].default_value = (0.01, 0.004, 0.003)
    b.inputs["Coat Weight"].default_value = 0.4
    o.data.materials.append(m)
    return o


def goggles(name, head_fr, centre, width, depth, tint=(0.75, 0.92, 1.0)):
    """Safety goggles: a curved clear band in front of the eyes + a strap ring, following the head bone."""
    bpy.ops.mesh.primitive_cylinder_add(radius=depth, depth=width * 0.42, vertices=48, end_fill_type="NOTHING")
    o = bpy.context.active_object
    o.name = name
    bm_ = bmesh.new()
    bm_.from_mesh(o.data)
    bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.co.y > depth * 0.05], context="VERTS")
    bm_.to_mesh(o.data)
    bm_.free()
    o.scale = (width / (2 * depth), 1, 1)
    o.location = Vector(centre) + Vector((0, depth * 0.7, 0))
    lens = principled(name + ".lens", tint, rough=0.05)
    b = lens.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.92
    b.inputs["IOR"].default_value = 1.2
    o.data.materials.append(lens)
    sol = o.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.003
    bpy.ops.object.shade_smooth()
    rim = principled(name + ".rim", (0.15, 0.17, 0.2), rough=0.5)
    edge = o.modifiers.new("Rim", "WIREFRAME")
    edge.show_render = False
    o.data.materials.append(rim)
    o.parent = head_fr
    o.matrix_parent_inverse.identity()
    return o


# ================================================================ people
def head_frame(rig, name):
    return yw.bone_frame(rig, "head", name)


def tee_print(rig, text, size=0.034):
    """The channel name printed on the tee (user, 2026-12-11): flat white text shrink-wrapped onto the shirt
    (follows the cloth every frame), riding a chest-bone frame. Built at the fit pose (at the origin facing -Y)."""
    tee = next(o for o in rig.children if o.type == "MESH" and "casualsuit" in o.name)
    nk = rig.matrix_world @ rig.pose.bones["neck01"].head
    z = nk.z - 0.17
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, *_ = bpy.context.scene.ray_cast(dg, Vector((0, -1.0, z)), Vector((0, 1, 0)))
    front_y = loc.y if hit else nk.y - 0.12
    spines = [b for b in rig.pose.bones if b.name.startswith("spine")]
    bone = min(spines, key=lambda b: abs((rig.matrix_world @ b.head).z - z))
    fr = yw.bone_frame(rig, bone.name, "TeePrintFrame")
    cu = bpy.data.curves.new("TeePrint", "FONT")
    cu.body = text
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf"), check_existing=True)
    tmp = bpy.data.objects.new("TeePrint.tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    o = bpy.data.objects.new("TeePrint", me)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.pi / 2, 0, 0)                 # stand the text up, reading toward -Y
    o.location = (0, front_y - 0.004, z)
    o.modifiers.new("Tri", "TRIANGULATE")
    ss = o.modifiers.new("Dense", "SUBSURF")                # enough vertices to follow the cloth folds
    # level 2 (61k tris) looks the same as 4 (982k) even in a chest close-up, and 4 cost ~0.2 s per frame of
    # shrink-wrapping (x3 with motion blur) (2026-12-15, renders compared side by side)
    ss.subdivision_type, ss.levels, ss.render_levels = "SIMPLE", 2, 2
    sw = o.modifiers.new("OnTee", "SHRINKWRAP")
    sw.target = tee
    sw.wrap_method = "PROJECT"                              # straight onto the tee along the text normal
    sw.use_project_z = True
    sw.use_negative_direction = sw.use_positive_direction = True
    sw.offset = 0.0035
    for v in o.data.vertices:                               # start in front of the chest: no letter begins inside
        v.co.z += 0.06                                      # a fold (the text's local +Z points out of the shirt)
    m = principled("TeePrint.mat", (0.95, 0.95, 0.93), rough=0.7, emit=0.08)
    o.data.materials.append(m)
    bpy.context.view_layer.update()
    yw.parent_keep(o, fr)
    _log(f"tee print on {bone.name} at z {z:.3f}, front y {front_y:.3f}")
    return o


def build_dad():
    body, rig = character.build_character("man")
    character.load_face_units(body)
    character.arms_down(rig, degrees=6.0)
    bpy.context.view_layer.update()
    hf = head_frame(rig, "DadHead")
    hb = rig.matrix_world @ rig.pose.bones["head"].head
    eyes = hb + Vector((0, -0.085, 0.075))              # fit pose: facing -Y
    goggles("DadGlasses", hf, eyes + Vector((0, -0.02, 0.0)), 0.15, 0.085, tint=(0.9, 0.95, 1.0))
    tee_print(rig, "@WhyInsideFilms")
    rig.location = DAD_AT
    rig.rotation_euler = (0, 0, math.radians(90))     # faces +X; his left is +Y
    bpy.context.view_layer.update()
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.004, 0.0
    return body, rig, hf, eyes


def build_kid():
    body, rig = character.build_character("child")
    character.load_face_units(body)
    character.arms_down(rig, degrees=6.0)
    bpy.context.view_layer.update()
    hf = head_frame(rig, "KidHead")
    hb = rig.matrix_world @ rig.pose.bones["head"].head
    eyes = hb + Vector((0, -0.075, 0.065))
    goggles("KidGoggles", hf, eyes + Vector((0, -0.022, 0.0)), 0.165, 0.085, tint=(0.92, 0.97, 1.0))
    rig.location = KID_AT + Vector((0, 0, STOOL_H))
    rig.rotation_euler = (0, 0, math.radians(KID_TURN))
    bpy.context.view_layer.update()
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.009, 0.0
    return body, rig, hf, eyes


def bone_follow(obj, rig, bone, f_ref, f0, f1):
    yw.bake_rel(obj, rig, bone, f_ref, f0, f1)


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    XR_FACS.clear()
    build_room()
    vs = sc.view_settings
    try:
        vs.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    vs.exposure = -0.9
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, **k: w.word(word, shot=shot, **k)   # noqa: E731
    T = w.total
    cam = lambda n: Vector(w.shots[n - 1]["world_cam"]["dir"]).normalized()   # noqa: E731

    S = build_saw(sc)
    body, dad, dhf, deyes_fit = build_dad()
    kbody, kid, khf, keyes_fit = build_kid()
    place_prop("wooden_stool_02", "StepStool", KID_AT, rot_z=KID_TURN + 90)
    deyes = lambda f: yw.in_frame(dhf, deyes_fit, f)                       # noqa: E731
    keyes = lambda f: yw.in_frame(khf, keyes_fit, f)                       # noqa: E731
    kmouth_fit = keyes_fit + Vector((0, -0.01, -0.075))
    kmouth = lambda f: yw.in_frame(khf, kmouth_fit, f)                     # noqa: E731
    limb.breathe(dad, 1, T, period=100, degrees=0.9, axis=(0, 1, 0), bones=("spine01",))
    limb.breathe(kid, 1, T, period=80, degrees=1.0, axis=(0, 1, 0), phase=0.8, bones=("spine01",))

    # ---------------- key moments (frames)
    f_touch1 = W("stops", 2) - 2                         # finger meets the blade (shot 1/2)
    f_nick = W("nick", 2)
    f_soak = W("soaks", 5)                               # the finger touches in the slow-motion story
    f_panic = W("panics", 6)
    f_jolt, f_melt = W("jolt", 7), W("melts", 7)
    f_slam = W("slams", 8)
    f_five, f_yank = W("five", 9), W("yanks", 9)
    f_hot = W("hot", 11)                                 # the hot dog hits the blade
    f_scr = W("scratch", 11)
    f_eat = W("eats", 16)

    # ---------------- the blade: spin / stop / drop (3 runs: finger, story (slow-mo), hot dog)
    FAST, SLOW = 47.0, 4.0                              # deg per frame (fast reads as a blur disc)
    s3, s10 = s[3][0], s[10][0]
    spin_keys(S, [(1, f_touch1, FAST), (s3, f_soak, FAST), (f_soak, f_slam, SLOW), (s10, f_hot, FAST)])
    arb = S["arbor"]
    z0 = arb.location.z
    drops = [(f_touch1, f_touch1 + 3), (f_yank - 2, f_yank + 4), (f_hot, f_hot + 3)]
    lk = [(1, z0)]
    for a, b in drops:
        lk += [(a, z0), (b, z0 - DROP - 0.01), (b + 3, z0 - DROP)]
    lk += [(s3 - 4, z0 - DROP), (s3 + 2, z0), (s10 - 4, z0 - DROP), (s10 + 2, z0)]
    lk.sort()
    anim.keys(arb, "location", [(f, (arb.location.x, arb.location.y, z)) for f, z in lk])
    # fast = blur disc, slow / stopped = the sharp blade
    fast_windows = [(1, f_touch1), (s3, f_soak), (s10, f_hot)]
    ew.windows_hide(S["blur"], fast_windows, visible_inside=True)
    ew.windows_hide(S["sharp"], fast_windows, visible_inside=False)

    # ---------------- signal sparkles + meter (shots 3-6)
    sp_objs, sp_mat = sparkles(S)
    sneeze.hide_keys(sp_objs, [(1, True), (s3, False), (f_slam, True)])
    mroot, mk = meter(Vector((0.42, -0.15, 1.3)), cam(4))
    ms0 = W("signal", 3) - 2
    yw.pop_in(mroot, ms0, f_out=f_slam + 4)
    socket_keys(mk["phase"], [(f, f * 0.45) for f in range(1, T + 12, 12)])    # dense keys = a steady scroll
    socket_keys(mk["drop"], [(1, 0.0), (f_soak - 2, 0.0), (f_soak + 6, 1.0), (T, 1.0)])
    check = ew.facing_text("Check", "OK", Vector((0.64, -0.15, 1.3)), cam(4), 0.06, color=GREEN)
    yw.pop_in(check, W("steady", 4), f_out=s[4][1])
    # plank for the wood pass (shot 4): pushed through the spinning blade by both hands
    wood = principled("Plank", (0.78, 0.58, 0.36), rough=0.6)
    plank = box("Plank", (-0.36, -0.07, TABLE_Z), (0.24, 0.07, TABLE_Z + 0.02), wood)
    f_pk0, f_pk1 = s[4][0] - 2, s[4][1]
    anim.keys(plank, "location", [(f_pk0, (-0.22, 0, 0)), (f_pk1, (0.0, 0, 0))])
    sneeze.hide_keys([plank], [(1, True), (s3 + 2, False), (s[5][0] + 2, True)])

    # ---------------- people timeline
    turns = yw.Turns()
    # dad: lean in over the saw while reaching (spine), head down to the blade, look at finger, etc.
    lean = [(1, 0.6), (W("finger", 1) - 6, 0.6), (f_touch1 - 6, 1.0), (f_nick - 8, 0.7), (s3 + 4, 0.6),
            (s[5][0], 0.6), (f_soak - 6, 1.0), (s[9][1], 1.0), (s10 + 4, 0.7), (f_hot - 4, 1.0), (f_scr - 6, 0.3),
            (T, 0.3)]
    for bone, deg in (("spine03", 9.0), ("spine04", 7.0)):
        turns.add(dad, bone, LEFT, [(f, deg * k) for f, k in lean])     # + about his left = forward
    look = [(1, 14), (f_nick - 10, 14), (f_nick, 4), (s3 + 2, 14), (f_scr - 6, 14), (f_scr + 4, -2),
            (s[15][0], -2), (f_eat - 14, 0), (T, 0)]
    for bone, k in (("neck01", 0.45), ("head", 0.55)):
        turns.add(dad, bone, LEFT, [(f, d * k) for f, d in look])
    # dad turns his head to the kid at the end (his left = +Y: turn about UP positive)
    side = [(1, 0), (f_eat - 18, 0), (f_eat - 6, 32), (T, 32)]
    for bone, k in (("neck01", 0.4), ("head", 0.6)):
        turns.add(dad, bone, UP, [(f, d * k) for f, d in side])
    # kid: nods seriously on 'volunteers twice'; tips head back to bite
    f_tw = W("twice", 10)
    nod = [(1, 0), (f_tw - 8, 0), (f_tw, 14), (f_tw + 7, 0), (f_tw + 13, 12), (f_tw + 20, 0), (T, 0)]
    for bone, k in (("neck01", 0.45), ("head", 0.55)):
        turns.add(kid, bone, LEFT, [(f, d * k) for f, d in nod])
    turns.flush()

    character.face_keys(body, [(1, face(**FOCUS)), (f_touch1 - 2, face(**FOCUS)), (f_touch1 + 3, face(**SHOCK)),
                               (f_nick - 4, face(**SHOCK)), (f_nick + 6, face(**RELIEF)), (s3 + 6, face(**FOCUS)),
                               (f_hot + 2, face(**FOCUS)), (f_scr, face(**RELIEF)), (s[12][0] + 4, face(**SIGH)),
                               (s[12][1] - 4, face(**SIGH)), (s[13][0] + 4, face(**RELIEF)),
                               (f_eat - 12, face(**RELIEF)), (f_eat - 2, face(**STARE)), (T, face(**STARE))])
    character.face_keys(kbody, [(1, face(**PEEK)), (W("touches", 1) - 4, face(**SCARED)), (f_nick - 6, face(**SCARED)),
                                (f_nick + 2, face(**PEEK)), (s3 + 4, face()), (s10, face(**SERIOUS)),
                                (f_tw + 20, face(**SERIOUS)), (f_scr, face(**HAPPY)), (f_eat - 16, face(**HAPPY)),
                                (f_eat - 4, face(jawOpen=0.55, mouthFunnel=0.2, eyeWideLeft=0.3, eyeWideRight=0.3)),
                                (f_eat + 3, face(**CHEW)), (f_eat + 10, face_of(CHEW, jawOpen=0.15)),
                                (f_eat + 16, face(**CHEW)), (f_eat + 22, face_of(CHEW, jawOpen=0.15)), (T, face(**CHEW))])

    # ---------------- arms
    dR = limb.Arm(dad, "R", rest_bend=0.85, forward=0.12, out=0.03, pole=Vector((-0.3, -0.45, -0.2)))
    dL = limb.Arm(dad, "L", rest_bend=0.85, forward=0.12, out=0.03, pole=Vector((-0.3, 0.45, -0.2)))
    kL = limb.Arm(kid, "L", rest_bend=0.8, forward=0.1, out=0.0)
    kR = limb.Arm(kid, "R", rest_bend=0.8, forward=0.1, out=0.0)
    for a in (dR, dL, kL, kR):
        a.rest(1)
    for rig_, sd in ((dad, "L"), (dad, "R"), (kid, "L"), (kid, "R")):
        limb.hand_shape(rig_, sd, "relaxed", 1)

    def dpole_R(f):
        return dR.shoulder_point(f) - LEFT * 0.4 - UP * 0.45 - FWD * 0.1

    def dpole_L(f):
        return dL.shoulder_point(f) + LEFT * 0.4 - UP * 0.45 - FWD * 0.1

    front = BLADE_C + Vector((-math.cos(math.radians(40)), 0, math.sin(math.radians(40)))) * (BLADE_R + 0.004)
    # dad left hand: flat on the table at his left most of the video
    tableL = Vector((-0.34, 0.2, TABLE_Z + 0.012))
    tgtL, wrL = limb.place_hand(dL, 12, tableL, hand_point="palm", normal=(0, 0, -1), pole=dpole_L(12))
    limb.hand_shape(dad, "L", "open_soft", 1)
    dL.go(1, 12, tgtL, arc=0.05, overshoot=0.0, wrist_to=wrL, pole=dpole_L(12))
    dL.hold(13, s3 - 2, drift=0.002)
    # shot 4: both hands push the plank (left hand rides it), then back to the table
    sc.frame_set(f_pk0)
    pL0 = Vector((-0.3, 0.05, TABLE_Z + 0.03))
    tg0, wr0 = limb.place_hand(dL, f_pk0, pL0, hand_point="palm", normal=(0, 0, -1), pole=dpole_L(f_pk0))
    dL.go(s3, f_pk0, tg0, arc=0.08, overshoot=0.0, wrist_to=wr0, pole=dpole_L(f_pk0))
    tg1, wr1 = limb.place_hand(dL, f_pk1, pL0 + Vector((0.22, 0, 0)), hand_point="palm", normal=(0, 0, -1),
                               pole=dpole_L(f_pk1))
    dL.go(f_pk0 + 1, f_pk1, tg1, arc=0.0, overshoot=0.0, settle=1, wrist_to=wr1, pole=dpole_L(f_pk1))
    dL.go(s[5][0] + 2, s[5][0] + 16, tgtL, arc=0.08, overshoot=0.0, wrist_to=wrL, pole=dpole_L(s[5][0] + 16))
    dL.hold(s[5][0] + 17, T, drift=0.002)

    # dad right hand: (1) finger to the blade, (2) look at the finger, (3) plank, (5) finger again (slow-mo),
    # (10) sausage to the blade, (11) trophy, (15) offer to the kid
    def finger_at(f, p):
        tg, wr = limb.place_hand(dR, f, p, hand_point="index_tip", normal=(0, -0.3, -1), pole=dpole_R(f))
        return tg, wr
    f_f0 = s[1][0] + 2
    limb.hand_shape(dad, "R", "point", f_f0)
    near = front + Vector((-0.07, -0.005, 0.012))
    tgA, wrA = finger_at(f_f0 + 18, near)
    dR.go(f_f0, f_f0 + 18, tgA, arc=0.12, wrist_to=wrA, shape_from="relaxed", shape_to="point", pole=dpole_R(f_f0 + 18))
    tgB, wrB = finger_at(f_touch1, front + Vector((-0.003, 0, 0.0)))
    dR.go(f_f0 + 22, f_touch1, tgB, arc=0.0, overshoot=0.0, settle=1, wrist_to=wrB, pole=dpole_R(f_touch1))
    # jerk back, then up in front of his eyes to look at the nick
    sc.frame_set(f_nick)
    look_at = deyes(f_nick) + FWD * 0.24 - UP * 0.12 - LEFT * 0.02
    tgC, wrC = limb.place_hand(dR, f_nick, look_at, hand_point="index_tip", pole=dpole_R(f_nick))
    dR.go(f_touch1 + 2, f_nick - 2, tgC, arc=0.15, overshoot=0.05, wrist_to=wrC, pole=dpole_R(f_nick))
    dR.hold(f_nick + 3, s[2][1] - 2, drift=0.003)
    tR, wR = limb.place_hand(dR, f_pk0, Vector((-0.3, -0.05, TABLE_Z + 0.03)), hand_point="palm", normal=(0, 0, -1),
                             pole=dpole_R(f_pk0))
    limb.hand_shape(dad, "R", "open_soft", s3 + 4)
    dR.go(s3, f_pk0, tR, arc=0.1, overshoot=0.0, wrist_to=wR, shape_to="open_soft", pole=dpole_R(f_pk0))
    tR1, wR1 = limb.place_hand(dR, f_pk1, Vector((-0.08, -0.05, TABLE_Z + 0.03)), hand_point="palm", normal=(0, 0, -1),
                               pole=dpole_R(f_pk1))
    dR.go(f_pk0 + 1, f_pk1, tR1, arc=0.0, overshoot=0.0, settle=1, wrist_to=wR1, pole=dpole_R(f_pk1))
    f5 = s[5][0] + 4
    limb.hand_shape(dad, "R", "point", f5 + 4)
    tgD, wrD = finger_at(f5 + 16, near)
    dR.go(f5, f5 + 16, tgD, arc=0.1, wrist_to=wrD, shape_to="point", pole=dpole_R(f5 + 16))
    tgE, wrE = finger_at(f_soak, front + Vector((-0.003, 0, 0.0)))
    dR.go(f5 + 20, f_soak, tgE, arc=0.0, overshoot=0.0, settle=1, wrist_to=wrE, pole=dpole_R(f_soak))
    dR.hold(f_soak + 2, s[9][1] - 2, drift=0.0008)
    # the hot dog: held in a grip, pushed into the blade front, then raised as a trophy, then offered
    limb.hand_shape(dad, "R", "grip", s10)
    hd = sausage("HotDog", length=0.22, r=0.0125)
    f_hd0 = s10 + 6
    hold_pt = front + Vector((-0.12, -0.01, 0.03))
    tgF, wrF = limb.place_hand(dR, f_hd0 + 14, hold_pt, hand_point="palm", normal=(0, 1, 0), pole=dpole_R(f_hd0 + 14))
    dR.go(s10 - 2, f_hd0 + 14, tgF, arc=0.1, wrist_to=wrF, shape_to="grip", pole=dpole_R(f_hd0 + 14))
    tgG, wrG = limb.place_hand(dR, f_hot, front + Vector((-0.07, -0.01, 0.012)), hand_point="palm", normal=(0, 1, 0),
                               pole=dpole_R(f_hot))
    dR.go(f_hot - 18, f_hot, tgG, arc=0.0, overshoot=0.0, settle=1, wrist_to=wrG, pole=dpole_R(f_hot))
    sc.frame_set(f_scr)
    trophy = deyes(f_scr) + FWD * 0.32 - UP * 0.3 - LEFT * 0.06
    tgH, wrH = limb.place_hand(dR, f_scr, trophy, hand_point="palm", normal=(0.2, 1, 0.3), pole=dpole_R(f_scr))
    dR.go(f_hot + 3, f_scr, tgH, arc=0.18, overshoot=0.06, wrist_to=wrH, pole=dpole_R(f_scr))
    dR.hold(f_scr + 5, s[15][0], drift=0.004)
    f_off = s[15][0] + 10
    offer = Vector((-0.3, 0.24, 1.14))
    tgI, wrI = limb.place_hand(dR, f_off, offer, hand_point="palm", normal=(0, 1, 0.3), pole=dpole_R(f_off))
    dR.go(s[15][0] - 4, f_off, tgI, arc=0.12, wrist_to=wrI, pole=dpole_R(f_off))
    f_take = f_eat - 16
    dR.hold(f_off + 5, f_take, drift=0.002)
    dR.go_rest(f_take + 4, f_take + 22, wrist_to=(0, 0, 0), shape_to="relaxed")
    dR.idle(f_take + 24, T)

    # the hot dog follows the dad's right hand (built at the trophy pose), then the kid's
    sc.frame_set(f_scr)
    palm = (limb._vw(dad, "finger3-1.R") + limb._vw(dad, "finger3-1.R", True)) / 2
    across = (limb._vw(dad, "finger2-1.R") - limb._vw(dad, "finger5-1.R")).normalized()   # along the knuckles
    a_ = limb._vw(dad, "finger2-1.R") - limb._vw(dad, "wrist.R")
    b_ = limb._vw(dad, "finger5-1.R") - limb._vw(dad, "wrist.R")
    pn = b_.cross(a_).normalized()                                      # right-hand palm normal
    hd.location = palm + pn * 0.016 + across * 0.02
    hd.rotation_mode = "QUATERNION"
    hd.rotation_quaternion = across.to_track_quat("X", "Z")
    for fr_ in (s10, f_hot, f_scr, s[13][0], s[15][0], f_take):          # the grip never lets go
        limb.hand_shape(dad, "R", "grip", fr_)
    bpy.context.view_layer.update()
    yw.bake_rel(hd, dad, "wrist.R", f_scr, s10, f_take)
    # the nick on the hot dog after the clunk
    nick_m = principled("Nick", (0.35, 0.08, 0.05), rough=0.6)
    nick = box("HotDogNick", (-0.006, -0.0125, -0.003), (0.006, -0.0085, 0.003), nick_m)
    nick.parent, nick.matrix_parent_inverse = hd, Matrix.Identity(4)
    nick.location = (0.03, 0.0, 0.0)
    sneeze.hide_keys([nick], [(1, True), (f_hot + 1, False)])
    sneeze.hide_keys([hd, nick], [(1, True), (s10 - 2, False)])

    # kid: covers his eyes (1), peeks (2), holds the pack out (10), takes + eats the hot dog (16)
    def kpole(arm, sgn, f):
        return arm.shoulder_point(f) + Vector((sgn * 0.3, 0.2, -0.4))
    f_cov = W("touches", 1) - 4
    for arm, sgn, sd in ((kL, 1, "L"), (kR, -1, "R")):
        sc.frame_set(f_cov)
        e = keyes(f_cov)
        off = Vector((math.cos(math.radians(KID_TURN)), math.sin(math.radians(KID_TURN)), 0)) * sgn * 0.03
        tg, wr = limb.place_hand(arm, f_cov, e + off + Vector((0.0, -0.02, 0.0)), hand_point="palm",
                                 normal=(0.2, 1, 0), pole=kpole(arm, sgn, f_cov))
        arm.go(f_cov - 12, f_cov, tg, arc=0.15, wrist_to=wr, shape_from="relaxed", shape_to="open_soft",
               pole=kpole(arm, sgn, f_cov))
        arm.hold(f_cov + 5, f_nick - 4, drift=0.003)
        peek = e + off * 2.2 + Vector((0, -0.02, -0.05))
        tg2, wr2 = limb.place_hand(arm, f_nick, peek, hand_point="palm", normal=(0.2, 1, 0), pole=kpole(arm, sgn, f_nick))
        arm.go(f_nick - 3, f_nick + 2, tg2, arc=0.04, overshoot=0.0, wrist_to=wr2, pole=kpole(arm, sgn, f_nick))
        arm.hold(f_nick + 3, s3 + 6, drift=0.003)
        arm.go_rest(s3 + 8, s3 + 26, wrist_to=(0, 0, 0), shape_to="relaxed")
    kR.idle(s3 + 28, f_take - 14)
    # the sausage pack in the kid's left hand from shot 10
    proot, pms = import_any(("models", "sausages", "sausages.glb"), "SausagePack")
    yw.fit(proot, pms, (0, 0, 0), 0.19, axis=1)
    f_pk = s10 + 4
    sc.frame_set(f_pk)
    pack_at = kL.shoulder_point(f_pk) + Vector((-0.12, -0.28, -0.22))
    limb.hand_shape(kid, "L", "grip", f_pk - 6)
    kL.idle(s3 + 28, s10 - 14)
    tgP, wrP = limb.place_hand(kL, f_pk, pack_at, hand_point="palm", normal=(0, 0, -1), pole=kpole(kL, 1, f_pk))
    kL.go(s10 - 12, f_pk, tgP, arc=0.12, wrist_to=wrP, shape_to="grip", pole=kpole(kL, 1, f_pk))
    kL.hold(f_pk + 5, s[13][1], drift=0.004)
    kL.go_rest(s[14][0], s[14][0] + 18, wrist_to=(0, 0, 0), shape_to="relaxed")
    kL.idle(s[14][0] + 20, T)
    sc.frame_set(f_pk)
    palmK = (limb._vw(kid, "finger3-1.L") + limb._vw(kid, "finger3-1.L", True)) / 2
    mn, mx = yw.bounds(pms)
    proot.location += palmK + Vector((0, 0, 0.022)) - (mn + mx) / 2
    bpy.context.view_layer.update()
    yw.bake_rel(proot, kid, "wrist.L", f_pk, s10 - 12, s[14][0] + 18)
    sneeze.hide_keys([proot] + list(proot.children_recursive), [(1, True), (s10 - 12, False), (s[14][0] + 19, True)])
    # take the hot dog from the dad's hand and bite
    sc.frame_set(f_take)
    limb.hand_shape(kid, "R", "grip", f_take - 4)
    hdp = hd.matrix_world.translation.copy()
    tgT, wrT = limb.place_hand(kR, f_take, hdp + Vector((0, 0.0, 0.015)), hand_point="palm", normal=(0, 0, -1),
                               pole=kpole(kR, -1, f_take))
    kR.go(f_take - 14, f_take, tgT, arc=0.15, wrist_to=wrT, shape_to="grip", pole=kpole(kR, -1, f_take))
    f_bite = f_eat - 2
    mouth_pt = kmouth(f_bite) + Vector((0, -0.07, -0.02))
    tgM, wrM = limb.place_hand(kR, f_bite, mouth_pt, hand_point="palm", normal=(0, -1, 0.2), pole=kpole(kR, -1, f_bite))
    kR.go(f_take + 4, f_bite, tgM, arc=0.12, wrist_to=wrM, pole=kpole(kR, -1, f_bite))
    kR.hold(f_bite + 5, T, drift=0.003)
    # hot dog: after f_take it follows the kid's hand (snapped into his palm); the bite takes the end off
    sc.frame_set(f_take)
    palmT = (limb._vw(kid, "finger3-1.R") + limb._vw(kid, "finger3-1.R", True)) / 2
    gap = (palmT - hd.matrix_world.translation).length
    _log(f"hand-off gap {gap:.3f} m")
    acrossK = (limb._vw(kid, "finger2-1.R") - limb._vw(kid, "finger5-1.R")).normalized()
    aK = limb._vw(kid, "finger2-1.R") - limb._vw(kid, "wrist.R")
    bK = limb._vw(kid, "finger5-1.R") - limb._vw(kid, "wrist.R")
    hd.animation_data_clear()
    hd.location = palmT + bK.cross(aK).normalized() * 0.014 + acrossK * 0.015
    hd.rotation_mode = "QUATERNION"
    hd.rotation_quaternion = acrossK.to_track_quat("X", "Z")
    bpy.context.view_layer.update()
    yw.bake_rel(hd, dad, "wrist.R", f_scr, s10, f_take)              # (re-bake the dad part: cleared above)
    sc.frame_set(f_take)
    hd.location = palmT + bK.cross(aK).normalized() * 0.014 + acrossK * 0.015
    hd.rotation_quaternion = acrossK.to_track_quat("X", "Z")
    bpy.context.view_layer.update()
    yw.bake_rel(hd, kid, "wrist.R", f_take, f_take + 1, T)
    sc.frame_set(f_bite)
    anim.keys(hd, "scale", [(1, (1, 1, 1)), (f_eat + 1, (1, 1, 1)), (f_eat + 2, (0.72, 1, 1)), (T, (0.72, 1, 1))])

    # ---------------- shot 5: "a bag of salty water" around the dad's hand + sparkles into the finger
    wm = ew.glass_water("HandWater")
    sc.frame_set(W("water", 5))
    wrist = limb._vw(dad, "lowerarm02.R", True)
    tipR = limb._vw(dad, "finger2-3.R", True)
    blob = ball("WaterHand", 0.06, wrist.lerp(tipR, 0.45), wm, seg=32)
    blob.scale = (1.5, 1.0, 0.8)
    blob.rotation_mode = "QUATERNION"
    blob.rotation_quaternion = (tipR - wrist).normalized().to_track_quat("X", "Z")
    bpy.context.view_layer.update()
    yw.bake_rel(blob, dad, "wrist.R", W("water", 5), s[5][0], s[6][0] + 2)
    bub_m = principled("Bubble", (0.9, 0.97, 1.0), rough=0.05, emit=1.5)
    for i in range(7):
        bb = ball(f"Bubble.{i}", 0.004 + 0.002 * (i % 3), (0.03 * math.cos(i * 1.9), 0.02 * math.sin(i * 2.3), -0.2 + i * 0.05),
                  bub_m, seg=12)
        bb.parent, bb.matrix_parent_inverse = blob, Matrix.Identity(4)
        bb.location = (0.6 * math.cos(i * 1.9) * 0.5, 0.4 * math.sin(i * 2.3) * 0.5, -0.3 + 0.1 * i)
        anim.keys(bb, "location", [(s[5][0], tuple(bb.location)), (s[6][0], (bb.location.x, bb.location.y, bb.location.z + 0.25))])
    yw.pop_in(blob, W("water", 5) - 4, f_out=s[5][1] - 2)
    jump_m = xray.glow("SparkJump.mat", BLUE, strength=8.0, alpha=0.95)
    for i in range(8):
        sj = ball(f"SparkJump.{i}", 0.004, front, jump_m, seg=8)
        f_s = f_soak - 6 + i * 2
        sc.frame_set(f_s + 8)
        tip = limb._vw(dad, "finger2-3.R", True)
        anim.keys(sj, "location", [(f_s, tuple(front + Vector((0.004 * i, 0, 0.003 * i)))), (f_s + 8, tuple(tip))])
        sneeze.hide_keys([sj], [(1, True), (f_s, False), (f_s + 9, True)])

    # ---------------- shot 6: the saw panics (cartoon eyes, red light, '!')
    eye_w = principled("EyeWhite", (0.98, 0.98, 0.98), rough=0.3)
    eye_b = principled("EyeBlack", (0.01, 0.01, 0.01), rough=0.2)
    eyes_root = empty("SawEyes", (0.0, -0.275, 0.58))
    for i, x in enumerate((-0.09, 0.09)):
        e_ = ball(f"SawEye.{i}", 0.055, (x, -0.272, 0.58), eye_w, seg=32)
        e_.scale = (1, 0.35, 1.25)
        pu = ball(f"SawPupil.{i}", 0.026, (x + (0.012 if i == 0 else -0.012), -0.292, 0.57), eye_b, seg=16)
        pu.scale = (1, 0.4, 1)
        keep(e_, eyes_root)
        keep(pu, eyes_root)
        anim.keys(pu, "scale", [(f_panic - 3, (1, 0.4, 1)), (f_panic + 1, (0.45, 0.4, 0.45))])   # pupils shrink
    yw.pop_in(eyes_root, W("moment", 6), scale=1.0, f_out=s[6][1] + 3)
    anim.keys(eyes_root, "scale", [(f_panic - 2, (1, 1, 1)), (f_panic + 2, (1.25, 1, 1.4)), (f_panic + 6, (1.15, 1, 1.3))])
    bang = ew.facing_text("Bang", "!", Vector((0.05, -0.05, 1.12)), cam(6), 0.16, color=YELLOW)
    yw.pop_in(bang, f_panic - 2, f_out=s[6][1] + 3)
    lm = S["light_mat"].node_tree.nodes["Principled BSDF"]
    for f in range(1, T + 1, 1):
        red = f_soak <= f <= s[9][1] or f_hot <= f <= s[11][1] or f_touch1 <= f <= s[2][1]
        on = (f // 4) % 2 == 0 if red else True
        col = RED if red else GREEN
        lm.inputs["Emission Color"].default_value = (*col, 1)
        lm.inputs["Base Color"].default_value = (*col, 1)
        lm.inputs["Emission Strength"].default_value = 6.0 if on else 0.4
        for k in ("Emission Color", "Base Color", "Emission Strength"):
            lm.inputs[k].keyframe_insert("default_value", frame=f)

    # ---------------- shots 7-9: x-ray of the saw, the wire melts, spring slams the pawl, stopwatch
    f_x0, f_x1 = s[7][0] + 2, s[9][1] - 4
    for fac in XR_FACS:
        socket_keys(fac, [(1, 0.0), (f_x0, 0.0), (f_x0 + 8, 1.0), (f_x1, 1.0), (f_x1 + 8, 0.0)])
    bpy.ops.mesh.primitive_plane_add(size=1)
    bd = bpy.context.active_object
    bd.name = "XrayBackdrop"
    bd.scale = (4.0, 3.0, 1)
    bd.location = (0.1, 0.42, 0.9)
    bd.rotation_euler = (math.pi / 2, 0, 0)
    bd.data.materials.append(principled("Backdrop", (0.62, 0.82, 0.95), rough=1.0, emit=1.1))
    sneeze.hide_keys([bd], [(1, True), (f_x0 + 4, False), (f_x1 + 4, True)])
    sneeze.glow_fade(S["wire_glow"], [(1, 0.0), (f_jolt - 2, 0.0), (f_jolt + 2, 9.0), (f_melt + 2, 12.0), (f_melt + 8, 0.0)])
    sneeze.glow_fade(S["spring_glow"], [(1, 0.0), (f_melt, 0.0), (f_melt + 3, 6.0), (f_slam + 6, 6.0), (f_slam + 16, 0.0)])
    for i, wo in enumerate(S["wires"]):                  # the wire halves curl apart when it melts
        sgn = -1 if i == 0 else 1
        anim.keys(wo, "location", [(f_melt, tuple(wo.location)), (f_melt + 4, tuple(wo.location + Vector((sgn * 0.01, 0, -0.008))))])
    # spring: squashed until the melt, then fires the pawl into the teeth (slow-mo between melt and slam)
    sp_o = S["spring"]
    anim.keys(sp_o, "scale", [(1, (1, 1, 1)), (f_melt, (1, 1, 1)), (f_slam, (1, 1, 1.28)), (f_slam + 3, (1, 1, 1.24))])
    sp_o.location = (0, 0, 0)
    pw = S["pawl"]
    anim.keys(pw, "location", [(1, (0, 0, 0)), (f_melt, (0, 0, 0)), (f_slam, (0, 0, 0.03)), (f_slam + 3, (0, 0, 0.028))])
    sneeze.ring_pop("SlamRing", S["hit"], 0.035, f_slam, normal_z=True)
    ring = bpy.data.objects["SlamRing"]
    ring.rotation_euler = (math.pi / 2, 0, 0)
    spark_m = xray.glow("Melt.mat", MAGENTA, strength=10.0, alpha=0.95)
    sc.frame_set(f_melt)
    mp = S["cart"].matrix_world @ Vector((0, 0, -0.06))
    melt = ball("MeltSpark", 0.012, mp, spark_m, seg=16)
    anim.keys(melt, "scale", [(f_melt - 2, (0.1,) * 3), (f_melt + 1, (1.6,) * 3), (f_melt + 6, (0.1,) * 3)])
    sneeze.hide_keys([melt], [(1, True), (f_melt - 2, False), (f_melt + 7, True)])
    # yellow arrows: along the spring (shot 7/8) and down with the blade (shot 9)
    arrow_m = xray.glow("Arrow.mat", YELLOW, strength=6.0, alpha=0.95)

    def arrow(name, tail, head, f_on, f_off):
        d = Vector(head) - Vector(tail)
        shaft = cyl(name + ".shaft", 0.006, d.length * 0.7, Vector(tail) + d * 0.35, d, arrow_m, verts=16)
        bpy.ops.mesh.primitive_cone_add(radius1=0.016, depth=d.length * 0.32, vertices=24,
                                        location=tuple(Vector(tail) + d * 0.84))
        tip_ = bpy.context.active_object
        tip_.name = name + ".tip"
        tip_.rotation_mode = "QUATERNION"
        tip_.rotation_quaternion = d.normalized().to_track_quat("Z", "Y")
        tip_.data.materials.append(arrow_m)
        for o in (shaft, tip_):
            sneeze.hide_keys([o], [(1, True), (f_on, False), (f_off, True)])
        return shaft, tip_
    sc.frame_set(f_melt)
    c_lo = S["cart"].matrix_world @ Vector((0.05, 0, -0.14))
    c_hi = S["cart"].matrix_world @ Vector((0.05, 0, -0.02))
    arrow("SpringArrow", c_lo, c_hi, W("spring", 7) - 2, s[8][1])
    arrow("DropArrow", BLADE_C + Vector((0.0, -0.05, 0.2)), BLADE_C + Vector((0.0, -0.05, 0.03)), f_yank - 4, s[9][1] + 1)
    # stopwatch: 0.005 s
    sw_root = empty("Stopwatch", (0.14, -0.22, 1.04))
    sw_root.rotation_mode = "QUATERNION"
    sw_root.rotation_quaternion = cam(9).to_track_quat("Z", "Y")
    face_m = principled("WatchFace", (0.97, 0.97, 0.95), rough=0.4, emit=0.6)
    dial = cyl("WatchDial", 0.085, 0.012, (0.14, -0.22, 1.04), cam(9), face_m, verts=64)
    rim_ = ew.torus("WatchRim", 0.088, 0.008, (0.14, -0.22, 1.04), cam(9), principled("WatchRim", (0.9, 0.15, 0.1), metal=0.3, rough=0.3))
    knob = cyl("WatchKnob", 0.012, 0.03, Vector((0.14, -0.22, 1.04)) + Vector((0, 0, 0.105)), (0, 0, 1),
               principled("Knob", (0.85, 0.85, 0.86), metal=1, rough=0.3))
    txt = ew.facing_text("WatchText", "0.005 s", Vector((0.14, -0.22, 1.04)) + cam(9) * 0.008, cam(9), 0.034,
                         color=(0.05, 0.05, 0.08), strength=0.0)
    for o in (dial, rim_, knob, txt):
        keep(o, sw_root)
    yw.pop_in(sw_root, f_five - 4, f_out=s[9][1] + 1)

    # ---------------- shot 12-13: the spent brake + blade float up; price tag vs PRICELESS finger
    disp = Vector((0.12, -0.42, 1.12))
    f_up = W("brake", 12) - 6
    spent_m = principled("SpentBrake", (0.95, 0.5, 0.08), rough=0.45, coat=0.3)
    spent = box("SpentCartridge", disp + Vector((0.07, -0.022, -0.065)), disp + Vector((0.14, 0.022, 0.065)), spent_m, bevel=0.004)
    sb = bpy.data.objects.new("SpentBlade", blade_mesh("SpentBlade"))
    sc.collection.objects.link(sb)
    sb.location = disp + Vector((-0.03, 0, 0))
    sb.data.materials.append(principled("SpentSteel", (0.75, 0.76, 0.78), metal=1.0, rough=0.25))
    sb.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0028
    sb.rotation_euler = (0, 0, math.radians(-30))
    spent.rotation_euler = (0, 0, math.radians(-30))
    for o in (spent, sb):
        yw.pop_in(o, f_up, scale=1.0, f_out=s[13][1] + 1)
        anim.keys(o, "location", [(f_up, tuple(o.location - Vector((0, 0, 0.15)))), (f_up + 10, tuple(o.location)),
                                  (s[13][1], tuple(o.location + Vector((0, 0, 0.02))))])
    ring2 = sneeze.ring_pop("SpentRing", disp + Vector((0.1, -0.03, 0)), 0.1, W("brake", 12), normal_z=False)
    ring2.rotation_mode = "QUATERNION"
    ring2.rotation_quaternion = cam(12).to_track_quat("Z", "Y")
    tag_m = principled("Tag", (0.98, 0.9, 0.55), rough=0.6, emit=0.3)
    tag = box("PriceTag", disp + Vector((-0.06, -0.15, 0.13)), disp + Vector((0.08, -0.146, 0.2)), tag_m)
    tag_t = ew.facing_text("TagText", "$$", disp + Vector((0.01, -0.16, 0.165)), cam(13), 0.05, color=(0.05, 0.3, 0.08), strength=0.5)
    fin = sausage("FingerIcon", length=0.11, r=0.012)
    fin.data.materials[0] = principled("FingerSkin", (0.86, 0.62, 0.5), rough=0.45)
    fin.location = disp + Vector((0.32, -0.1, 0.14))
    fin.rotation_euler = (0, 0, math.radians(90))
    nail = ball("FingerNail", 0.009, fin.location + Vector((0, 0.045, 0.008)), principled("Nail", (0.95, 0.8, 0.78), rough=0.2), seg=12)
    nail.scale = (1, 1.2, 0.3)
    stamp_t = ew.facing_text("Priceless", "PRICELESS", disp + Vector((0.32, -0.12, 0.07)), cam(13), 0.04, color=RED, strength=5.0)
    f_ch = W("cheaper", 13)
    for o in (tag, tag_t):
        yw.pop_in(o, s[13][0] + 2, f_out=s[13][1] + 1)
    for o in (fin, nail):
        yw.pop_in(o, f_ch - 4, f_out=s[13][1] + 1)
    yw.pop_in(stamp_t, f_ch, scale=1.0, f_out=s[13][1] + 1)

    # ---------------- shot 14: the yearly number
    cnt = ew.facing_text("Count", "~4,000 a year", Vector((0.0, 0.5, 1.75)), cam(14), 0.13, color=YELLOW)
    yw.pop_in(cnt, W("four", 14) - 2, f_out=s[14][1] + 1)
    sub = ew.facing_text("CountSub", "amputations, US", Vector((0.0, 0.5, 1.6)), cam(14), 0.06, color=(1, 1, 1), strength=4.0)
    yw.pop_in(sub, W("amputations", 14), f_out=s[14][1] + 1)

    # ---------------- anchors
    def bone_pt(rig, bone, tail=False):
        return lambda f: (sc.frame_set(f), limb._vw(rig, bone, tail))[1]
    w.anchor("finger", bone_pt(dad, "finger2-3.R", True), 0.13)
    w.anchor("blade", lambda f: BLADE_C + Vector((0, 0, 0.04)), 0.15)
    w.anchor("dad_face", lambda f: deyes(f) - UP * 0.03, 0.15)
    w.anchor("meter", lambda f: Vector((0.25, -0.08, 1.1)), 0.3)
    w.anchor("dad_hand", lambda f: (sc.frame_set(f), limb._vw(dad, "finger2-1.R"))[1], 0.15)
    w.anchor("saw", lambda f: Vector((0.0, -0.1, 0.75)), 0.42)
    w.anchor("cartridge", lambda f: (S["hit"] + BLADE_C) / 2 + Vector((0.03, 0, -0.04)), 0.14)
    w.anchor("hotdog", lambda f: (sc.frame_set(f), hd.matrix_world.translation.copy())[1], 0.13)
    w.anchor("cartridge_out", lambda f: disp + Vector((0.05, 0, 0.0)), 0.16)
    w.anchor("price", lambda f: disp + Vector((0.17, -0.1, 0.12)), 0.2)
    w.anchor("workshop", lambda f: Vector((-0.1, 0.5, 1.15)), 1.1)
    w.anchor("kid_face", lambda f: keyes(f) - UP * 0.04, 0.15)
    _log(f"built: touch {f_touch1}, soak {f_soak}, slam {f_slam}, hot {f_hot}, eat {f_eat}, total {T}")
