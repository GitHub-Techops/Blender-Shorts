"""Shared garden of lightning ch08 and ch09 (the '_ch' in the name keeps other chapters' render keys untouched)."""
import math
import os
import random

import bpy
from mathutils import Matrix
from mathutils import Vector as V

from lib import outdoor
from shots import lightning_set as L


def garden(weather=((1, 0.0), (2, 0.0))):
    """Sunny back garden: house behind, raised planters, pots, shrubs, a bench."""
    L.park(list(weather), seed=9, tree=False)
    for nm in ("Lamp",):
        for o in list(bpy.data.objects):
            if o.name == nm or (o.parent and o.parent.name == nm):
                L.windows(L.everything(o), [(99998, 99999)])
    L.pl.import_scaled(("models", "suburban_house", "scene.gltf"), "House", 6.2, V((-5.5, 15.5, 0)), rot_deg=0)
    for k, (x, y, r) in enumerate(((-3.1, 3.0, 4), (-1.0, 3.2, -3), (1.4, 3.1, 2), (3.7, 2.9, -4))):
        L.polyprop("planter_box_01", f"Planter{k}", (x, y, 0), size=1.7, rot=r)
        for j in range(6):                                    # something growing in them
            o = outdoor.scatter_one(("shrub_02", "shrub_04", "shrub_01")[(j + k) % 3], f"veg{k}_{j}", (x - 0.62 + 0.25 * j, y), 60 * j + 20 * k, 0.85 + 0.12 * (j % 3), random.Random(j + 9 * k))
            o.location.z += 0.42
    rng = random.Random(4)
    for k in range(9):
        outdoor.scatter_one(("shrub_01", "shrub_02", "shrub_04")[k % 3], f"gshrub{k}", (-4.5 + k * 1.15, 4.6 + rng.uniform(-0.3, 0.6)),
                            rng.uniform(0, 360), rng.uniform(0.6, 1.0), rng)
    for k, (x, y) in enumerate(((-4.4, 1.6), (4.9, 1.9), (5.6, 3.6))):
        L.polyprop("potted_plant_02", f"Pot{k}", (x, y, 0), size=0.95, rot=k * 70, axis=2)


def chair(at, yaw_deg, name="Chair"):
    """The plastic lawn chair facing yaw (0 = facing -Y). Returns the seat height."""
    root, ms = L.pl.import_scaled(("models", "lawn_chair", "scene.gltf"), name, 0.86, V(at), rot_deg=yaw_deg)
    return root, ms


def seat_height(ms, at):
    """Height of the seat surface under a point (ray from above)."""
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    best = 0.0
    for dx in (-0.06, 0, 0.06):
        for dy in (-0.1, -0.02, 0.06):
            hit, loc, *_ = sc.ray_cast(dg, V((at[0] + dx, at[1] + dy, 0.75)), V((0, 0, -1)))
            if hit and 0.2 < loc.z < 0.7:
                best = max(best, loc.z)
    print(f"[lightning] chair seat at {best:.2f} m", flush=True)
    return best or 0.42


# ================================================================ people as static copies
def baked(p, f=1):
    """The posed, skinned person at frame f as plain meshes in their own space (feet at the origin, facing -Y)."""
    L.sc().frame_set(f)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    r = p.p.root
    inv = (Matrix.Translation((r.location.x, r.location.y, 0)) @ Matrix.Rotation(r.rotation_euler.z, 4, "Z")).inverted()
    out = []
    for m in p.p.meshes:
        me = bpy.data.meshes.new_from_object(m.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(inv @ m.matrix_world)
        out.append(me)
    return out


def stamp(meshes, name, at, yaw=0.0, scale=1.0, mat=None, lying=False):
    e = L.empty(name, V((0, 0, 0)))
    for i, me in enumerate(meshes):
        o = bpy.data.objects.new(f"{name}_{i}", me)
        L.sc().collection.objects.link(o)
        o.parent = e
        if mat:
            for k in range(len(o.material_slots)):
                o.material_slots[k].link = "OBJECT"
                o.material_slots[k].material = mat
    e.location, e.scale = at, (scale,) * 3
    e.rotation_euler = (math.radians(-90) if lying else 0, 0, yaw)
    return e


# ================================================================ the car
def in_car(p, f, car_at, passenger=False, head=(0, 0, 0)):
    """Seated in the Ace (turned 180 degrees: front -X, driver side toward the camera)."""
    at = V(car_at) + V((0.18, 0.36 if passenger else -0.35, 0.0))
    p.sit(f, at, math.radians(-90), seat=0.31, chair=True, spine=(-5, 0, 0), head=head,
          upperleg_l=(-84, 0, 0), upperleg_r=(-84, 0, 0), lowerleg_l=(48, 0, 0), lowerleg_r=(48, 0, 0))
    return at


def seatbelt(p, f, spans):
    """A dark belt across the chest of a person seated at frame f."""
    L.sc().frame_set(f)
    R = Matrix.Rotation(p.p.root.rotation_euler.z, 3, "Z")
    a, b = p.bone_w("upperarm_l"), p.bone_w("upperleg_r")
    pts = []
    for k in range(25):
        t = k / 24
        pts.append(a.lerp(b, t) + R @ V((-0.05 * (1 - t), -0.13 - 0.06 * math.sin(math.pi * t), 0.05 * (1 - t) + 0.10 * t)))
    o = L.poly("Belt", pts, 0.004, L.principled("BeltM", (0.025, 0.025, 0.03), rough=0.7), taper=False)
    o.data.extrude = 0.022
    L.windows([o], spans)
    return o


def car_current(car_at, f0, f1, n=9, seed=5):
    """Bright channels running over the car's metal skin, from the roof to the ground."""
    L.sc().frame_set(f0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    rnd = random.Random(seed)
    core = bpy.data.materials.get("BoltCore") or L.xray.glow("BoltCore", (0.9, 0.94, 1.0), strength=60, alpha=1.0)
    c = V(car_at)
    out = []
    for k in range(n):
        x = c.x - 1.6 + 3.2 * (k + rnd.uniform(0.2, 0.8)) / n
        x0 = c.x + rnd.uniform(-0.3, 0.5)
        pts, z = [], 1.6
        while z > 0.12:
            t = (1.6 - z) / 1.48
            xx = x0 + (x - x0) * min(1, t * 1.5) + rnd.gauss(0, 0.035)
            hit, loc, nor, *_ = L.sc().ray_cast(dg, V((xx, c.y - 3, z)), V((0, 1, 0)), distance=3.4)
            if hit and loc.y < c.y + 0.4:
                pts.append(loc + nor * 0.012)
            z -= 0.05
        if len(pts) < 6:
            continue
        pts.append(V((pts[-1].x, pts[-1].y - 0.1, 0.03)))
        o = L.poly(f"Skin{k}", pts, 0.007, core, taper=False)
        a = f0 + rnd.randint(0, 6)
        for f, v in ((a, 0.0), (a + 7, 1.0)):
            o.data.bevel_factor_end = v
            o.data.keyframe_insert("bevel_factor_end", frame=f)
        sp, f = [], a
        while f < f1:
            e = f + rnd.randint(7, 12)
            sp.append((f, min(e, f1)))
            f = e + rnd.randint(2, 5)
        L.windows([o], sp)
        out.append(o)
    print(f"[lightning] car current: {len(out)} channels", flush=True)
    return out


# ================================================================ the notebook
def handwriting(name, text, size, color=(0.02, 0.04, 0.28)):
    cu = bpy.data.curves.new(name, "FONT")
    for fp in ("C:/Windows/Fonts/Inkfree.ttf", "C:/Windows/Fonts/segoepr.ttf"):
        if os.path.exists(fp):
            cu.font = bpy.data.fonts.load(fp, check_existing=True)
            break
    cu.body, cu.size, cu.extrude, cu.offset = text, size, 0.0002, size * 0.012
    cu.materials.append(L.principled(name + "Ink", color, rough=0.6))
    o = bpy.data.objects.new(name, cu)
    L.sc().collection.objects.link(o)
    return o


LIST = ("1. Remember the list.", "2. Earplugs (doors!)", "3. Sleep. Try again.", "4. Kitchen garden:", "    water the tomatoes", "5. Thank Maya")


def notebook(at, yaw=0.0):
    """An open spiral notebook lying flat (A5), top edge away from the reader. Returns its empty."""
    e = L.empty("Notebook", V((0, 0, 0)))
    paper = L.principled("Paper", (0.86, 0.83, 0.74), rough=0.9)
    cover = L.principled("NoteCover", (0.02, 0.16, 0.30), rough=0.5)
    bits = [L.box("NoteCoverB", (-0.078, -0.109, 0), (0.078, 0.109, 0.0025), cover, bevel=0.001)]
    for k in range(5):
        j = 0.0006 * (k % 3)
        bits.append(L.box(f"Page{k}", (-0.074 + j, -0.105 - j, 0.0028 + 0.0012 * k), (0.074 + j, 0.105 - j, 0.0037 + 0.0012 * k), paper))
    top = 0.0037 + 0.0012 * 4
    blue, red = L.principled("RuleB", (0.35, 0.5, 0.75), rough=0.9), L.principled("RuleR", (0.8, 0.25, 0.25), rough=0.9)
    for k in range(13):
        y = 0.072 - k * 0.0135
        bits.append(L.box(f"Rule{k}", (-0.073, y, top), (0.073, y + 0.0003, top + 0.00012), blue))
    bits.append(L.box("Margin", (-0.052, -0.105, top), (-0.0516, 0.104, top + 0.00014), red))
    wire = L.principled("Wire", (0.6, 0.6, 0.62), rough=0.25)
    wire.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    for k in range(17):
        x = -0.066 + k * 0.00825
        loop = [V((x, 0.106 + 0.0075 * math.cos(a), 0.005 + 0.0075 * math.sin(a))) for a in [i * math.pi / 8 for i in range(17)]]
        bits.append(L.sr.tube(f"Coil{k}", loop, 0.0007, wire))
    for k, t in enumerate(LIST):
        o = handwriting(f"Note{k}", t, 0.0165 if k == 0 else 0.0135)
        o.location = (-0.048, 0.0735 - 0.027 * k, top + 0.0004)
        bits.append(o)
    bpy.context.view_layer.update()
    for o in bits:
        L.keep(o, e)
    e.location, e.rotation_euler.z = at, yaw
    return e
