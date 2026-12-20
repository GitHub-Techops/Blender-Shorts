"""'Quicksand Won't Swallow You Whole' (quicksand): the beach kit (lib/outdoor.py) + a light-blue cutaway stage.

BEACH: a wet quicksand pool at the origin, the roster man stuck in it, the roster woman on firm sand, a plank over a
boulder balancing a car against one sneaker (SEE), and a sheet of tide that slides in from the sea.
STAGE (C, high above the beach): the pool sliced open like an aquarium, with a second copy of the man, density cubes,
a packed layer of grains round his shins, streams of water and a disco ball; next to it the grain macro (G).
The sets swap on clean hard cuts (world_cam "in": "cut"), so no whip ever crosses empty space; the world's
camera-ray colour switches from the HDRI to light blue on the same frames.
The sneaker (seesaw, ending) is cut out of the man's own mesh; the ending's man wears the same faces as socks.
"""
import math
import random
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

from lib import anim, outdoor, xray
from shots import gas_pump as gp
from shots import mosquito_magnet as mm
from shots import power_line as pl
from shots import saw_stop as st
from shots import soda_tab as stb
from shots import stuck_ring as sr
from shots import yawn as yw

principled, box, ball, cyl, empty, keep = st.principled, st.box, st.ball, st.cyl, st.empty, st.keep
hide_keys = pl.hide_keys

C = Vector((80.0, 0.0, 40.0))              # cutaway stage: z 0 = sand surface, front glass at y = -FY
G = C + Vector((12.0, 0.0, -2.5))          # grain macro
SEE = Vector((7.0, 0.5, 0.0))            # seesaw: plank along Y, sneaker at the camera end
END = Vector((3.1, -2.2, 0.0))             # where he sits at the end
K_WATCH = Vector((1.75, 1.5, 0.0))         # the woman: watching / pulling / phoning
K_ROPE = Vector((-1.8, 0.15, 0.0))
K_CALL = Vector((2.3, -1.2, 0.0))
PW, PD, FY = 1.35, 1.55, 0.55              # pool half width, depth, half thickness of the slice
WAIST = -0.96                              # root height that puts the surface at his waist
YELLOW = (1.0, 0.82, 0.05)
MAGENTA = (1.0, 0.035, 0.5)
WATER = (0.0, 0.2, 1.0)
NAVY = (0.05, 0.08, 0.25)
SAND = (0.62, 0.45, 0.26)
FINGERS = ("index", "middle", "ring", "pinky")


class Actor(pl.Actor):
    """power_line's Actor on flat sand, plus a lean (pitch), placement by the hips and a finger grip."""

    def __init__(self, key_, at, height):
        super().__init__(key_, at, height)
        bpy.context.view_layer.update()
        self.hip_off = self.bone_w("hip") - self.p.root.location
        home = Vector((self.bone_w("hip").x, self.bone_w("hip").y, 0.0))
        w_ = lambda b: self.rig.matrix_world @ self.p.bone(b).head - home      # noqa: E731
        self.j = {sd: (w_(f"upperarm_{sd}"), w_(f"lowerarm_{sd}"), w_(f"hand_{sd}")) for sd in "lr"}
        self.headp = w_("head")
        self.prints = []

    def tee(self, text, size):
        """Channel name centred on the chest (the body's centre, not the import root's)."""
        hip = self.bone_w("hip")
        at = SimpleNamespace(location=Vector((hip.x, self.p.root.location.y, 0)))
        o = gp.chest_print(SimpleNamespace(rig=self.rig, bone=self.p.bone, key=self.p.key, root=at), text, size=size)
        self.prints = [o] if o else []
        for q in self.prints:                                 # ink, not raised letters: no shadow, close to the cloth
            q.visible_shadow = False
            q.modifiers["OnTee"].offset = 0.0015

    def yelp(self, f, deg):
        """Mouth open by deg degrees at frame f (jaw bone)."""
        self.P.pose(f, jaw=(deg, 0, 0))

    def put(self, f, at, yaw=None, roll=0.0, dz=0.0, pitch=0.0):
        r = self.p.root
        off = Matrix.Rotation(r.rotation_euler.z if yaw is None else yaw, 3, "Z") @ Vector((self.hip_off.x, self.hip_off.y, 0))
        r.location = (at.x - off.x, at.y - off.y, at.z + self.z0 + dz)
        r.keyframe_insert("location", frame=f)
        if yaw is not None:
            r.rotation_euler = (pitch, roll, yaw)
            r.keyframe_insert("rotation_euler", frame=f)

    def put_hip(self, f, hip, yaw=0.0, pitch=0.0):
        """Root keyed so the hips are at world point `hip` with the body pitched (negative = leaning back)."""
        e = Euler((pitch, 0, yaw))
        r = self.p.root
        r.location = Vector(hip) - e.to_matrix() @ self.hip_off
        r.rotation_euler = e
        r.keyframe_insert("location", frame=f)
        r.keyframe_insert("rotation_euler", frame=f)

    def grip(self, side, deg=62, thumb=25):
        """Closed hand: every finger joint curls round the palm (rest pose: palms down, fingers along +-X)."""
        k = 1 if side == "l" else -1
        out = {}
        for fg in FINGERS:
            for j, m in ((1, 0.9), (2, 1.1), (3, 0.7)):
                out[f"{fg}_0{j}_{side}"] = (0, k * deg * m, 0)
        out[f"thumb_02_{side}"] = (0, 0, -k * thumb)
        out[f"thumb_03_{side}"] = (0, 0, -k * thumb)
        return out

    def soft(self):
        """Relaxed, slightly curled fingers on both hands."""
        return {**self.grip("l", 16, 6), **self.grip("r", 16, 6)}


# ================================================================ materials and small builders
def wet_sand(name, value=0.55, rough=0.4, fade=None, tile=1.6):
    m = outdoor.pbr_material("sand_01", tile, name=name, tint=(0.485, 1.05, value), fade=fade)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if b.inputs["Roughness"].links:
        src = b.inputs["Roughness"].links[0].from_socket
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rough
        nt.links.new(src, mul.inputs[0])
        nt.links.new(mul.outputs[0], b.inputs["Roughness"])
    return m


def clear_mat(name, color, alpha, rough=0.15, emit=0.0):
    """Tinted see-through film: alpha = how much of the surface shows."""
    m = principled(name, color, rough=rough, emit=emit)
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
    m.surface_render_method = "BLENDED"
    return m


def recentre(o):
    """Curve origin to its middle, so pop_in scales it in place (not about the world origin)."""
    pts = [p for sp in o.data.splines for p in sp.points]
    c = sum((p.co.xyz for p in pts), Vector()) / len(pts)
    for p in pts:
        p.co = (*(p.co.xyz - c), 1)
    o.location = c
    return o


def mesh_obj(name, verts, faces, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if smooth:
        me.shade_smooth()
    return o


def grain_mat(name, c):
    """Quartz / sandstone grain: speckled colour and a pitted surface."""
    m = principled(name, c, rough=0.62)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 5.0, 8.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.36, (c[0] * 0.45, c[1] * 0.4, c[2] * 0.4, 1)
    e[1].position, e[1].color = 0.62, (min(1, c[0] * 1.25), min(1, c[1] * 1.3), min(1, c[2] * 1.4), 1)
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.6, 0.08
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def grain_meshes(mats, r=1.0):
    """Lumpy sand-grain shapes (unit radius), one mesh per material."""
    out = []
    for i, m in enumerate(mats):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
        off = Vector((i * 7.3, 2.1, 5.5))
        for v in bm.verts:
            n = v.co.normalized()
            k = 1 + 0.3 * noise.noise(n * 1.3 + off) + 0.1 * noise.noise(n * 3.5 + off)
            v.co = Vector((n.x * 1.08, n.y, n.z * 0.92)) * k * r
        me = bpy.data.meshes.new(f"Grain{i}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        me.shade_smooth()
        out.append(me)
    return out


def inst(name, me, loc, scale, rnd):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.scale = loc, (scale,) * 3
    o.rotation_euler = [rnd.uniform(0, 6.28) for _ in range(3)]
    return o


def foot_faces(me, groups, side, zmax):
    """Face indices of a shoe: every vertex mostly weighted to that side's foot bones and below zmax (local)."""
    import re
    pat = re.compile(rf"(^|_)(foot|ball|foot_end)_{side}(_\d+)?$")
    ids = {g.index for g in groups if pat.search(g.name)}
    ok = []
    for v in me.vertices:
        ws = [(g.weight, g.group) for g in v.groups]
        ok.append(bool(ws) and max(ws)[1] in ids)
    return [p.index for p in me.polygons if all(ok[i] for i in p.vertices)]


def make_sneaker(person, name):
    """The man's own left shoe as a loose prop (origin at the sole centre, toe toward -Y), opening capped dark."""
    m = person.meshes[0]
    bpy.context.view_layer.update()
    faces = set(foot_faces(m.data, m.vertex_groups, "l", None))
    ev = m.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(ev.to_mesh())
    bm.transform(m.matrix_world)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in faces], context="FACES")
    open_e = [e for e in bm.edges if e.is_boundary]
    cap = bmesh.ops.holes_fill(bm, edges=open_e, sides=0)["faces"] if open_e else []
    for f in bm.faces:
        f.material_index = 0
    for f in cap:
        f.material_index = 1
    bm.faces.index_update()
    caps = {f.index for f in cap}
    xs, ys, zs = zip(*[v.co for v in bm.verts])
    c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    bmesh.ops.translate(bm, verts=bm.verts, vec=-c)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.material_index = 1 if f.material_index == 1 and f.index in caps else 0
    me.materials.append(m.material_slots[len(m.material_slots) - 1].material)
    me.materials.append(principled(name + "Inside", (0.02, 0.018, 0.016), rough=0.95))
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    print(f"[quicksand] {name}: {len(me.polygons)} faces, size {tuple(round(v, 3) for v in o.dimensions)}", flush=True)
    return o


def dye_shoes(person):
    """Both shoes get a red upper and keep their white sole: the scan's own texture times a colour chosen by the
    rest-pose height (vertex attribute), so stitching and panels stay. Returns the material."""
    m = person.meshes[0]
    m.data = m.data.copy()
    me = m.data
    z = [(m.matrix_world @ v.co).z for v in me.vertices]
    fl = foot_faces(me, m.vertex_groups, "l", None) + foot_faces(me, m.vertex_groups, "r", None)
    lo = min(z[i] for f in fl for i in me.polygons[f].vertices)
    at = me.attributes.new("restz", "FLOAT", "POINT")
    at.data.foreach_set("value", [v - lo for v in z])
    mat = m.material_slots[0].material.copy()
    mat.name = "RedSneaker"
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    src = b.inputs["Base Color"].links[0].from_socket
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "restz"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.026, 0.031
    nt.links.new(a.outputs["Fac"], mr.inputs["Value"])
    gm = nt.nodes.new("ShaderNodeGamma")                     # the white texture's seams, made to show
    gm.inputs["Gamma"].default_value = 3.0
    nt.links.new(src, gm.inputs["Color"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    nt.links.new(mr.outputs["Result"], mx.inputs["Factor"])
    nt.links.new(gm.outputs["Color"], mx.inputs["A"])
    mx.inputs["B"].default_value = (0.85, 0.03, 0.025, 1)
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    for l in list(b.inputs["Emission Color"].links):
        nt.links.remove(l)
    b.inputs["Emission Strength"].default_value = 0.0
    me.materials.append(mat)
    for f in fl:
        me.polygons[f].material_index = len(me.materials) - 1
    return mat


def knit_mat(k=1.0):
    """Muddy knitted sock: off-white ribs with brown mud patches."""
    m = principled("MuddySock", (0.8, 0.78, 0.72), rough=0.95)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 16.0 * k
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.46, (0.8, 0.78, 0.72, 1)
    e[1].position, e[1].color = 0.56, (0.2, 0.12, 0.06, 1)
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 70.0 * k
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.5
    bp.inputs["Distance"].default_value = 0.004
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def world_switch(sc, spans, total):
    """Camera rays see the HDRI on the beach and the signature light blue inside `spans` (the stage shots)."""
    nt = sc.world.node_tree
    outn = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    src = outn.inputs["Surface"].links[0].from_socket
    blue = nt.nodes.new("ShaderNodeBackground")
    blue.inputs["Color"].default_value = (0.3, 0.55, 1.0, 1)
    lp = nt.nodes.new("ShaderNodeLightPath")
    on = nt.nodes.new("ShaderNodeValue")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[0])
    nt.links.new(on.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mix.inputs["Fac"])
    nt.links.new(src, mix.inputs[1])
    nt.links.new(blue.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], outn.inputs["Surface"])
    ks = [(1, 0.0)]
    for a, b in spans:
        ks += [(a, 1.0), (b + 1, 0.0)]
    pl.key_socket(on.outputs[0], [k for k in ks if k[0] <= total])
    for fc in gp.anim_fcurves(nt.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


# ================================================================ beach
def build_beach(sc):
    s = outdoor.build("beach", seed=7)
    for o in s["objects"]:
        if o.name.startswith(("beach_Lantern", "beach_coast_rocks", "beach_sand_rocks")):
            for c in list(o.children_recursive) + [o]:
                bpy.data.objects.remove(c)
            continue
        if o.type == "LIGHT":
            o.rotation_euler = (math.radians(48), 0, math.radians(-30))
            o.data.energy = 2.6
    g = next(o for o in s["objects"] if o.name.startswith("Ground_"))
    g.data.materials[0] = outdoor.pbr_material("sand_01", 2.6, name="BeachSand", tint=(0.485, 0.9, 1.12), fade=(38, 58))
    for nd in g.data.materials[0].node_tree.nodes:
        if nd.type == "NORMAL_MAP":
            nd.inputs["Strength"].default_value = 0.45
    # the pool: overlapping soft-edged patches of darker wet sand, the top one jiggles (Wave modifier)
    for i, (x, y, r) in enumerate(((0.0, 0.1, 1.75), (-0.9, 0.5, 1.2), (0.95, -0.35, 1.15))):
        outdoor.plane(f"PoolDamp{i}", 2 * r + 0.6, wet_sand(f"Damp{i}", 0.66, 0.6, fade=(r * 0.6, r)),
                      loc=(x, y, 0.003 + 0.001 * i))
    n = 150
    R = 1.5
    vs = [(-R + 2 * R * i / n, -R + 2 * R * j / n, 0) for j in range(n + 1) for i in range(n + 1)]
    fs = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
          for j in range(n) for i in range(n)]
    pool = mesh_obj("PoolSurface", vs, fs, wet_sand("PoolWet", 0.42, 0.22, fade=(1.0, 1.42)), loc=(0, 0, 0.012), smooth=True)
    wv = pool.modifiers.new("Jiggle", "WAVE")
    wv.height, wv.width, wv.narrowness, wv.speed = 0.011, 0.16, 12.0, 0.011
    wv.time_offset, wv.lifetime, wv.damping_time = -200, 0, 10
    wv.falloff_radius = 1.3
    return pool


def collar(name, r, mat):
    """Lumpy ring of pushed-up wet sand where a leg or the waist goes in."""
    bm = bmesh.new()
    n, k = 72, 12
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        w = 0.35 * r * (1 + 0.5 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, r * 9))))
        for j in range(k):
            b = 2 * math.pi * j / k
            q = r + w * math.cos(b)
            z = max(-0.02, 0.16 * r * math.sin(b)) * (1 + 0.8 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, b))))
            vs.append(bm.verts.new((q * math.cos(a), q * math.sin(a), z)))
    for i in range(n):
        for j in range(k):
            bm.faces.new((vs[i * k + j], vs[((i + 1) % n) * k + j], vs[((i + 1) % n) * k + (j + 1) % k], vs[i * k + (j + 1) % k]))
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def build_tide():
    """Thin sheet of sea with a wavy foam edge; its local y=0 is the front edge, the water lies behind (+Y)."""
    edge = lambda x: 0.35 * math.sin(x * 0.7 + 1) + 0.16 * math.sin(x * 1.9) + 0.06 * math.sin(x * 5.3)   # noqa: E731
    xs = [-16 + 32 * i / 240 for i in range(241)]
    vs = [(x, edge(x), 0) for x in xs] + [(x, 26.0, 0) for x in xs]
    m = clear_mat("TideWater", (0.03, 0.2, 0.23), 0.62, rough=0.04)
    nt = m.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.5
    nz.inputs["Detail"].default_value = 5
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.05
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    sheet = mesh_obj("Tide", vs, [(i, i + 1, 242 + i, 241 + i) for i in range(240)], m)
    # foam: white band broken up by noise
    f = principled("Foam", (0.95, 0.97, 0.98), rough=0.8)
    nt = f.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexNoise")
    vo.inputs["Scale"].default_value = 11.0
    vo.inputs["Detail"].default_value = 8
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = 0.42, 0.56
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    nt.links.new(vo.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Alpha"])
    f.surface_render_method = "BLENDED"
    objs = [sheet]
    for k, (a, b, z) in enumerate(((-0.05, 0.28, 0.012), (0.75, 0.95, 0.008), (2.0, 2.3, 0.008))):
        vs = [(x, edge(x) + a, z) for x in xs] + [(x, edge(x) + b, z) for x in xs]
        objs.append(mesh_obj(f"Foam{k}", vs, [(i, i + 1, 242 + i, 241 + i) for i in range(240)], f))
    e = empty("TideMove")
    for o in objs:
        keep(o, e)
        o.visible_shadow = False
    return e, objs


def build_seesaw(shoe_src):
    """A plank over a boulder: the car on the far end, one sneaker on the near end, level."""
    wood = outdoor.pbr_material("weathered_planks", 1.6, name="Plank")
    st.place_prop("boulder_01", "SeeBoulder", tuple(SEE), rot_z=30)
    bpy.context.view_layer.update()
    root = bpy.data.objects["SeeBoulder"]
    ms = [c for c in root.children_recursive if c.type == "MESH" and not c.hide_render]
    mn, mx = yw.bounds(ms)
    k = 1.2 / (mx.z - mn.z)
    root.scale = tuple(v * k for v in root.scale)
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(ms)
    root.location += Vector((SEE.x - (mn.x + mx.x) / 2, SEE.y - (mn.y + mx.y) / 2, -0.06 - mn.z))
    piv = empty("SeePivot", SEE + Vector((0, 0, 1.1)))
    plank = box("SeePlank", SEE + Vector((-0.95, -3.4, 1.1)), SEE + Vector((0.95, 3.9, 1.2)), wood, bevel=0.015)
    keep(plank, piv)
    car, cm = pl.import_scaled(("models", "ace_11_car", "scene.gltf"), "Car", 1.45, SEE + Vector((0, 1.9, 1.2)), rot_deg=90)
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(cm)
    print(f"[quicksand] car spans {tuple(round(v, 2) for v in mx - mn)}", flush=True)
    keep(car, piv)
    shoe = shoe_src.copy()
    shoe.name = "SeeShoe"
    bpy.context.scene.collection.objects.link(shoe)
    shoe.location, shoe.rotation_euler = SEE + Vector((0.0, -3.0, 1.2)), (0, 0, math.radians(55))
    keep(shoe, piv)
    return piv, car, shoe


# ================================================================ cutaway stage
def build_stage(rnd):
    """Returns dict of animated parts. Local frame: C, x right, y away from the camera, z up (0 = surface)."""
    prof = []
    for i in range(41):
        a = math.pi * i / 40
        ca, sa = math.cos(a), math.sin(a)
        prof.append((-PW * math.copysign(abs(ca) ** 0.55, ca), -PD * abs(sa) ** 0.6))
    sand = outdoor.pbr_material("sand_01", 1.5, name="CutSand", tint=(0.485, 1.0, 1.0))
    damp = wet_sand("CutDamp", 0.6, 0.6, tile=1.5)
    W2, H2 = 4.5, 4.5
    rx = (math.pi / 2, 0, 0)
    # front face with the pool cut out (drawn in XY, stood up so the texture is not smeared)
    vs = [(-W2, 0, 0)] + [(x, z, 0) for x, z in prof] + [(W2, 0, 0), (W2, -H2, 0), (-W2, -H2, 0)]
    mesh_obj("CutFace", vs, [tuple(range(len(vs)))], sand, loc=C + Vector((0, -FY, 0)), rot=rx)
    # back wall of the pool and its curved bottom
    mesh_obj("CutBack", [(x, z, 0) for x, z in prof], [tuple(range(len(prof)))], damp, loc=C + Vector((0, FY, 0)), rot=rx)
    vs = [(x, -FY, z) for x, z in prof] + [(x, FY, z) for x, z in prof]
    n = len(prof)
    mesh_obj("CutFloor", vs, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], damp, loc=C, smooth=True)
    # dry sand on top: left, right, behind
    for nm, x0, x1, y0, y1 in (("L", -W2, -PW, -FY, 5), ("R", PW, W2, -FY, 5), ("B", -PW, PW, FY, 5)):
        outdoor.plane(f"CutTop{nm}", 0, sand, loc=C + Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0)), sx=x1 - x0, sy=y1 - y0)
    # the quicksand itself: a see-through tan front and top
    film = clear_mat("CutFilm", (0.7, 0.45, 0.2), 0.14, rough=0.2)
    mesh_obj("CutGlass", [(x, z, 0) for x, z in prof], [tuple(range(len(prof)))], film, loc=C + Vector((0, -FY + 0.01, -0.01)), rot=rx)
    outdoor.plane("CutSurface", 0, clear_mat("CutTopFilm", (0.5, 0.35, 0.18), 0.85, rough=0.15),
                  loc=C + Vector((0, 0, -0.012)), sx=2 * PW, sy=2 * FY)
    mats = [grain_mat(f"GrainM{i}", c) for i, c in enumerate(
        ((0.5, 0.27, 0.08), (0.62, 0.4, 0.16), (0.34, 0.16, 0.05), (0.68, 0.55, 0.36)))]
    grains = grain_meshes(mats)
    # loose grains hanging in the pool (one static joined cloud per mesh would be lighter; 220 instances are fine)
    inside = lambda x, z: z > -PD * (1 - min(1, abs(x) / PW) ** 2.6) + 0.1       # noqa: E731
    k = 0
    while k < 230:
        x, z = rnd.uniform(-PW, PW), rnd.uniform(-PD, -0.05)
        if inside(x, z):
            inst(f"Loose{k}", rnd.choice(grains), C + Vector((x, rnd.uniform(-0.1, FY - 0.05), z)), rnd.uniform(0.016, 0.034), rnd)
            k += 1
    return grains


def packed_layer(grains, feet, f_spread, f_pack, f_loose, f_end, rnd):
    """Magenta-tinted grains that crowd in round both shins on f_pack and drift apart again from f_loose."""
    m = principled("PackGlow", (0.9, 0.02, 0.4), rough=0.35, emit=0.35, coat=0.4)
    me = [g.copy() for g in grains[:2]]
    for g in me:
        g.materials.clear()
        g.materials.append(m)
    objs = []
    for s_, ft in enumerate(feet):
        for i in range(75):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(0.085, 0.17)
            h = rnd.uniform(-0.06, 0.34)
            tgt = ft + Vector((r * math.cos(a), r * math.sin(a) * 0.9, h))
            out = Vector((math.cos(a), math.sin(a) * 0.4, rnd.uniform(-0.1, 0.8))) * rnd.uniform(0.3, 0.65)
            o = inst(f"Pack{s_}_{i}", rnd.choice(me), tgt, rnd.uniform(0.022, 0.034), rnd)
            d = rnd.randint(0, 6)
            far = tgt + out * 0.8
            anim.keys(o, "location", [(f_spread, tuple(tgt + out)), (f_pack + d, tuple(tgt)), (f_loose + d * 2, tuple(tgt)),
                                      (f_end, tuple(far))])
            objs.append(o)
    return objs


def build_macro(grains, f_in, f_soup, f_end, rnd):
    """Grain macro: a loose stack with blue water in the gaps; at f_soup the grains let go and swirl."""
    mesh_obj("MacroBack", [(-4, -5, 0), (4, -5, 0), (4, 5, 0), (-4, 5, 0)], [(0, 1, 2, 3)],
             principled("MacroBlue", (0.01, 0.16, 0.8), rough=0.4, emit=0.9), loc=G + Vector((0, 1.15, 0)), rot=(math.pi / 2, 0, 0))
    r = 0.172
    frames = list(range(f_in - 2, f_end + 3, 2))
    k = 0
    for iy in range(3):
        for iz in range(-9, 10):
            for ix in range(-6, 7):
                if rnd.random() < 0.1:
                    continue
                p = Vector(((ix + 0.5 * (iz % 2)) * 0.39 + 0.1 * iy, iy * 0.36 - 0.1, iz * 0.335 + 0.1 * iy))
                p += Vector([rnd.uniform(-0.03, 0.03) for _ in range(3)])
                o = inst(f"Macro{k}", rnd.choice(grains), G + p, r * rnd.uniform(0.9, 1.12), rnd)
                k += 1
                ph = rnd.uniform(0, 6.28)
                vals, rots, rot0 = [], [], Vector(o.rotation_euler)
                spin = Vector([rnd.uniform(-1.3, 1.3) for _ in range(3)])
                for f in frames:
                    q = p + Vector((math.sin(f * 1.1 + ph), 0, math.cos(f * 0.9 + ph))) * 0.006
                    t = max(0.0, (f - f_soup) / 24.0)
                    e = min(1.0, t * 1.6)
                    sw = noise.noise_vector(p * 0.55 + Vector((0, 0, t * 0.5)))
                    q = q * (1 + 0.3 * e) + Vector((sw.x, sw.y * 0.4, sw.z)) * (0.55 * e) + Vector((0, 0, -0.22 * t))
                    vals.append(G + q)
                    rots.append(rot0 + spin * t)
                mm.write_keys(o, "location", frames, vals)
                mm.write_keys(o, "rotation_euler", frames, rots)
    print(f"[quicksand] macro: {k} grains", flush=True)


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    roster = w.script["roster"]
    rnd = random.Random(12)
    rad = math.radians

    # ------------------------------------------------ beach set + people on it
    before = set(bpy.data.objects)
    build_beach(sc)
    man = Actor(roster["male"], Vector((0, 0, 0)), 1.8)
    man.tee("@WhyInsideFilms", 0.034)
    dye_shoes(man.p)
    sneaker = make_sneaker(man.p, "LostShoe")
    wom = Actor(roster["female"], Vector((0, 0, 0)), 1.68)
    end = Actor(roster["male"], Vector((0, 0, 0)), 1.8)
    end.tee("@WhyInsideFilms", 0.034)
    em = end.p.meshes[0]
    em.data = em.data.copy()
    em.data.materials.append(knit_mat(em.matrix_world.to_scale().x))
    slot = len(em.data.materials) - 1
    for sd in "lr":
        for i in foot_faces(em.data, em.vertex_groups, sd, None):
            em.data.polygons[i].material_index = slot

    damp = wet_sand("CollarSand", 0.5, 0.35, tile=0.8)
    # ---- shots 1-2: steps in, sinks to the knees, freezes
    f_grabs, f_waits = W("grabs", 2), W("waits", 2)
    stepin = dict(upperleg_l=(-24, 0, 0), lowerleg_l=(16, 0, 0), upperleg_r=(12, 0, 0), lowerleg_r=(8, 0, 0))
    out_arms = lambda k=0.0: {**man.off("l", 0.72 + k, 0.25, -0.42), **man.off("r", 0.72 - k, 0.25, -0.42)}     # noqa: E731
    man.relaxed(1, head=(26, 0, 0), spine=(8, 0, 0), **stepin, **man.soft())
    man.put(1, Vector((0, 0, 0)), 0.0, dz=-0.03)
    man.put(s[1][1] - 4, Vector((0, 0, 0)), 0.0, dz=-0.1)
    man.P.pose(s[1][1] - 6, **man.hang("l"), **man.hang("r"))
    man.P.pose(s[2][0] + 6, **out_arms(), head=(30, 0, 0), spine_02=(10, 0, 0))
    man.put(f_grabs + 6, Vector((0, 0, 0)), 0.0, dz=-0.46)
    man.P.pose(f_grabs + 8, **out_arms(0.12), head=(26, 0, 6), spine_02=(4, 0, 5))
    man.P.pose(f_waits - 2, **out_arms(-0.08), head=(6, 0, -4), spine_02=(0, 0, -3))
    man.P.pose(s[2][1], **out_arms(), head=(2, 0, 4), spine_02=(0, 0, 0))
    man.put(s[2][1], Vector((0, 0, 0)), 0.0, dz=-0.5)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    ankle_l, ankle_r = man.bone_w("foot_l"), man.bone_w("foot_r")
    toe = man.bone_w("ball_l")
    cols = []
    for f, d in ((1, 0), (f_grabs - 3, 0), (f_grabs + 3, 15), (f_waits - 2, 12), (f_waits + 6, 3), (W("yank", 9), 0), (W("yank", 9) + 5, 13),
                 (W("Worst", 9) - 2, 10), (W("Worst", 9) + 4, 0), (s[10][0], 12), (W("back", 10) + 4, 2), (W("tide", 12) + 4, 2),
                 (W("tide", 12) + 14, 14), (W("stuck", 12) + 10, 12), (s[13][1], 4)):
        man.yelp(f, d)
    for nm, p, r in (("L", ankle_l.lerp(toe, 0.35), 0.15), ("R", ankle_r, 0.13)):
        c = collar(f"Collar{nm}", r, damp)
        c.location = (p.x, p.y, 0.008)
        cols.append(c)
    waist_c = collar("CollarWaist", 0.25, damp)
    waist_c.location = (0, 0, 0.008)
    hide_keys(cols, [(1, False), (s[2][1] + 1, True)])
    hide_keys([waist_c], [(1, True), (s[9][0] - 6, False), (s[14][0], True)])
    # bubbles popping round the foot and later round the legs
    bub_m = wet_sand("BubbleSand", 0.62, 0.15, tile=0.6)
    for i in range(26):
        f0 = 1 + i * 4 - 3 if i < 18 else s[9][0] + (i - 18) * 11
        a = rnd.uniform(0, 6.28)
        c = toe if i < 12 else Vector((0, -0.1, 0))
        rr = rnd.uniform(0.13, 0.22) if i < 12 else rnd.uniform(0.28, 0.5)
        r = rnd.uniform(0.012, 0.026)
        b = ball(f"Bub{i}", r, (c.x + rr * math.cos(a), c.y + rr * math.sin(a), 0.012), bub_m, seg=16)
        a0 = max(1, f0)
        anim.keys(b, "scale", [(a0, (0.1, 0.1, 0.1)), (a0 + 9, (1, 1, 0.9))])
        hide_keys([b], [(1, a0 > 1), (a0, False), (a0 + 11, True)])

    # the woman watches, hands up to her mouth (shot 2)
    yaw_kw = pl.yaw_to(Vector((0, 0, 0)) - K_WATCH)
    wom.put(1, K_WATCH, yaw_kw)
    wom.relaxed(1, **wom.soft())
    wom.P.pose(f_grabs, **wom.hang("l"), **wom.hang("r"), head=(12, 0, 0))
    mouth = {sd: wom.arm(sd, wom.headp + Vector((0.05 * k, -0.17, -0.07)), pole=(k * 0.7, -0.2, -1)) for sd, k in (("l", 1), ("r", -1))}
    wom.P.pose(f_grabs + 8, **mouth["l"], **mouth["r"], head=(14, 0, 0))

    # ---- shot 9: the tug of war
    f9, f_yank, f_worst, f_ever = s[9][0], W("yank", 9), W("Worst", 9), W("ever", 9)
    d_kr = K_ROPE.normalized()
    yaw_mr, yaw_wr = pl.yaw_to(K_ROPE), pl.yaw_to(-K_ROPE)
    m_hold = lambda fwd: {**man.arm("l", Vector((0.05, -fwd, 1.3)), pole=(0.7, 0.2, -1)),           # noqa: E731
                          **man.arm("r", Vector((-0.04, -fwd + 0.1, 1.3)), pole=(-0.7, 0.2, -1))}
    w_hold = lambda fwd, z=1.02: {**wom.arm("l", Vector((0.04, -fwd, z)), pole=(0.8, 0.3, -1)),      # noqa: E731
                                  **wom.arm("r", Vector((-0.04, -fwd + 0.12, z)), pole=(-0.8, 0.3, -1))}
    grip_m = {**man.grip("l"), **man.grip("r")}
    grip_w = {**wom.grip("l"), **wom.grip("r")}
    zero_m = dict(upperleg_l=(0, 0, 0), lowerleg_l=(0, 0, 0), upperleg_r=(0, 0, 0), lowerleg_r=(0, 0, 0))
    man.put(f9 - 6, Vector((0, 0, 0)), yaw_mr, dz=-0.9)
    man.P.pose(f9 - 6, **m_hold(0.46), **grip_m, **zero_m, head=(4, 0, 0), spine_02=(6, 0, 0))
    man.P.pose(f_yank + 5, **m_hold(0.56), head=(-6, 0, 0), spine_02=(16, 0, 0))
    man.P.pose(f_worst - 2, **m_hold(0.54), head=(0, 0, 0), spine_02=(13, 0, 0))
    man.P.pose(f_worst + 8, **m_hold(0.5), head=(6, 0, 52), spine_02=(6, 0, 22))                  # deadpan look at us
    man.P.pose(f_ever - 1, **m_hold(0.5), head=(4, 0, 54), spine_02=(6, 0, 22))
    man.P.pose(f_ever + 5, **m_hold(0.42), head=(8, 0, 0), spine_02=(2, 0, 0))
    wom.P.pose(f9 - 8, **wom.hang("l"), **wom.hang("r"))
    heels = dict(upperleg_l=(-34, 0, 0), lowerleg_l=(22, 0, 0), upperleg_r=(-12, 0, 0), lowerleg_r=(30, 0, 0))
    hip_h = wom.hip_off.z
    wom.put_hip(f9 - 6, K_ROPE + Vector((0, 0, hip_h - 0.02)), yaw_wr, rad(-4))
    wom.P.pose(f9 - 6, **w_hold(0.42), **grip_w, **heels, head=(6, 0, 0), spine_02=(4, 0, 0))
    for i, f in enumerate(range(f_yank - 2, f_ever - 4, 8)):                                     # heave, heave
        hv = i % 2 == 0
        wom.put_hip(f, K_ROPE + d_kr * (0.14 if hv else 0.06) + Vector((0, 0, hip_h - (0.2 if hv else 0.12))), yaw_wr,
                    rad(-27 if hv else -17))
        wom.P.pose(f, **w_hold(0.3 if hv else 0.44), **heels, head=(-8 if hv else 4, 0, 0), spine_02=(-4 if hv else 4, 0, 0))
    sit = dict(upperleg_l=(-82, 0, 0), lowerleg_l=(26, 0, 0), upperleg_r=(-76, 0, 0), lowerleg_r=(38, 0, 0))
    wom.put_hip(f_ever + 5, K_ROPE + d_kr * 0.5 + Vector((0, 0, 0.13)), yaw_wr, rad(-12))         # sits down hard
    wom.P.pose(f_ever + 5, **sit, **w_hold(0.36, 1.1), head=(8, 0, 0), spine_02=(8, 0, 0))
    wom.put_hip(s[9][1] + 4, K_ROPE + d_kr * 0.5 + Vector((0, 0, 0.13)), yaw_wr, rad(-12))
    # rope from his fists to hers, tail on the sand
    sc.frame_set(f9)
    bpy.context.view_layer.update()
    hm = (man.bone_w("middle_01_l") + man.bone_w("middle_01_r")) / 2
    hw = (wom.bone_w("middle_01_l") + wom.bone_w("middle_01_r")) / 2
    em_, ew_ = empty("RopeMan", hm), empty("RopeWom", hw)
    mm.pin(em_, man.rig, man.p.bone("hand_l"), f9)
    mm.pin(ew_, wom.rig, wom.p.bone("hand_l"), f9)
    side = (hw - hm).normalized()
    rope_m = principled("Rope", (0.62, 0.42, 0.2), rough=0.9)
    nt = rope_m.node_tree
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value, wv.bands_direction = 26.0, "DIAGONAL"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Distance"].default_value = 0.01
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    tail = hw + side * 0.22
    ctl = [tail, tail + side * 0.12 + Vector((0, 0, -0.16)), Vector((tail.x - 0.2, tail.y - 0.06, 0.32)),
           Vector((tail.x - 0.18, tail.y - 0.2, 0.03)), Vector((tail.x - 0.05, tail.y - 0.5, 0.022)), Vector((tail.x + 0.3, tail.y - 0.62, 0.022))]
    for _ in range(3):                                            # rounded: the rope hangs, it has no corners
        ctl = [ctl[0]] + [q for a_, b_ in zip(ctl, ctl[1:]) for q in (a_.lerp(b_, 0.25), a_.lerp(b_, 0.75))] + [ctl[-1]]
    pts = [hm - side * 0.16, hm, hm.lerp(hw, 0.5) - Vector((0, 0, 0.02)), hw] + ctl
    rope = pl.wire_curve("Rope", pts, rope_m, radius=0.017, hooks=[em_, em_, None, ew_] + [ew_] * 6 + [None] * (len(ctl) - 6))
    mid = empty("RopeMid", pts[2])
    for f in range(f9 - 6, s[9][1] + 6, 2):                       # the middle follows halfway between the fists
        sc.frame_set(f)
        bpy.context.view_layer.update()
        q = (em_.matrix_world.translation + ew_.matrix_world.translation) / 2 - Vector((0, 0, 0.02))
        mid.location = q
        mid.keyframe_insert("location", frame=f)
    sc.frame_set(f9)
    bpy.context.view_layer.update()
    hk = rope.modifiers.new("Hook.mid", "HOOK")
    hk.object = mid
    hk.vertex_indices_set([2])
    hk.matrix_inverse = mid.matrix_world.inverted()
    hide_keys([rope], [(1, True), (f9 - 6, False), (s[9][1] - 1, True)])

    # ---- shot 10: sits back, arms wide, like a lounger
    f10, f_back = s[10][0], W("back", 10)
    lean = lambda p, z: dict(hip=Vector((0, 0.1, z)), yaw=0.0, pitch=rad(p))     # noqa: E731
    wide = {**man.off("l", 0.86, -0.22, -0.36, pole=(0, 0.3, -1)), **man.off("r", 0.86, -0.22, -0.36, pole=(0, 0.3, -1))}
    man.put(f9, Vector((0, 0, 0)), yaw_mr, dz=-0.9)
    man.put(s[9][1], Vector((0, 0, 0)), yaw_mr, dz=-0.9)
    man.put_hip(f10 + 2, **lean(-6, -0.06))
    man.P.pose(f10 + 2, **out_arms(), **man.soft(), **zero_m, head=(6, 0, 0), spine_02=(2, 0, 0))
    man.put_hip(f_back + 8, **lean(-52, 0.0))
    man.P.pose(f_back + 8, **wide, upperleg_l=(6, 0, 0), upperleg_r=(6, 0, 0), head=(26, 0, 0), spine_02=(-4, 0, 0))
    man.put_hip(s[10][1] + 4, **lean(-56, 0.01))
    man.P.pose(s[10][1] + 4, **wide, head=(30, 0, 0))

    # ---- shot 12: the tide comes for him
    f12, f_stuck = s[12][0], W("stuck", 12)
    tide, tide_objs = build_tide()
    anim.keys(tide, "location", [(f12 - 4, (0, 5.2, 0.02)), (f_stuck + 2, (0, 1.5, 0.026)), (s[13][1], (0, 0.75, 0.03))])
    hide_keys(tide_objs, [(1, True), (f12 - 4, False), (s[14][0], True)])
    man.put_hip(f12 - 2, Vector((0, 0, -0.07)), 0.0, rad(-8))
    man.P.pose(f12 - 2, **out_arms(), head=(4, 0, 0), spine_02=(0, 0, 0), **zero_m)
    f_tide = W("tide", 12)
    man.P.pose(f_tide, **out_arms(0.05), head=(4, 0, 8), spine_02=(0, 0, 6))
    man.P.pose(f_tide + 12, **out_arms(-0.05), head=(0, 0, 52), spine_02=(0, 0, 26))              # looks over his shoulder
    man.P.pose(f_stuck - 2, **out_arms(0.05), head=(0, 0, 50), spine_02=(0, 0, 24))
    man.P.pose(f_stuck + 9, **out_arms(0.1), head=(-4, 0, -8), spine_02=(0, 0, -4))               # back to us: help?
    man.put_hip(s[13][1], Vector((0, 0, -0.07)), 0.0, rad(-8))

    # ---- shot 13: she calls for rescue, closed grip on the phone, waving with the other arm
    f13 = s[13][0]
    ear_r = wom.arm("r", wom.headp + Vector((-0.165, -0.07, 0.015)), pole=(-0.8, -0.3, -1))
    wom.P.pose(f13 - 8, head=(0, 0, 0), spine_02=(0, 0, 0), upperleg_l=(0, 0, 0), lowerleg_l=(0, 0, 0),
               upperleg_r=(0, 0, 0), lowerleg_r=(0, 0, 0), **ear_r, **wom.grip("r", 42, 18), **wom.grip("l", 12, 4))
    yaw_c = rad(16)
    wom.put(f13 - 8, K_CALL, yaw_c)
    for i, f in enumerate([*range(f13 - 6, s[13][1] - 4, 8), s[13][1]]):
        wom.P.pose(f, **wom.off("l", 0.34 + (0.16 if i % 2 else -0.1), 0.12, 0.86, pole=(1, 0, 0.1)), **ear_r,
                   head=(0, 0, 8 if i % 4 < 2 else -4), spine_02=(0, 0, 3 if i % 2 else -2))
    ph = pl.phone("RescueCall")
    sc.frame_set(f13 + 4)
    bpy.context.view_layer.update()
    yh = wom.p.root.rotation_euler.z
    ph.rotation_euler = (rad(22), 0, yh + rad(90))
    ph.location = wom.head_w() + Matrix.Rotation(yh, 3, "Z") @ Vector((-0.105, -0.055, 0.05))
    bpy.context.view_layer.update()
    mm.pin(ph, wom.rig, wom.p.bone("hand_r"), f13 + 4)
    hide_keys([ph] + list(ph.children_recursive), [(1, True), (f13 - 8, False), (s[14][0], True)])
    hide_keys(wom.p.meshes, [(1, False), (s[9][1] + 6, True), (f13 - 3, False)])      # out of the tide shot's way

    # ---- shot 14: free, beside her, in socks
    f14 = s[14][0]
    yaw_e = rad(14)
    end_sit = dict(upperleg_l=(-82, 0, 5), lowerleg_l=(10, 0, 0), upperleg_r=(-90, 0, -5), lowerleg_r=(24, 0, 0))
    prop = {**end.off("l", 0.34, -0.46, -0.72), **end.off("r", 0.34, -0.46, -0.72)}
    end.put_hip(1, END + Vector((0, 0, 0.13)), yaw_e, rad(-14))
    end.P.pose(1, **end_sit, **prop, **end.soft(), head=(8, 0, 0), spine_02=(4, 0, 0))
    f_sh, f_be = W("shoes", 14), W("beach", 14)
    end.P.pose(f14 + 8, head=(6, 0, -14))
    end.P.pose(f_sh - 2, head=(26, 0, 0))
    for sd in "lr":
        end.p.bone(f"foot_{sd}").scale = (0.93, 0.93, 0.93)
    for i, f in enumerate(range(f14, f_be + 10, 5)):
        k = 1 if i % 2 else -1
        end.P.pose(f, foot_l=(12 * k, 0, 8), foot_r=(-12 * k, 0, -8), ball_l=(14 * k, 0, 0), ball_r=(-14 * k, 0, 0))
    hide_keys(end.p.meshes + end.prints, [(1, True), (f14, False)])
    hide_keys(man.p.meshes + man.prints, [(1, False), (f14, True)])
    k_end = END + Vector((0.62, 0.2, 0))
    wom.put(s[13][1], K_CALL, yaw_c)
    wom.put(f14, k_end, rad(-12))                    # shot 14 opens on a cut: everyone changes place on it
    hips = {**wom.arm("l", Vector((0.2, -0.04, 1.0)), pole=(1, 0.3, 0)), **wom.arm("r", Vector((-0.2, -0.04, 1.0)), pole=(-1, 0.3, 0))}
    wom.P.pose(f14, **hips, **wom.soft(), head=(14, 0, -12), spine_02=(0, 0, 0))
    wom.P.pose(f_sh, **hips, head=(24, 0, -16))
    wom.P.pose(f_sh + 14, **hips, head=(18, 0, -4))
    # the sneaker surfaces, burps, sinks, comes back up for a last look
    f_ten = W("ten", 14)
    sneaker.rotation_mode = "XYZ"
    nose = (rad(-58), 0, rad(35))
    anim.keys(sneaker, "location", [(f_be - 8, (0.05, -0.1, -0.36)), (f_be + 6, (0.05, -0.1, 0.03)), (f_ten - 2, (0.05, -0.1, 0.0)),
                                    (total, (0.05, -0.1, -0.075))])
    anim.keys(sneaker, "rotation_euler", [(f_be - 8, nose), (f_be + 6, (rad(-44), 0, rad(30))), (total, (rad(-66), 0, rad(44)))])
    hide_keys([sneaker], [(1, True), (f_be - 8, False)])
    burp = ball("Burp", 0.05, (0.17, -0.22, 0.015), bub_m, seg=24)
    anim.keys(burp, "scale", [(f_be + 6, (0.1, 0.1, 0.1)), (f_ten - 3, (1.1, 1.1, 1.0))])
    hide_keys([burp], [(1, True), (f_be + 6, False), (f_ten, True)])

    # ---- shot 8b: seesaw
    piv, car, see_shoe = build_seesaw(sneaker)
    see_shoe.animation_data_clear()
    see_shoe.hide_render = see_shoe.hide_viewport = False
    f_force, f_car, f8e = W("force", 8), W("car", 8), s[8][1]
    hide_keys([o for o in [piv] + list(piv.children_recursive) + list(bpy.data.objects["SeeBoulder"].children_recursive)
               if o.type == "MESH" and not o.hide_render], [(1, True), (f_force, False), (s[9][0] + 3, True)])
    anim.keys(piv, "rotation_euler", [(f_force - 2, (rad(3.0), 0, 0)), (f_force + 8, (rad(-2.2), 0, 0)), (f_force + 16, (rad(1.4), 0, 0)),
                                      (f_car, (rad(-0.8), 0, 0)), (f_car + 8, (0, 0, 0))])
    beach = [o for o in bpy.data.objects if o not in before and not (o.hide_render and not o.animation_data)]

    # ------------------------------------------------ the cutaway stage
    before = set(bpy.data.objects)
    grains = build_stage(rnd)
    cut = Actor(roster["male"], Vector((0, 0, 0)), 1.8)
    cut.tee("@WhyInsideFilms", 0.034)
    dye_shoes(cut.p)
    arms_c = lambda k=0.0: {**cut.off("l", 0.62 + k, 0.1, -0.5), **cut.off("r", 0.62 - k, 0.1, -0.5)}     # noqa: E731
    # shot 3: slides down, stops at the waist, bobs; shot 4: the cork
    f3, f_stop, f_float, f_worr = s[3][0], W("stop", 3), W("float", 4), W("worried", 4)
    cut.relaxed(1, head=(22, 0, 0), **cut.soft())
    cut.P.pose(f3, **arms_c(), head=(22, 0, 0))
    cut.put(f3, C, 0.0, dz=-0.2)
    cut.put(f_stop - 2, C, 0.0, dz=WAIST - 0.06)
    for i in range(12):
        f = f_stop + 5 + i * 7
        if f < s[5][0]:
            a = 0.05 * 0.8 ** i + (0.018 if f > f_float else 0.0)
            cut.put(f, C, 0.0, dz=WAIST + a * (1 if i % 2 == 0 else -1), roll=rad(2.5 if i % 4 < 2 else -2.5))
            cut.P.pose(f, **arms_c(0.08 if i % 2 else -0.08))
    cut.P.pose(f_stop + 6, head=(10, 0, 0))
    cut.P.pose(f_float - 4, head=(14, 0, -22))                             # eyes the cube next to him
    cut.P.pose(f_float + 8, head=(2, 0, -8))
    cut.P.pose(s[4][1], head=(-2, 0, 4))
    # shot 6: kicks, drops another notch, stops kicking very suddenly
    f_hard, f_deep = W("harder", 6), W("deeper", 6)
    for f, d in ((f3, 12), (f_stop, 14), (f_stop + 10, 3), (f_float, 2), (f_worr, 4), (s[5][0], 12), (f_deep + 2, 14), (f_deep + 10, 0)):
        cut.yelp(f, d)
    cut.put(s[5][0], C, 0.0, dz=WAIST + 0.02)
    cut.put(f_hard - 8, C, 0.0, dz=-0.66)
    cut.put(f_deep - 1, C, 0.0, dz=-0.74)
    cut.put(f_deep + 5, C, 0.0, dz=WAIST - 0.02)
    for i, f in enumerate(range(f_hard - 8, f_deep, 4)):
        k = 1 if i % 2 else -1
        cut.P.pose(f, upperleg_l=(-20 - 18 * k, 0, 0), lowerleg_l=(34 + 22 * k, 0, 0), upperleg_r=(-20 + 18 * k, 0, 0),
                   lowerleg_r=(34 - 22 * k, 0, 0), **arms_c(0.16 * k), head=(16, 0, 7 * k))
    still = dict(upperleg_l=(-5, 0, 0), lowerleg_l=(8, 0, 0), upperleg_r=(3, 0, 0), lowerleg_r=(5, 0, 0))
    cut.P.pose(f_deep + 6, **still, **arms_c(), head=(0, 0, 0))
    cut.P.pose(s[6][1], **still, **arms_c(), head=(0, 0, 0))
    # shots 7-8: legs packed in, he tries to lift the left foot
    f7, f_packs, f8, f_foot = s[7][0], W("packs", 7), s[8][0], W("foot", 8)
    cut.put(f7, C, 0.0, dz=WAIST)
    cut.P.pose(f7, **still, head=(24, 0, 0))
    cut.put(f_force + 4, C, 0.0, dz=WAIST)
    sc.frame_set(f7)
    bpy.context.view_layer.update()
    feet = [cut.bone_w("foot_l"), cut.bone_w("foot_r")]
    knees = [cut.bone_w("lowerleg_l"), cut.bone_w("lowerleg_r")]
    for i, f in enumerate(range(f_foot, f_force, 4)):                      # strains: a tremble, nothing moves
        k = 1 if i % 2 else -1
        cut.P.pose(f, upperleg_l=(-6.5 + 0.8 * k, 0, 0), lowerleg_l=(9.5 - 0.8 * k, 0, 0), spine_02=(6 + k, 0, 0), head=(26, 0, 2 * k))
    # shot 11: leans back, slow leg circles
    f11, f_loos, f_slow = s[11][0], W("loosens", 11), W("slowest", 11)
    cut.put(s[10][0], C, 0.0, dz=WAIST)
    cut.put_hip(f11, C + Vector((0, 0.16, -0.1)), 0.0, rad(-20))
    cut.put_hip(s[11][1], C + Vector((0, 0.16, -0.06)), 0.0, rad(-24))
    laze = {**cut.off("l", 0.8, -0.05, -0.36), **cut.off("r", 0.8, -0.05, -0.36)}
    for i, f in enumerate(range(f11, s[11][1] + 5, 6)):
        a = i * 0.85
        cut.P.pose(f, upperleg_l=(8 + 7 * math.sin(a), 6 * math.cos(a), 0), lowerleg_l=(10 + 8 * math.cos(a), 0, 0),
                   upperleg_r=(8 - 7 * math.sin(a), 6 * math.cos(a), 0), lowerleg_r=(10 - 8 * math.cos(a), 0, 0),
                   **laze, head=(16, 0, 5 * math.sin(a * 0.5)), spine_02=(0, 0, 0))
    pack = packed_layer(grains, feet, f7, f_packs, f_loos - 4, s[11][1], rnd)
    sc.frame_set(f11 + 4)
    bpy.context.view_layer.update()
    feet11 = [cut.bone_w("foot_l"), cut.bone_w("foot_r")]
    shift = sum((a - b for a, b in zip(feet11, feet)), Vector()) / 2
    pe = empty("PackShift")
    for o in pack:
        o.parent = pe
    anim.keys(pe, "location", [(s[10][0], (0, 0, 0)), (f11 - 1, tuple(shift))])
    hide_keys(pack, [(1, True), (f7, False), (f_force + 2, True), (f11, False), (s[11][1] + 1, True)])
    y_m = xray.glow("Arrow", YELLOW, strength=1.6, alpha=0.95)
    up = sr.straight_arrow("FootUp", feet[0] + Vector((0.27, -0.3, -0.1)), feet[0] + Vector((0.27, -0.3, 0.4)), y_m, thick=0.02)
    recentre(up[0])
    sr.pop_in(up, f_foot - 1, f_force + 2)
    # yellow waist line + label
    line = sr.tube("WaistLine", [C + Vector((-1.15, -FY - 0.02, 0.015)), C + Vector((1.15, -FY - 0.02, 0.015))], 0.011, y_m)
    recentre(line)
    lab = pl.tbox("LabWaist", "STOPS HERE", C + Vector((0.42, -FY - 0.06, 0.16)), 0.085, NAVY, principled("PlateY", YELLOW, rough=0.5, emit=0.2))
    sr.pop_in([line] + lab, f_stop - 3, s[3][1] + 1)
    # density cubes: YOU floats half out, the same size of SAND sits heavy on the bottom
    f_tw, f4 = W("twice", 4), s[4][0]
    cu = 0.3
    a_at, b_at = C + Vector((0.78, -0.3, 0.0)), C + Vector((0.84, -0.3, -0.98))
    you = box("CubeYou", a_at - Vector((cu / 2,) * 3), a_at + Vector((cu / 2,) * 3), principled("CubeYouM", (0.1, 0.55, 1.0), rough=0.3, emit=0.06), bevel=0.03)
    snd = box("CubeSand", b_at - Vector((cu / 2,) * 3), b_at + Vector((cu / 2,) * 3), principled("CubeSandM", (0.95, 0.5, 0.1), rough=0.6, emit=0.06), bevel=0.03)
    l1 = pl.tbox("LabYou", "YOU 1x", a_at + Vector((0, -0.3, 0.33)), 0.1, (1, 1, 1), principled("PlateB", (0.03, 0.2, 0.7), rough=0.5, emit=0.1))
    l2 = pl.tbox("LabSand", "SAND 2x", b_at + Vector((0, -0.32, 0.3)), 0.1, (1, 1, 1), principled("PlateO", (0.8, 0.25, 0.02), rough=0.5, emit=0.1))
    frames = list(range(f4 - 2, s[4][1] + 3, 3))
    mm.write_keys(you, "location", frames, [a_at + Vector((0, 0, 0.05 * math.sin(f * 0.28))) for f in frames])
    mm.write_keys(you, "rotation_euler", frames, [Vector((0, 0.12 * math.sin(f * 0.2), 0)) for f in frames])
    anim.keys(snd, "location", [(f_tw - 4, tuple(b_at + Vector((0, 0, 0.9)))), (f_tw + 9, tuple(b_at))])
    hide_keys([you, snd], [(1, True), (f4, False), (s[4][1] + 1, True)])
    sr.pop_in(l1, f4 + 4, s[4][1] + 1)
    sr.pop_in(l2, f_tw + 4, s[4][1] + 1)
    # water slipping down beside the shins (shot 11)
    f_wat = W("water", 11)
    streams = []
    for i, ft in enumerate(feet11):
        for k, dx in enumerate((-0.14, 0.14)):
            top = C + Vector((ft.x - C.x + dx * 1.5, -0.12, -0.03))
            pts = [top.lerp(ft + Vector((dx, -0.06, 0.02)), t / 14) + Vector((0.02 * math.sin(t * 0.8 + i + 2 * k), 0, 0)) for t in range(15)]
            m = gp.liquid_mat(f"Stream{i}{k}", (0, 0, -1), keys=[(f_wat, 0.0), (s[11][1], 2.6)], scale=9.0, strength=0.8, alpha=0.85, color=WATER)
            o = sr.tube(f"Stream{i}{k}", pts, 0.02, m)
            for q, cp in enumerate(o.data.splines[0].points):
                cp.radius = 1.35 - 0.06 * q + 0.22 * math.sin(q * 1.7 + i + k)
            for f, v in ((f_wat - 2, 0.0), (f_wat + 12, 1.0)):
                o.data.bevel_factor_end = v
                o.data.keyframe_insert("bevel_factor_end", frame=f)
            streams.append(o)
    hide_keys(streams, [(1, True), (f_wat - 2, False), (s[11][1] + 1, True)])
    # the tiny disco ball
    d_at = C + Vector((0.5, -0.25, 1.0))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=0.15)
    me = bpy.data.meshes.new("Disco")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(principled("DiscoGrout", (0.05, 0.05, 0.06), metal=0.6, rough=0.5))
    me.materials.append(principled("DiscoTile", (0.9, 0.92, 0.95), metal=1.0, rough=0.06))
    disco = bpy.data.objects.new("Disco", me)
    sc.collection.objects.link(disco)
    ins = disco.modifiers.new("Tiles", "WIREFRAME")
    ins.thickness, ins.use_replace, ins.material_offset = 0.006, False, 0
    for p in me.polygons:
        p.material_index = 1
    string = cyl("DiscoString", 0.005, 2.4, d_at + Vector((0, 0, 1.34)), (0, 0, 1), principled("String", (0.1, 0.1, 0.1)), verts=8)
    disco.location = d_at
    anim.keys(disco, "rotation_euler", [(f_slow - 8, (0, 0, 0)), (s[11][1] + 4, (0, 0, rad(70)))])
    for o in (disco, string):
        z = o.location.z
        anim.keys(o, "location", [(f_slow - 10, (o.location.x, o.location.y, z + 1.5)), (f_slow + 3, (o.location.x, o.location.y, z - 0.03)),
                                  (f_slow + 7, (o.location.x, o.location.y, z))])
    hide_keys([disco, string], [(1, True), (f_slow - 10, False), (s[11][1] + 1, True)])
    build_macro(grains, s[5][0], W("Kick", 6) + 4, f_hard, rnd)
    stage_objs = [o for o in bpy.data.objects if o not in before]

    # ------------------------------------------------ each set renders only in its own shots
    stage_spans = [(s[3][0], f_force - 1), (s[11][0], s[11][1])]
    beach_spans = [(1, s[2][1]), (f_force, s[10][1]), (s[12][0], total)]
    world_switch(sc, stage_spans, total)
    stb.hide_sets([(beach, beach_spans), (stage_objs, stage_spans)], total)

    # ------------------------------------------------ camera anchors
    def head_pt(a, off=Vector()):
        return lambda f: (sc.frame_set(f), a.head_w() + off)[1]

    w.anchor("foot", (toe.x * 0.7 + ankle_l.x * 0.3, (toe.y + ankle_l.y) / 2, 0.07), 0.2)
    w.anchor("legs", (0, -0.05, 0.16), 0.42)
    w.anchor("man", head_pt(man, Vector((0, 0, -0.42))), 0.75)
    w.anchor("man_face", head_pt(man, Vector((0, 0, 0.03))), 0.2)
    w.anchor("cutaway", tuple(C + Vector((0, -0.2, -0.12))), 1.15)
    w.anchor("waist", tuple(C + Vector((0.12, -0.2, 0.15))), 0.75)
    w.anchor("cubes", tuple(C + Vector((0.62, -0.3, -0.3))), 0.85)
    w.anchor("cut_face", head_pt(cut, Vector((0, 0, -0.02))), 0.24)
    w.anchor("grains", tuple(G), 0.8)
    mid_f = (feet[0] + feet[1]) / 2
    w.anchor("legs_cut", tuple(mid_f + Vector((0, -0.1, 0.3))), 0.5)
    w.anchor("foot_cut", tuple(feet[0] + Vector((0.08, -0.1, 0.12))), 0.36)
    w.anchor("scale", tuple(SEE + Vector((0.1, -2.9, 1.42))), 0.5)
    w.anchor("car", tuple(SEE + Vector((0, -0.3, 1.25))), 3.1)
    w.anchor("rope", tuple(K_ROPE * 0.55 + Vector((0, 0, 0.68))), 1.25)
    w.anchor("woman", head_pt(wom, Vector((0, 0, -0.3))), 0.62)
    w.anchor("woman_face", head_pt(wom, Vector((0, 0, 0.03))), 0.24)
    w.anchor("disco", tuple(C + Vector((0.28, -0.2, 0.86))), 0.5)
    w.anchor("tide", lambda f: (sc.frame_set(f), Vector((0.2, tide.matrix_world.translation.y * 0.5, 0.35)))[1], 1.2)
    w.anchor("pair", tuple(END + Vector((0.28, -0.2, 0.8))), 0.85)
    sc.frame_set(f_sh)
    bpy.context.view_layer.update()
    w.anchor("socks", tuple((end.bone_w("foot_l") + end.bone_w("foot_r")) / 2), 0.34)
    w.anchor("lost_shoe", (0.08, -0.12, 0.06), 0.3)
