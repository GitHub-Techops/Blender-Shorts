"""Reusable outdoor sets built from the downloaded CC0/CC BY kit (2026-12-17: all Shorts are outdoors from now on).

    from lib import outdoor
    s = outdoor.build("park", seed=3)        # "park", "backyard", "street", "city", "forest", "beach"
    s["anchors"]["hero"]                     # where to put the people / hero object (world coords)

Every set: a real PBR ground (Poly Haven textures with displacement-free normal maps), a matching daylight HDRI,
real trees/shrubs/props around a clear 6 x 6 m action area at the origin facing -Y (camera side), and nothing
built from primitives. Far props sit beyond 12 m so depth of field and the HDRI do the background.
Everything is loaded through common.asset() (credits tracked) and saw_stop.place_prop (glTF .blend cache).
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

from lib import common

# set -> HDRI, ground texture (+ tile size in m), path texture, scatter lists
SETS = {
    "park": dict(hdri="green_point_park", ground=("leafy_grass", 3.0), tint=(0.56, 1.35, 0.8), lawn=True, path=("hexagonal_concrete_paving", 2.0),
                 trees=["jacaranda_tree", "island_tree_01", "tree_small_02"], tree_count=14, tree_ring=(7, 26),
                 shrubs=["shrub_01", "shrub_02", "shrub_03", "shrub_04"],
                 props=[("painted_wooden_bench", (-2.6, 1.6), 10), ("street_lamp_01", (3.2, 2.4), 0),
                        ("wooden_picnic_table", (5.5, 6.0), 25), ("rock_07", (-5.0, 4.0), 40)]),
    "backyard": dict(hdri="meadow_2", ground=("leafy_grass", 3.0), tint=(0.56, 1.35, 0.8), lawn=True, path=("pavement_02", 2.0),
                     trees=["jacaranda_tree", "island_tree_01"], shrubs=["shrub_01", "shrub_02", "shrub_04"],
                     props=[("outdoor_table_chair_set_01", (2.8, 2.0), -20), ("stone_fire_pit", (-2.8, 3.0), 0),
                            ("garden_gnome", (-1.6, 1.2), 30), ("planter_box_01", (3.6, 4.5), 0),
                            ("garden_sprinkler_01", (1.2, 3.8), 0)]),
    "street": dict(hdri="wide_street_02", ground=("asphalt_02", 4.0), path=("concrete_pavement", 2.0),
                   trees=["island_tree_01"], shrubs=["shrub_02", "shrub_03"],
                   props=[("street_lamp_02", (3.0, 2.2), 180), ("painted_wooden_bench", (-3.2, 2.6), 0),
                          ("concrete_road_barrier", (4.5, -1.0), 90), ("covered_car", (-6.0, 6.0), 15)]),
    "city": dict(hdri="wide_street_01", ground=("concrete_pavement", 2.0), path=("asphalt_04", 4.0),
                 trees=[], shrubs=["shrub_03"],
                 props=[("street_lamp_02", (-3.0, 2.5), 0), ("street_lamp_02", (3.4, 9.0), 180), ("metal_trash_can", (-2.2, 3.4), 0),
                        ("fire_hydrant", (2.6, 1.4), 0), ("painted_wooden_bench", (-4.5, 5.0), 0),
                        ("modular_chainlink_fence", (5.0, 4.0), 90), ("street_rat", (1.4, 2.8), 140)]),
    "forest": dict(hdri="autumn_park", ground=("forest_ground_04", 3.0), path=("forest_leaves_02", 2.5),
                   trees=["fir_tree_01", "fir_tree_01", "fir_tree_01", "fir_sapling", "pine_sapling_small",
                          "dead_tree_trunk_02"], tree_count=30, tree_ring=(6, 30), shrub_count=24,
                   shrubs=["fern_02", "moss_01", "rock_moss_set_01", "dry_branches_medium_01"],
                   props=[("tree_stump_01", (-2.4, 2.0), 0), ("stone_fire_pit", (2.4, 2.6), 0),
                          ("Lantern_01", (2.0, 1.6), 0), ("boulder_01", (-5.5, 6.0), 20)]),
    "beach": dict(hdri="spiaggia_di_mondello", ground=("coast_sand_01", 4.0), path=None,
                  trees=[], shrubs=[],
                  props=[("coast_rocks_05", (-7.0, 9.0), 30), ("sand_rocks_small_01", (4.0, 6.0), 0),
                         ("Lantern_01", (1.8, 1.5), 0)]),
}


def _tex(tid, kind):
    d = common.asset("textures", tid)
    for f in sorted(os.listdir(d)):
        if f.startswith(f"{tid}_{kind}_"):
            return os.path.join(d, f)
    return None


def pbr_material(tid, tile_m=2.0, name=None, tint=None, fade=None):
    """Poly Haven texture set (diff / nor_gl / rough) on object XY coordinates, tile_m metres per repeat.
    tint=(hue, saturation, value) through a Hue/Saturation node (0.5, 1, 1 = unchanged).
    fade=(r0, r1): beyond r0 metres from the origin the ground turns see-through (gone at r1), so the HDRI's own
    photographed horizon takes over and the flat ground plane never shows an edge."""
    m = bpy.data.materials.new(name or f"PBR_{tid}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / tile_m,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def img(kind, non_color):
        p = _tex(tid, kind)
        if not p:
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(p, check_existing=True)
        if non_color:
            n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    d = img("diff", False)
    if d:
        col = d.outputs["Color"]
        if tint:
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = tint
            nt.links.new(col, hs.inputs["Color"])
            col = hs.outputs["Color"]
        nt.links.new(col, b.inputs["Base Color"])
    r = img("rough", True)
    if r:
        nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    nm = img("nor_gl", True)
    if nm:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    if fade:
        ln = nt.nodes.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        nt.links.new(tc.outputs["Object"], ln.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = fade
        nt.links.new(ln.outputs["Value"], mr.inputs["Value"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        out = nt.nodes["Material Output"]
        nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
        nt.links.new(b.outputs["BSDF"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def lawn(name="Lawn", sx=36.0, sy=40.0, center=(0.0, 12.0), density=90.0, seed=1, sources=None):
    """Real 3D grass: Poly Haven clumps (grass_bermuda_01 + grass_medium_02 by default) instanced by a hair
    particle system over a plane covering what the camera sees. Instances are cheap in Cycles (one BVH each)."""
    from shots import saw_stop as st
    sources = sources or [("grass_medium_01", ("_small_", "_mid_", "_large_")), ("grass_medium_02", ("",))]
    col = bpy.data.collections.new(f"{name}_src")
    bpy.context.scene.collection.children.link(col)
    for folder, keys in sources:
        root, meshes = st.import_any(("models", "polyhaven", folder, f"{folder}_2k.gltf"), f"{name}_{folder}")
        for m in meshes:
            if any(k in m.name for k in keys):
                c = m.copy()
                c.parent = None
                c.matrix_world = m.matrix_world.copy()
                c.location = (0, 0, 0)
                col.objects.link(c)
            m.hide_render = m.hide_viewport = True
    col.hide_render = col.hide_viewport = False
    lc = bpy.context.view_layer.layer_collection.children[col.name]
    lc.exclude = True                                        # sources themselves never render
    pl = plane(name, 0, bpy.data.materials.new(f"{name}_base"), loc=(center[0], center[1], 0.001), sx=sx, sy=sy)
    pl.hide_render = False
    ps_mod = pl.modifiers.new("grass", "PARTICLE_SYSTEM")
    ps = ps_mod.particle_system.settings
    ps.type = "HAIR"
    ps.use_advanced_hair = True
    ps.count = int(sx * sy * density)
    ps.hair_length = 1.0
    ps.render_type = "COLLECTION"
    ps.instance_collection = col
    ps.use_collection_pick_random = True
    ps.particle_size = 1.0
    ps.size_random = 0.35
    ps.use_rotations = True
    ps.rotation_mode = "OB_Z"
    ps.phase_factor_random = 2.0
    ps.use_rotation_instance = True
    ps_mod.particle_system.seed = seed
    pl.show_instancer_for_render = False
    return pl


def plane(name, size, mat, loc=(0, 0, 0), sx=None, sy=None):
    me = bpy.data.meshes.new(name)
    hx, hy = (sx or size) / 2, (sy or size) / 2
    me.from_pydata([(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    me.materials.append(mat)
    return ob


def _place(folder, name, loc, rot=0.0, scale=1.0):
    from shots import saw_stop as st       # place_prop: Poly Haven glTF on its base, cached import
    return st.place_prop(folder, name, (loc[0], loc[1], 0.0), rot_z=rot, scale=scale)


_VARIANTS = {}


def _variants(folder):
    """Each mesh of a Poly Haven nature asset (tree_a, tree_b, ...) as a hidden source: (mesh object, matrix that
    puts its base centre at the origin). Imported once per scene; placements share the mesh data."""
    key = (bpy.context.scene.name, folder)
    srcs = _VARIANTS.get(key)
    if srcs and all(o.name in bpy.data.objects for o, _ in srcs):
        return srcs
    from shots import saw_stop as st
    _root, meshes = st.import_any(("models", "polyhaven", folder, f"{folder}_2k.gltf"), f"src_{folder}")
    bpy.context.view_layer.update()
    srcs = []
    for m in meshes:
        if m.name.lower().startswith("icosphere"):
            continue
        pts = [m.matrix_world @ Vector(c) for c in m.bound_box]
        base = Vector((sum(q.x for q in pts) / 8, sum(q.y for q in pts) / 8, min(q.z for q in pts)))
        srcs.append((m, Matrix.Translation(-base) @ m.matrix_world))
        m.hide_render = m.hide_viewport = True
    _VARIANTS[key] = srcs
    return srcs


def scatter_one(folder, name, loc, rot_deg, scale, rng):
    """One random variant of a nature asset at loc (shared mesh: 20 firs cost the memory of one)."""
    m, mat = rng.choice(_variants(folder))
    o = bpy.data.objects.new(name, m.data)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = (Matrix.Translation((loc[0], loc[1], 0.0)) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")
                      @ Matrix.Scale(scale, 4) @ mat)
    return o


def build(kind="park", seed=1, ground_size=120.0, scatter=True, sun=True):
    """Build an outdoor set at the origin. Returns {"objects", "anchors", "hdri", "kind"}."""
    cfg = SETS[kind]
    rng = random.Random(seed)
    objs = []
    hdri = common.asset("hdri", cfg["hdri"], f"{cfg['hdri']}_2k.hdr")
    common.world_hdri(hdri, strength=cfg.get("sky", 1.3), rotation_z=rng.uniform(0, 2 * math.pi))
    g = plane(f"Ground_{kind}", ground_size, pbr_material(*cfg["ground"], tint=cfg.get("tint"), fade=(38, 58)))
    objs.append(g)
    if cfg.get("lawn"):   # two strips, leaving the path (x 0..2.4) clear
        objs.append(lawn(f"Lawn_{kind}_L", sx=18.0, center=(-9.0, 12.0), seed=seed))
        objs.append(lawn(f"Lawn_{kind}_R", sx=16.0, center=(10.4, 12.0), seed=seed + 1))
    # a 2.4 m path from the camera side into the distance, slightly raised to avoid z-fighting
    if cfg["path"]:
        p = plane(f"Path_{kind}", 0, pbr_material(*cfg["path"], fade=(38, 58)),
                  loc=(1.2 if kind != "city" else 0, 20, 0.004), sx=2.4 if kind != "city" else 9.0, sy=60)
        objs.append(p)
    for folder, xy, rot in cfg["props"]:
        root, _ = _place(folder, f"{kind}_{folder}", xy, rot)
        objs.append(root)
    if scatter:
        # trees in a ring 9-25 m away behind and beside the action area (never in front of the camera)
        r0, r1 = cfg.get("tree_ring", (9, 25))
        for i in range(cfg.get("tree_count", 3 * len(cfg["trees"]))):
            t = cfg["trees"][i % len(cfg["trees"])]
            a = rng.uniform(math.radians(20), math.radians(160))
            r = rng.uniform(r0, r1)
            objs.append(scatter_one(t, f"{kind}_tree{i}", (math.cos(a) * r, math.sin(a) * r), rng.uniform(0, 360),
                                    rng.uniform(0.85, 1.15), rng))
        for i in range(cfg.get("shrub_count", 3 * len(cfg["shrubs"]))):
            sh = cfg["shrubs"][i % len(cfg["shrubs"])]
            a = rng.uniform(math.radians(10), math.radians(170))
            r = rng.uniform(4.5, 12)
            objs.append(scatter_one(sh, f"{kind}_shrub{i}", (math.cos(a) * r, math.sin(a) * r), rng.uniform(0, 360),
                                    rng.uniform(0.8, 1.3), rng))
    if sun:  # a crisp key sun on top of the HDRI (bright genre look, readable shadows)
        ld = bpy.data.lights.new(f"Sun_{kind}", "SUN")
        ld.energy = 3.0
        ld.angle = math.radians(2.5)
        so = bpy.data.objects.new(ld.name, ld)
        bpy.context.scene.collection.objects.link(so)
        so.rotation_euler = (math.radians(50), 0, math.radians(rng.uniform(150, 210)))
        objs.append(so)
    anchors = {"hero": Vector((0, 0, 0)), "left": Vector((-1.2, 0.3, 0)), "right": Vector((1.2, 0.3, 0)),
               "back": Vector((0, 4.0, 0)), "path": Vector((1.2, 3.0, 0))}
    return {"objects": objs, "anchors": anchors, "hdri": hdri, "kind": kind}
