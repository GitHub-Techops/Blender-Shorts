"""'How The Pump Knows Your Tank Is Full' (gas_pump): single set, one camera path (lib/world.py).

A gas station forecourt built from downloaded models (all CC BY, credited): Elbolillo's "Gas station Props" (canopy,
pump islands, shop, toilet block, price sign, bins), alvaro932's "Gas pump" as the hero dispenser, Daniel Zhabotinsky's
"Ace '11" car, and ghostbusterjeffrey's "Gas Pump Nozzle" as the hero nozzle; ground textures from Elbolillo's
"Gas station". Roster cast (tools/cast.py): Nathan fills up while staring at his phone, Sophia waits with a coffee.
A light-blue cutaway stage (MACRO) shows the same nozzle model five times life size with an x-ray shell and the
mechanism inside (sensing hole, air tube, venturi port, diaphragm, latch, valve), in a cut-open filler neck whose fuel
rises over the hole. TANK is the top-off diagram (tank, vent line, charcoal canister). hide_sets: each shot renders
only its own set. (The first build used primitives for the nozzle and pump and looked cheap: user, 2026-12-17.)
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from lib import anim, common, people, stage, xray
from shots import falling_elevator as fe
from shots import mosquito_magnet as mm
from shots import saw_stop as st
from shots import sneeze  # noqa: F401
from shots import soda_tab as stb
from shots import stuck_ring as sr
from shots import tornado as tn
from shots import yawn as yw

principled, box, ball, cyl, empty, keep = st.principled, st.box, st.ball, st.cyl, st.empty, st.keep
key, show = tn.key, tn.show

CAR_AT = Vector((0.0, 0.0, 0.0))
MAN_AT = Vector((-1.11, -1.24, 0.0))              # set in build_world from the nozzle grip (man_for)
MAN_ROT = -100.0                                  # faces -X (the camera side), the car and nozzle on his right
WOMAN_AT = Vector((0.75, -1.32, 0.0))
WOMAN_ROT = -100.0
PUMP_AT = Vector((0.55, -2.75, 0.0))
PACK_ROT, PACK_AT = -90.0, Vector((-4.8, -1.15, 0.0))   # props pack: island 'Sidewalk_01' becomes y = -2.75, its
                                                        # canopy pillar 2.5 m past the hero pump (out of the cameras)
MACRO = Vector((40.0, -40.0, 5.0))                # the cutaway nozzle (K x life size)
TANK = Vector((52.0, -40.0, 5.0))                 # the top-off diagram
K = 5.0
NOZ_SCALE = 0.1                                   # model units -> metres (handle + spout about 31 cm)
SPOUT_ANGLE = -50.0
SPOUT_DIR = Vector((math.cos(math.radians(SPOUT_ANGLE)), 0, math.sin(math.radians(SPOUT_ANGLE))))
SPOUT_BASE = Vector((0.155, 0.0, -0.006))
SPOUT_LEN = 0.12                                  # replaced from the model by NozzleModel()
NOZ = {}                                          # key points of the nozzle model in the nozzle's local frame
AMBER = (1.0, 0.55, 0.08)
AIR = (0.45, 0.85, 1.0)
YELLOW = (1.0, 0.82, 0.05)
LOOKS = {"Material.003": ("red", (0.62, 0.02, 0.02), 0.0, 0.28),      # body + collar: glossy red plastic
         "Material.002": ("chrome", (0.86, 0.87, 0.88), 1.0, 0.14),   # spout, guard pieces
         "Material.004": ("black", (0.03, 0.03, 0.035), 0.0, 0.45),   # lever, spring, details
         "Material.001": ("rubber", (0.025, 0.025, 0.028), 0.0, 0.6)} # hose stub


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def write_keys(o, path, frames, values):
    mm.write_keys(o, path, frames, values)


# ================================================================ materials
XR_FACS = []


def xr_mat(name, color, metal=0.0, rough=0.4):
    """Solid nozzle material that can fade to light-blue glass (the x-ray), keyed with XR_FACS."""
    before = len(st.XR_FACS)
    m = st.xr_material(name, color, metal=metal, rough=rough)
    XR_FACS.extend(st.XR_FACS[before:])
    return m


def fuel_mat(name="Fuel", strength=2.2, alpha=0.75, color=AMBER):
    return xray.glow(name, color, strength=strength, alpha=alpha)


def tile_material(name, image_parts, scale=0.25, rough=0.85, tint=None):
    """Image texture tiled in world space (object coordinates x scale), for big flat ground boxes."""
    m = principled(name, (0.5, 0.5, 0.5), rough=rough)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(common.asset(*image_parts), check_existing=True)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    out = tex.outputs["Color"]
    if tint:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(out, mix.inputs["A"])
        mix.inputs["B"].default_value = (*tint, 1)
        out = mix.outputs["Result"]
    nt.links.new(out, b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


# ================================================================ the nozzle (downloaded model)
def liquid_mat(name, flow_dir=(1, 0, 0), keys=None, scale=3.0, strength=1.6, alpha=0.88, color=AMBER):
    """Glowing amber liquid whose streaks travel along flow_dir: a noise texture in object space slid by keyed
    mapping offsets (keys = [(frame, distance)], linear). Reads as running fuel, not as dots."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 4.0
    nz.inputs["Roughness"].default_value = 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.7
    ramp.color_ramp.elements[0].color = (0.45, 0.45, 0.45, 1)
    ramp.color_ramp.elements[1].color = (1.6, 1.6, 1.6, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*color, 1)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    nt.links.new(ramp.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    d = Vector(flow_dir).normalized()
    for f, dist in (keys or []):
        mp.inputs["Location"].default_value = tuple(-d * dist)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    if keys and m.node_tree.animation_data and m.node_tree.animation_data.action:
        for fc in anim_fcurves(m.node_tree.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    return m


def anim_fcurves(action):
    """F-curves of an action (Blender 5 keeps them in layers/strips/channelbags)."""
    try:
        return list(action.fcurves)
    except AttributeError:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out


def tip_point():
    return SPOUT_BASE + SPOUT_DIR * SPOUT_LEN


def hole_point():
    n = Vector((SPOUT_DIR.z, 0.0, -SPOUT_DIR.x))          # perpendicular to the spout in XZ, pointing down
    if n.z > 0:
        n = -n
    return tip_point() - SPOUT_DIR * 0.016 + n * NOZ.get("spout_r", 0.0105), n


class NozzleModel:
    """Imports ghostbusterjeffrey's nozzle once, bakes it into the nozzle's local frame (metres; spout from SPOUT_BASE
    along SPOUT_DIR) and fills NOZ with its key points. make() builds light copies sharing the mesh data."""

    def __init__(self):
        global SPOUT_LEN
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=common.asset("models", "gas_pump_nozzle", "scene.gltf"))
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
        bpy.context.view_layer.update()
        meshes = [o for o in new if o.type == "MESH"]
        for m in meshes:
            mw = m.matrix_world.copy()
            m.parent = None
            m.data.transform(mw)
            m.matrix_world = Matrix.Identity(4)
        for o in new:
            if o.type != "MESH":
                bpy.data.objects.remove(o, do_unlink=True)
        by = {m.name.split(".")[0]: m for m in meshes}

        def centre(o):
            vs = [v.co for v in o.data.vertices]
            return sum(vs, Vector()) / len(vs)

        def bbox_c(o):
            vs = [v.co for v in o.data.vertices]
            return Vector([(min(v[i] for v in vs) + max(v[i] for v in vs)) / 2 for i in range(3)])

        spout = by["Object_24"]
        zs = sorted(v.co.z for v in spout.data.vertices)
        low = [v.co for v in spout.data.vertices if v.co.z < zs[0] + 0.12]
        A = bbox_c(by["Object_12"])                       # where the spout leaves the head
        B = sum(low, Vector()) / len(low)                 # spout tip
        phi = math.degrees(math.atan2(B.z - A.z, B.x - A.x))
        theta = math.radians(phi - SPOUT_ANGLE)           # Ry(theta) turns the spout to SPOUT_ANGLE
        R = Matrix.Rotation(theta, 4, "Y")
        S = Matrix.Scale(NOZ_SCALE, 4)
        Ap = (R @ S @ A.to_4d()).to_3d()
        T = Matrix.Translation(SPOUT_BASE - Ap) @ R @ S
        self.M = T
        SPOUT_LEN = (B - A).length * NOZ_SCALE
        # spout radius: half the spout tube's thickness across its axis
        NOZ["spout_r"] = NOZ_SCALE * min(spout.dimensions.y, 0.25) / 2 + 0.0005
        mp = lambda p: (T @ Vector(p).to_4d()).to_3d()    # noqa: E731
        hose = by["Object_14"]
        xs = sorted(v.co.x for v in hose.data.vertices)
        end = [v.co for v in hose.data.vertices if v.co.x < xs[0] + 0.15]
        NOZ.update({"body": mp(bbox_c(by["Object_4"])), "inlet": mp(bbox_c(by["Object_15"])),
                    "grip": mp(bbox_c(by["Object_18"])), "hose_end": mp(sum(end, Vector()) / len(end)),
                    "spout_base": SPOUT_BASE.copy(), "tip": tip_point()})
        lever = by["Object_8"]
        lz = sorted(v.co.z for v in lever.data.vertices)
        top = [v.co for v in lever.data.vertices if v.co.z > lz[-1] - 0.12]
        NOZ["lever_pivot"] = mp(sum(top, Vector()) / len(top))
        for m in meshes:
            m.data.transform(T)
            me = m.data
            me.shade_smooth()
            try:
                me.set_sharp_from_angle(angle=math.radians(40))
            except Exception:
                pass
            m.hide_render = m.hide_viewport = True
        self.parts = [(m.name.split(".")[0], m.data, (m.data.materials[0].name if m.data.materials else "")) for m in meshes]
        self.mats = {}
        print(f"[gas_pump] nozzle model: spout {phi:.0f} deg -> {SPOUT_ANGLE:.0f}, length {SPOUT_LEN * 100:.1f} cm, "
              f"points { {k: tuple(round(x, 3) for x in v) for k, v in NOZ.items() if hasattr(v, 'x')} }", flush=True)

    def material(self, src, xray_on):
        look = LOOKS.get(src, ("grey", (0.5, 0.5, 0.5), 0.3, 0.4))
        if src == "spout":
            look = ("spout", (0.78, 0.79, 0.8), 1.0, 0.22)
        k = (look[0], xray_on)
        if k not in self.mats:
            nm, col, metal, rough = look
            if xray_on:
                self.mats[k] = xr_mat(f"BigNoz.{nm}", col, metal=metal, rough=rough)
            else:
                m = principled(f"Noz.{nm}", col, metal=metal, rough=rough, coat=0.5 if nm == "red" else 0.0)
                self.mats[k] = m
        return self.mats[k]

    def make(self, name, root, xray_on):
        """Copies of the model's meshes under root (object-level materials). Returns {part name: object}."""
        out = {}
        for pname, data, src in self.parts:
            o = bpy.data.objects.new(f"{name}.{pname}", data)
            bpy.context.scene.collection.objects.link(o)
            o.parent = root
            if o.material_slots:
                o.material_slots[0].link = "OBJECT"
                o.material_slots[0].material = self.material("spout" if pname == "Object_24" else src, xray_on)
            out[pname] = o
        return out


MODEL = {}


def build_nozzle(name, xray_on=False, internals=False):
    """Nozzle in local metres at the origin (hose stub up-left, spout down SPOUT_ANGLE). Everything is parented to
    parts['root'] (move/turn/scale the root)."""
    if "m" not in MODEL:
        MODEL["m"] = NozzleModel()
    nm = MODEL["m"]
    P = {}
    root = empty(name)
    P["root"] = root
    objs = nm.make(name, root, xray_on)
    # the lever (trigger) swings about its top end
    piv = empty(f"{name}.LeverPivot", NOZ["lever_pivot"])
    piv.rotation_mode = "XYZ"
    lev = objs["Object_8"]
    lev.parent = piv
    lev.matrix_parent_inverse = Matrix.Translation(-NOZ["lever_pivot"])
    piv.parent = root
    P["lever"] = piv
    hp, n = hole_point()
    hole = cyl(f"{name}.Hole", 0.0042, 0.0016, hp, n, principled(f"{name}Hole", (0.01, 0.01, 0.01), rough=0.9), verts=20)
    keep(hole, root)
    P["hole"], P["hole_n"] = hp, n
    if internals:
        body, inlet, sb = NOZ["body"], NOZ["inlet"], SPOUT_BASE
        throat = inlet.lerp(sb, 0.6)
        cham_c = body + Vector((0.01, 0, 0.012))
        air_m = principled(f"{name}AirTube", (0.75, 0.92, 1.0), rough=0.3, emit=2.0)
        inner = [hp - n * 0.006, tip_point() - SPOUT_DIR * 0.03 - n * 0.005, sb + SPOUT_DIR * 0.012 - n * 0.005,
                 sb.lerp(cham_c, 0.5) + Vector((0, 0, 0.01)), cham_c]
        P["air_path"] = inner
        P["parts_air"] = sr.tube(f"{name}.AirTube", inner, 0.0021, air_m)
        ven = [throat, cham_c - Vector((0, 0, 0.007))]
        P["venturi_port"] = ven
        vt = sr.tube(f"{name}.VenturiPort", ven, 0.0018, air_m)
        cham = cyl(f"{name}.Chamber", 0.021, 0.012, cham_c + Vector((0, 0, 0.002)), (0, 0, 1),
                   xray.glow(f"{name}ChamberGlass", (0.75, 0.9, 1.0), strength=0.4, alpha=0.25), verts=32)
        dia_m = principled(f"{name}Diaphragm", (0.45, 0.06, 0.12), rough=0.6, emit=0.2)
        dia_e = empty(f"{name}.DiaphragmMove", cham_c)
        dia = cyl(f"{name}.Diaphragm", 0.019, 0.0024, cham_c, (0, 0, 1), dia_m, verts=32)
        stem = cyl(f"{name}.Stem", 0.0022, 0.022, cham_c + Vector((0, 0, -0.012)), (0, 0, 1),
                   principled(f"{name}StemMat", (0.1, 0.1, 0.1), rough=0.4), verts=12)
        keep(dia, dia_e)
        keep(stem, dia_e)
        P["diaphragm"], P["diaphragm_mat"] = dia_e, dia_m
        lp = cham_c + Vector((0, 0, -0.024))
        latch_piv = empty(f"{name}.LatchPivot", lp)
        latch_piv.rotation_mode = "XYZ"
        to_lev = (NOZ["lever_pivot"] - lp)
        latch = sr.tube(f"{name}.Latch", [lp, lp + to_lev * 0.8], 0.0028,
                        principled(f"{name}LatchMat", (0.95, 0.7, 0.1), metal=0.6, rough=0.3, emit=0.3))
        keep(latch, latch_piv)
        P["latch"] = latch_piv
        axis = (sb - inlet).normalized()
        vpos = inlet.lerp(sb, 0.3)
        seat = sr.torus(f"{name}.Seat", 0.012, 0.0025, principled(f"{name}SeatMat", (0.3, 0.3, 0.32), metal=0.8, rough=0.3),
                        loc=tuple(vpos - axis * 0.01))
        seat.rotation_mode = "QUATERNION"
        seat.rotation_quaternion = axis.to_track_quat("Z", "Y")
        valve_e = empty(f"{name}.ValveMove", vpos)
        valve = cyl(f"{name}.Valve", 0.0115, 0.008, vpos, axis,
                    principled(f"{name}ValveMat", (0.25, 0.27, 0.3), metal=0.8, rough=0.3), verts=24)
        keep(valve, valve_e)
        P["valve"], P["valve_axis"] = valve_e, axis
        P["fuel_path"] = [NOZ["hose_end"], inlet, vpos, throat, sb, sb + SPOUT_DIR * 0.03, tip_point()]
        for o in (P["parts_air"], vt, cham, seat, dia_e, latch_piv, valve_e):
            keep(o, root)
    P["parts"] = [o for o in tn.tree_of(root)]
    return P


def place(P, loc, rot=(0, 0, 0), scale=1.0):
    r = P["root"]
    r.rotation_mode = "XYZ"
    r.location = tuple(loc)
    r.rotation_euler = tuple(math.radians(a) for a in rot)
    r.scale = (scale,) * 3
    bpy.context.view_layer.update()


def to_world(P, local):
    return P["root"].matrix_world @ Vector(local)


# ================================================================ particles along a path
def path_point(pts, u):
    """Point at fraction u (0..1) of a polyline by length."""
    segs = [(a, b, (b - a).length) for a, b in zip(pts, pts[1:])]
    total = sum(s[2] for s in segs)
    d = max(0.0, min(1.0, u)) * total
    for a, b, l in segs:
        if d <= l:
            return a.lerp(b, d / max(l, 1e-9))
        d -= l
    return pts[-1].copy()


def flow(name, pts, n, f0, f1, speed_fn, radius, mat, seed=0, jitter=0.0):
    """n dots travelling along pts from f0 to f1. speed_fn(f) = path fractions per frame (0 = stopped).
    Dots are baked per frame; a dot that passes the end restarts at the beginning."""
    r = random.Random(seed)
    frames = list(range(f0, f1 + 1))
    phase = 0.0
    phases = []
    for f in frames:
        phases.append(phase)
        phase += speed_fn(f)
    dots = []
    for i in range(n):
        off = i / n
        jit = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * jitter
        o = ball(f"{name}{i}", radius, pts[0], mat, seg=12)
        locs = [path_point(pts, (p + off) % 1.0) + jit for p in phases]
        write_keys(o, "location", frames, locs)
        show([o], f0, f1 + 1)
        dots.append(o)
    return dots


# ================================================================ the forecourt
CLUTTER = ("Candy", "Boxs", "Cigars", "Checker", "Board", "Desk", "Fusible", "Management_0", "Pack_lighters", "Others",
           "Coffee_machine", "ice_slush", "Shelving", "Fridge_D", "Fuel_pump_02", "Dispenser_Fuel")


def build_forecourt(sc):
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.0)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.4, (1.0, 0.92, 0.8), math.radians(3)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-40))
    # the props pack: canopy, islands, pumps, shop, toilets, price sign, bins; the shop clutter display goes
    root, meshes = st.import_any(("models", "gas_station_props", "scene.gltf"), "StationPack")
    for m in meshes:
        if any(m.name.startswith(c) for c in CLUTTER):
            bpy.data.objects.remove(m, do_unlink=True)
    root.rotation_euler = (0, 0, math.radians(PACK_ROT))
    root.location = tuple(PACK_AT)
    bpy.context.view_layer.update()
    # ground: textured concrete forecourt, asphalt beyond, grass verge, from the Gas station pack's textures
    conc = tile_material("ForecourtConcrete", ("models", "gas_station", "textures", "Concrete_baseColor.jpeg"),
                         scale=0.22)
    asph = tile_material("RoadAsphalt", ("models", "gas_station", "textures", "AsphaltDamaged_baseColor.jpeg"),
                         scale=0.12)
    box("Pad", (-14, -24, -0.1), (16, 8.0, 0.0), conc)
    box("Road", (-60, -60, -0.12), (60, 60, -0.005), asph)
    tn.load_model(("models", "polyhaven", "island_tree_02", "island_tree_02_2k.gltf"), "TreeA", (-9.0, 22.0, 0), size=8.0)
    tn.load_model(("models", "polyhaven", "island_tree_02", "island_tree_02_2k.gltf"), "TreeB", (16.0, 18.0, 0), size=7.0)
    tn.load_model(("models", "polyhaven", "island_tree_02", "island_tree_02_2k.gltf"), "TreeC", (-14.0, -6.0, 0), size=7.5)
    # canopy downlight (the pack's panels are textures) + a soft face fill
    common.add_area_light((1.0, -2.0, 6.3), (1.0, -2.0, 0.0), power=900, size=8.0, color=(1.0, 0.97, 0.92),
                          name="CanopyLight")
    common.add_area_light((-3.8, -2.9, 2.0), (-1.1, -1.3, 1.3), power=110, size=2.0, color=(1.0, 0.95, 0.88),
                          name="FaceFill")


def build_car(sc):
    """Daniel Zhabotinsky's Ace '11 (real size, front to +X), repainted a deep blue by a hue shift of its texture."""
    root, meshes = st.import_any(("models", "ace_11_car", "scene.gltf"), "Car")
    root.location = tuple(CAR_AT)
    bpy.context.view_layer.update()
    for m in meshes:
        for slot in m.material_slots:
            mat = slot.material
            if not (mat and mat.name.startswith("Ace11_Bodymat") and mat.use_nodes) or mat.get("_repaint"):
                continue
            nt = mat.node_tree
            b = nt.nodes.get("Principled BSDF")
            src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Hue"].default_value = 0.97                  # yellow -> deep blue
            hs.inputs["Saturation"].default_value = 1.1
            hs.inputs["Value"].default_value = 0.55
            if src:
                nt.links.new(src, hs.inputs["Color"])
            else:
                hs.inputs["Color"].default_value = b.inputs["Base Color"].default_value
            nt.links.new(hs.outputs["Color"], b.inputs["Base Color"])
            b.inputs["Coat Weight"].default_value = 0.8
            b.inputs["Coat Roughness"].default_value = 0.05
            mat["_repaint"] = 1
    return root, meshes


def side_point(x, z, y_from=-1.6):
    """Where a ray from -Y hits the car's side at (x, z)."""
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, *_ = bpy.context.scene.ray_cast(dg, Vector((x, y_from, z)), Vector((0, 1, 0)))
    return (loc, nrm) if hit else (Vector((x, -0.9, z)), Vector((0, -1, 0)))


def build_pump(sc):
    """alvaro932's dispenser on the island, turned so its screen and holsters face +Y (the car). Returns the hang
    point for the hero nozzle: in front of the face at its -X end, beside the pump's own nozzles."""
    root, meshes = st.import_any(("models", "gas_pump", "scene.gltf"), "HeroPump")
    root.rotation_euler.z += math.pi                      # screen and holsters face +Y: the car and the driver
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(meshes)
    root.location += PUMP_AT + Vector((0, 0, 0.12)) - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(meshes)
    print(f"[gas_pump] hero pump {tuple(round(v, 2) for v in mn)} - {tuple(round(v, 2) for v in mx)}", flush=True)
    return Vector((mn.x - 0.06, mx.y + 0.08, mn.z + 1.0)), (mn, mx)


def chest_print(person, text, size=0.034, color=(0.05, 0.09, 0.22)):
    """@WhyInsideFilms on a roster person's tee: text shrink-wrapped onto the body mesh, riding a spine bone.
    Call at the rest pose, standing at the origin of its own frame facing -Y (before any pose keys)."""
    import os
    rig = person.rig
    nk = rig.matrix_world @ person.bone("neck").head if any("neck" in b.name for b in rig.pose.bones) else None
    hd = rig.matrix_world @ person.bone("head").head
    z = (nk.z if nk else hd.z - 0.1) - 0.2
    x0 = person.root.location.x
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, idx, obj, _ = bpy.context.scene.ray_cast(dg, Vector((x0, person.root.location.y - 1.0, z)),
                                                           Vector((0, 1, 0)))
    if not hit:
        print("[gas_pump] chest print: no hit", flush=True)
        return None
    spines = [b for b in rig.pose.bones if "spine" in b.name]
    bone = min(spines, key=lambda b: abs((rig.matrix_world @ b.head).z - z))
    fr = yw.bone_frame(rig, bone.name, f"{person.key}ChestFrame")
    cu = bpy.data.curves.new("ChestPrint", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = text, size, "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf"), check_existing=True)
    tmp = bpy.data.objects.new("ChestPrint.tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    o = bpy.data.objects.new("ChestPrint", me)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.location = (x0, loc.y - 0.004, z)
    o.modifiers.new("Tri", "TRIANGULATE")
    ss = o.modifiers.new("Dense", "SUBSURF")
    ss.subdivision_type, ss.levels, ss.render_levels = "SIMPLE", 2, 2
    sw = o.modifiers.new("OnTee", "SHRINKWRAP")
    sw.target = obj
    sw.wrap_method = "PROJECT"
    sw.use_project_z = True
    sw.use_negative_direction = sw.use_positive_direction = True
    sw.offset = 0.003
    for v in o.data.vertices:
        v.co.z += 0.06
    o.data.materials.append(principled("ChestPrint.mat", color, rough=0.7))
    bpy.context.view_layer.update()
    yw.parent_keep(o, fr)
    print(f"[gas_pump] chest print on {obj.name}/{bone.name} at z {z:.2f}", flush=True)
    return o


def counter_display(pump_bb, f_on, f_stop, f_end, rate):
    """Price counter on the hero pump's screen: '$ 4X.YZ' digits flip with the flow, stop at f_stop."""
    mn, mx = pump_bb
    base = Vector(((mn.x + mx.x) / 2 + SCREEN[0], mn.y + SCREEN[1], mn.z + SCREEN[2]))
    g = (0.3, 1.0, 0.4)
    sz = SCREEN[3]
    sr.label("CounterSign", "$", base + Vector((-2.2 * sz, 0, 0)), size=sz, color=g, strength=2.5)
    sr.label("Counter4", "4", base + Vector((-1.1 * sz, 0, 0)), size=sz, color=g, strength=2.5)
    sr.label("CounterDot", ".", base + Vector((0.39 * sz, 0, 0)), size=sz, color=g, strength=2.5)
    xs = {"tens": -0.28 * sz, "tenths": 1.0 * sz, "hund": 1.78 * sz}
    period = {"tens": rate * 100, "tenths": rate * 10, "hund": rate}
    start = {"tens": 3, "tenths": 1, "hund": 7}
    for col, x in xs.items():
        for d in range(10):
            o = sr.label(f"Digit.{col}.{d}", str(d), base + Vector((x, 0, 0)), size=sz, color=g, strength=2.5)
            keys = []
            for f in range(1, f_end + 1):
                ff = min(f, f_stop) - f_on
                val = (start[col] + max(0, ff) // period[col]) % 10
                keys.append((f, val != d))
            comp = [keys[0]] + [k for a, k in zip(keys, keys[1:]) if a[1] != k[1]]
            sneeze.hide_keys([o], comp)


SCREEN = (0.0, -0.01, 1.55, 0.07)                 # counter on the pump: x off centre, y off front, z up, size


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1: w.word(word, occ, shot=shot)       # noqa: E731
    roster = w.script.get("roster", {"male": "nathan", "female": "sophia"})

    f_thats, f_extra, f_click = W("That's", 7), W("Extra", 8), W("click", 7)
    f9, f10, f11 = s[9][0], s[10][0], s[11][0]

    before = set(bpy.data.objects)
    build_forecourt(sc)
    car, car_meshes = build_car(sc)
    holster, pump_bb = build_pump(sc)

    # ------------------------------------------------ filler + life-size nozzle
    fill_p, fill_n = side_point(-1.36, 0.93)
    flap_m = principled("FuelFlap", (0.01, 0.36, 0.48), rough=0.25, coat=0.8)
    cap_m = principled("FillerCap", (0.02, 0.02, 0.02), rough=0.6)
    cyl("FillerHole", 0.05, 0.01, fill_p + Vector((0, 0.002, 0)), (0, 1, 0), cap_m, verts=32)
    flap = box("FuelFlap", fill_p + Vector((-0.11, -0.008, -0.055)), fill_p + Vector((-0.005, -0.003, 0.055)), flap_m,
               bevel=0.004)
    flap.rotation_euler = (0, 0, math.radians(-70))
    # the nozzle: local +X turned to world +Y (into the car), the spout entry on the filler point
    N = build_nozzle("Nozzle")
    entry_local = SPOUT_BASE + SPOUT_DIR * (SPOUT_LEN * 0.55)
    rot = Matrix.Rotation(math.radians(90), 4, "Z")
    in_filler = fill_p - (rot @ entry_local.to_4d()).to_3d()
    place(N, in_filler, (0, 0, 90))
    nroot = N["root"]
    GRIP = NOZ["body"] + Vector((0.0, 0.0, -0.01))

    # nozzle transform over the whole video (one bake): vibration while it flows, the jump on the click, the trip
    # to the holster in shot 9 (filler -> lifted out -> hung, spout down)
    f_jump = f_thats
    f_lift, f_hang = f9 - 4, f9 + 22
    hang_r = Euler((0, math.radians(25), math.radians(-90))).to_matrix().to_4x4()
    hang_loc = holster - (hang_r @ entry_local.to_4d()).to_3d()      # the spout rests in front of the holster
    rot0 = Vector((0, 0, math.radians(90)))
    rot_mid = Vector((0, math.radians(20), math.radians(0)))
    rot_hang = Vector((0, math.radians(25), math.radians(-90)))
    loc0 = Vector(in_filler)
    loc_mid = loc0.lerp(hang_loc, 0.5) + Vector((0, -0.25, 0.25))
    rnd = random.Random(7)

    def nozzle_tf(f):
        if f < f_lift:
            a = 0.0009 if f < f_click else 0.0
            jl = Vector((rnd.uniform(-a, a), rnd.uniform(-a, a), rnd.uniform(-a, a)))
            jr = Vector()
            if f_jump <= f < f_jump + 8:
                u = (f - f_jump) / 8
                jr = Vector((0, math.radians(-7) * math.sin(u * math.pi) * (1 - u * 0.5), 0))
                jl += Vector((0, 0, 0.015 * math.sin(u * math.pi)))
            return loc0 + jl, rot0 + jr
        if f < f_lift + 10:
            u = smooth((f - f_lift) / 10)
            return loc0.lerp(loc_mid, u), rot0.lerp(rot_mid, u)
        if f < f_hang:
            u = smooth((f - f_lift - 10) / (f_hang - f_lift - 10))
            return loc_mid.lerp(hang_loc, u), rot_mid.lerp(rot_hang, u)
        return hang_loc.copy(), rot_hang.copy()

    tf = [nozzle_tf(f) for f in range(1, total + 1)]
    nroot.rotation_mode = "XYZ"
    write_keys(nroot, "location", list(range(1, total + 1)), [t[0] for t in tf])
    write_keys(nroot, "rotation_euler", list(range(1, total + 1)), [t[1] for t in tf])

    def grip_at(f):
        loc, r_ = tf[f - 1]
        return Matrix.Translation(loc) @ Euler(r_).to_matrix().to_4x4() @ GRIP

    # ------------------------------------------------ people (posed in their own frame: facing -Y, then turned)
    man = mm.place_person(roster["male"], MAN_AT, 0.0, height=1.8)
    woman = mm.place_person(roster["female"], WOMAN_AT, 0.0, height=1.68)
    rig = man.rig
    chest_print(man, "@WhyInsideFilms")
    pm = people.Poser(man)
    after = people.Poser.after
    dl, dr = pm.solve_down("l"), pm.solve_down("r")

    def char_pt(p, at, yaw_deg, home):
        v = Matrix.Rotation(math.radians(-yaw_deg), 3, "Z") @ (Vector(p) - Vector((at.x, at.y, 0)))
        return Vector((home.x, home.y, 0)) + v

    def fine_reach(P_, side, target, step=2.5, span=4):
        """solve_reach, then a finer search round the best turn (the 10-degree grid leaves the hand ~10 cm off)."""
        best = P_.solve_reach(side, target)
        bd = None
        for i in range(-span, span + 1):
            for k in range(-span, span + 1):
                for j in (-2, 0, 2):
                    d_ = (best[0] + i * step, best[1] + j * step * 2, best[2] + k * step)
                    P_._set(f"upperarm_{side}", d_)
                    dist = (P_._tip(side) - Vector(target)).length
                    if bd is None or dist < bd[0]:
                        bd = (dist, d_)
        P_._set(f"upperarm_{side}", (0, 0, 0))
        _log_reach(side, bd[0])
        return bd[1]

    # targets (all solved before any root keys)
    reach_fill = fine_reach(pm, "r", char_pt(grip_at(1), MAN_AT, MAN_ROT, MAN_AT))
    up_l = (dl[0] - 12, dl[1], dl[2] + 8)                  # phone held up in front (mosquito_magnet's bitten-arm pose)
    phone_fore = after(up_l, (-84, 0, -24))
    yaw_carry, yaw_hang = -20.0, 62.0

    def man_for(g, yaw, fwd_d=0.25, right_d=0.3):
        """Where he stands (facing yaw) so a grip point g is in reach of his right hand."""
        t = math.radians(yaw)
        fwd, right = Vector((math.sin(t), -math.cos(t), 0)), Vector((-math.cos(t), -math.sin(t), 0))
        return Vector((g.x, g.y, 0)) - fwd * fwd_d - right * right_d

    carry_at = man_for(grip_at(f_lift + 10), yaw_carry)
    hang_at = man_for(grip_at(f_hang), yaw_hang)
    reach_carry = fine_reach(pm, "r", char_pt(grip_at(f_lift + 10), carry_at, yaw_carry, MAN_AT))
    reach_hang = fine_reach(pm, "r", char_pt(grip_at(f_hang), hang_at, yaw_hang, MAN_AT))
    back_at = MAN_AT + Vector((-0.05, -0.05, 0))
    yaw_back = MAN_ROT + 10
    pat_pt = side_point(-1.5, 1.05)[0] + Vector((0.0, -0.02, 0.03))
    reach_pat = fine_reach(pm, "r", char_pt(pat_pt, back_at, yaw_back, MAN_AT))
    pat_up = (reach_pat[0] - 14, reach_pat[1], reach_pat[2])

    def stand(f, head=(30, 0, 0), spine=(6, 0, 0), right=None, right_fore=None, left=None, left_fore=None):
        pm.pose(f, upperarm_l=left or up_l, lowerarm_l=left_fore or phone_fore, upperarm_r=right or reach_fill,
                lowerarm_r=right_fore or (0, 0, 0), head=head, spine_02=spine)

    # (head: x = nod down, z = turn to HIS left; the nozzle is on his right: negative z)
    stand(1, head=(32, 0, 4))
    stand(s[2][0], head=(34, 0, 8))
    stand(s[3][0], head=(30, 0, 0))
    # shot 7: the click: he flinches (head and chest jerk up and back), then stares at the nozzle
    stand(f_jump - 1, head=(30, 0, 0))
    stand(f_jump + 2, head=(-12, 0, 6), spine=(-8, 0, 0))
    stand(f_jump + 6, head=(-8, 0, 2), spine=(-6, 0, 0))
    stand(f_jump + 14, head=(20, 0, -30), spine=(2, 0, 0))
    # shot 8: squeezes again (lever), staring at the nozzle
    stand(s[8][0] + 2, head=(24, 0, -34), spine=(4, 0, 0))
    stand(f_lift - 1, head=(24, 0, -34), spine=(4, 0, 0))
    # shot 9: carries the nozzle to the holster
    stand(f_lift + 10, head=(26, 0, -10), right=reach_carry)
    stand(f_hang - 1, head=(24, 0, 0), right=reach_hang)
    pm.pose(f_hang + 8, upperarm_r=dr, lowerarm_r=after(dr, (-10, 0, 0)), head=(6, 0, 0), spine_02=(0, 0, 0))
    # phone goes into his pocket at the start of shot 10 (left arm free for the pat)
    f_pocket = f10 - 2
    pm.pose(f_pocket, upperarm_l=up_l, lowerarm_l=phone_fore)
    pm.pose(f_pocket + 6, upperarm_l=dl, lowerarm_l=after(dl, (-10, 0, 0)))
    f_thx = W("thanks", 10)
    for i, f in enumerate(range(f_thx - 10, f_thx + 14, 6)):
        pm.pose(f, upperarm_r=pat_up if i % 2 == 0 else reach_pat, lowerarm_r=(0, 0, 0), head=(16, 0, -20))
    pm.pose(f11 + 4, upperarm_r=dr, lowerarm_r=after(dr, (-10, 0, 0)), head=(8, 0, -20))
    pm.pose(total, upperarm_r=dr, lowerarm_r=after(dr, (-10, 0, 0)), head=(10, 0, -26))
    # root: turn to the person's facing, then the walk to the holster and back
    man.root.rotation_mode = "XYZ"
    for f, at, yaw in ((1, MAN_AT, MAN_ROT), (f_lift, MAN_AT, MAN_ROT), (f_lift + 10, carry_at, yaw_carry),
                       (f_hang - 2, hang_at, yaw_hang), (f_hang + 6, hang_at, yaw_hang), (f10 + 6, back_at, yaw_back)):
        key(man.root, "location", f, Vector((at.x, at.y, man.root.location.z)))
        man.root.rotation_euler = (0, 0, math.radians(yaw))
        man.root.keyframe_insert("rotation_euler", frame=f)
    for f in (f_lift + 5, f_hang + 12):                 # a little step bob
        sc.frame_set(f)
        man.root.keyframe_insert("location", frame=f)
        man.root.location.z += 0.02
        man.root.keyframe_insert("location", frame=f)

    # ------------------------------------------------ the woman: coffee, side-eye, the stern point, head shake
    pw = people.Poser(woman)
    wdl, wdr = pw.solve_down("l"), pw.solve_down("r")
    cup_arm = (wdr[0] - 14, wdr[1], wdr[2] - 8)
    cup_fore = after(cup_arm, (-84, 0, 24))
    sip_fore = after(cup_arm, (-118, 0, 30))
    point_l = pw.solve_reach("l", Vector((WOMAN_AT.x + 0.55, WOMAN_AT.y - 0.45, 1.35)))
    wrest_l = after(wdl, (-8, 0, 0))

    def wpose(f, head=(0, 0, 0), right_fore=None, left=None, left_fore=None):
        pw.pose(f, upperarm_r=cup_arm, lowerarm_r=right_fore or cup_fore,
                upperarm_l=left or wdl, lowerarm_l=left_fore or wrest_l, head=head)

    wpose(1, head=(4, 0, -30))                            # looking off down the road: nobody is watching
    wpose(s[2][0] - 6, head=(-4, 0, -32), right_fore=sip_fore)
    wpose(s[2][0] + 12, head=(-6, 0, -30), right_fore=sip_fore)
    wpose(s[3][0], head=(2, 0, -24))
    wpose(f_thats, head=(2, 0, -20))
    wpose(f_thats + 6, head=(6, 0, 4))                     # the click: she looks over at him
    wpose(s[8][0] + 4, head=(8, 0, 2))
    # shot 9: "That part isn't a joke": she points at him with her free hand, chin down
    wpose(f9 - 6, head=(8, 0, 2))
    wpose(f9 + 2, head=(14, 0, 0), left=point_l, left_fore=(0, 0, 0))
    for i, f in enumerate(range(f9 + 6, s[9][1], 5)):     # wagging the pointing hand
        wpose(f, head=(14, 0, 0), left=(point_l[0] + (6 if i % 2 else -6), point_l[1], point_l[2]), left_fore=(0, 0, 0))
    wpose(f10 - 2, head=(10, 0, 0))
    # shot 10: slow head shake at the "thanks"
    for i, f in enumerate(range(f_thx - 4, f_thx + 30, 7)):
        wpose(f, head=(8, 0, (10 if i % 2 else -10)))
    wpose(f11 + 8, head=(6, 0, 4), right_fore=sip_fore)
    wpose(total, head=(4, 0, 2), right_fore=cup_fore)
    woman.root.rotation_euler = (0, 0, math.radians(WOMAN_ROT))
    bpy.context.view_layer.update()

    # phone (his left hand) and coffee cup (her right hand), pinned at frame 1
    sc.frame_set(1)
    bpy.context.view_layer.update()
    hand_l = man.bone("hand_l")
    hp = rig.matrix_world @ hand_l.tail
    phone = box("Phone", (-0.035, -0.004, -0.07), (0.035, 0.004, 0.07),
                principled("PhoneBody", (0.03, 0.03, 0.035), metal=0.4, rough=0.3), bevel=0.006)
    phone.location = hp
    phone.rotation_euler = (math.radians(-55), 0, math.radians(MAN_ROT))
    mm.pin(phone, rig, hand_l, 1)
    show([phone], 1, f_pocket + 3)
    hand_r = woman.bone("hand_r")
    hr = woman.rig.matrix_world @ hand_r.tail
    cup = cyl("Cup", 0.036, 0.11, hr + Vector((0, 0, 0.02)), (0, 0, 1), principled("Cup", (0.95, 0.93, 0.88), rough=0.5),
              verts=24)
    lid = cyl("CupLid", 0.038, 0.015, hr + Vector((0, 0, 0.08)), (0, 0, 1), principled("CupLid", (0.15, 0.08, 0.05)),
              verts=24)
    sleeve = cyl("CupSleeve", 0.038, 0.045, hr + Vector((0, 0, 0.02)), (0, 0, 1),
                 principled("CupSleeve", (0.55, 0.33, 0.17), rough=0.8), verts=24)
    for o in (cup, lid, sleeve):
        mm.pin(o, woman.rig, hand_r, 1)

    # the lever: squeezed while pumping, snaps down on the click, squeezed again in shot 8, released
    lev = N["lever"]
    lev_on, lev_off = math.radians(-9), math.radians(4)
    anim.keys(lev, "rotation_euler", [(1, (0, lev_on, 0)), (f_jump - 1, (0, lev_on, 0)), (f_jump + 2, (0, lev_off, 0)),
                                      (s[8][0] + 4, (0, lev_off, 0)), (s[8][0] + 8, (0, lev_on, 0)),
                                      (f_extra - 2, (0, lev_on, 0)), (f_extra + 2, (0, lev_off, 0))])
    # hose: pump -> nozzle inlet, a sagging NURBS curve whose last points ride the nozzle
    hose_m = principled("Hose", (0.025, 0.025, 0.028), rough=0.6)
    hose_out = Vector((pump_bb[0].x + 0.1, pump_bb[1].y - 0.05, pump_bb[0].z + 1.7))
    sc.frame_set(1)
    bpy.context.view_layer.update()
    end_e = empty("HoseEnd", to_world(N, NOZ["hose_end"]))
    keep(end_e, nroot)
    near_e = empty("HoseNear", to_world(N, NOZ["hose_end"] + Vector((-0.1, 0, 0.04))))
    keep(near_e, nroot)
    bpy.context.view_layer.update()
    p_end, p_near = end_e.matrix_world.translation.copy(), near_e.matrix_world.translation.copy()
    pts = [hose_out, hose_out + Vector((-0.12, 0, -0.4)), hose_out.lerp(p_near, 0.5) + Vector((0, 0, -0.95)), p_near, p_end]
    cu = bpy.data.curves.new("Hose", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", 0.014, 6, 32
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p_, c in zip(sp.points, pts):
        p_.co = (*c, 1)
    sp.order_u, sp.use_endpoint_u = 3, True
    hose = bpy.data.objects.new("Hose", cu)
    sc.collection.objects.link(hose)
    cu.materials.append(hose_m)
    mid_e = empty("HoseMid", pts[2])
    for idx, e in ((3, near_e), (4, end_e), (2, mid_e)):
        hk = hose.modifiers.new(f"Hook{idx}", "HOOK")
        hk.object = e
        hk.vertex_indices_set([idx])
        hk.matrix_inverse = e.matrix_world.inverted()
        hk.center = e.matrix_world.translation
    key(mid_e, "location", f_lift, mid_e.location.copy())
    key(mid_e, "location", f_hang, hang_loc + Vector((-0.05, 0.3, -0.75)))     # loops down under the hung nozzle
    show([hose], 1, f11)                                  # the closing close-up: its loop would cross the lens

    # glint on the nozzle (shot 2: "The nozzle was.")
    f_was = W("was", 2, 2)
    glint_m = xray.glow("Glint", (1.0, 1.0, 0.95), strength=12.0, alpha=1.0)
    gp = to_world(N, (0.12, -0.034, 0.03))
    glint = []
    for k_, ax in enumerate(((1, 0, 0), (0, 0, 1))):
        o = box(f"Glint{k_}", (-0.035 if ax[0] else -0.003, -0.001, -0.003 if ax[0] else -0.035),
                (0.035 if ax[0] else 0.003, 0.001, 0.003 if ax[0] else 0.035), glint_m)
        o.location = gp
        o.rotation_euler = (0, 0, math.radians(-37))
        anim.keys(o, "scale", [(f_was - 2, (0.05,) * 3), (f_was + 3, (1.0,) * 3), (f_was + 10, (0.05,) * 3)])
        show([o], f_was - 2, f_was + 11)
        glint.append(o)
    # the pump counter

    # ------------------------------------------------ "THANKS!" bubble over the car (pops, then bursts)
    f_burst = f_thx + 14
    bub_at = side_point(-1.6, 1.0)[0] + Vector((-0.1, -0.15, 0.55))
    bub = fe.text_box("Thanks", "THANKS!", bub_at, 0.075, (0.05, 0.1, 0.3),
                      principled("ThanksPlate", (1, 1, 1), rough=0.6, emit=0.7))
    sr.pop_in(bub, f_thx, f_burst)
    conf_m = principled("Confetti", (1, 1, 1), rough=0.6, emit=0.8)
    rnd = random.Random(3)
    for i in range(14):
        o = ball(f"BubPiece{i}", 0.012, bub_at, conf_m, seg=8)
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 1))).normalized()
        anim.keys(o, "location", [(f_burst, tuple(bub_at)), (f_burst + 10, tuple(bub_at + d * 0.35 + Vector((0, 0, -0.08))))])
        anim.keys(o, "scale", [(f_burst, (1,) * 3), (f_burst + 10, (0.2,) * 3)])
        show([o], f_burst, f_burst + 11)

    # ------------------------------------------------ snorkel mask (life size, shot 11): on the hung nozzle
    def snorkel(name, P, scale, mat_lens=None):
        """Mask + snorkel tube on the spout near the hole; parented to the nozzle root (local units)."""
        hp_, n_ = P["hole"], P["hole_n"]
        side = Vector((0, -1, 0))
        c = hp_ - SPOUT_DIR * 0.012 + side * 0.012
        rim_m = principled(f"{name}Rim", (0.05, 0.35, 0.9), rough=0.4)
        lens_m = mat_lens or principled(f"{name}Lens", (0.7, 0.9, 1.0), rough=0.05, emit=0.3)
        tube_m = principled(f"{name}Tube", (1.0, 0.45, 0.05), rough=0.4)
        objs = []
        rim = ball(f"{name}.Rim", 0.013, c, rim_m, seg=16)
        rim.scale = (1.0, 0.45, 0.75)
        lens = ball(f"{name}.Lens", 0.011, c + side * 0.0035, lens_m, seg=16)
        lens.scale = (0.95, 0.35, 0.65)
        cheeks = []
        for sx in (-1, 1):
            ch = ball(f"{name}.Cheek{sx}", 0.0075, c + SPOUT_DIR * 0.0 + Vector((sx * 0.012, -0.004, -0.009)),
                      principled(f"{name}CheekMat", (0.95, 0.5, 0.45), rough=0.6), seg=12)
            cheeks.append(ch)
        tp = [c + Vector((0.01, -0.006, 0.0)), c + Vector((0.016, -0.006, 0.015)), c + Vector((0.014, -0.006, 0.05)),
              c + Vector((0.008, -0.006, 0.062))]
        tb = sr.tube(f"{name}.Snorkel", tp, 0.0028, tube_m)
        objs = [rim, lens, tb] + cheeks
        for o in objs:                                   # built in the nozzle's own units: parent as-is
            o.parent = P["root"]
            o.matrix_parent_inverse.identity()
        return objs, lens, cheeks, c

    mask_objs, mask_lens, cheeks, mask_c = snorkel("LifeMask", N, 1.0)
    for o in mask_objs:                                   # cartoon size: readable in the closing close-up
        o.location = mask_c + (Vector(o.location) - mask_c) * 2.0
        o.scale = tuple(v * 2.0 for v in o.scale)
    f_breath = W("breath", 11)
    sr.pop_in(mask_objs[:3], f11 + 2, total + 1)
    for ch in cheeks:
        show([ch], f11 + 2, total + 1)
        s0 = Vector(ch.scale)
        anim.keys(ch, "scale", [(f11 + 2, tuple(s0 * 0.2)), (W("holding", 11) - 2, tuple(s0 * 0.3)),
                                (f_breath, tuple(s0 * 1.25)), (f_breath + 6, tuple(s0 * 1.1)), (total, tuple(s0 * 1.3))])

    station = [o for o in bpy.data.objects if o not in before]

    # ================================================ MACRO: the cutaway nozzle
    before = set(bpy.data.objects)
    stage.cyclorama(width=40, depth=12, height=20, color=(0.16, 0.45, 0.95), name="MacroBack")
    bpy.data.objects["MacroBack"].location = (MACRO + TANK) / 2 + Vector((0, 3.2, -3.5))
    for c_ in (MACRO + Vector((0.8, 0, -0.3)), TANK):
        common.add_area_light(tuple(c_ + Vector((-1.8, -2.6, 2.2))), tuple(c_), power=120, size=2.0,
                              color=(1.0, 0.95, 0.88), name="MacroKey")
        common.add_area_light(tuple(c_ + Vector((2.2, -2.0, 0.8))), tuple(c_), power=45, size=2.5,
                              color=(0.82, 0.9, 1.0), name="MacroFill")
        common.add_area_light(tuple(c_ + Vector((0.6, 1.8, 2.2))), tuple(c_), power=60, size=1.5, name="MacroRim")
    X = build_nozzle("BigNozzle", xray_on=True, internals=True)
    place(X, MACRO, (0, 0, 0), K)
    L = lambda p: to_world(X, p)                                  # noqa: E731
    f3, f4, f5, f6, f7 = s[3][0], s[4][0], s[5][0], s[6][0], s[7][0]
    f_hole = W("hole", 3)
    # x-ray fade: solid at the whip, glass by the "hole"
    for fac in XR_FACS:
        anim.socket_keys(fac, [(f3 + 4, 0.0), (f_hole - 2, 0.8)])
    # yellow ring round the hole
    ring_m = xray.glow("HoleRing", YELLOW, strength=4.0, alpha=0.95)
    hpw = L(X["hole"])
    ring = sr.torus("HoleRing", 0.075, 0.009, ring_m, loc=tuple(hpw + Vector((0, -0.08, -0.03))))
    ring.rotation_euler = (math.pi / 2, 0, 0)
    sr.pop_in([ring], f_hole, s[4][0] + 30)
    hole_lab = fe.text_box("HoleLabel", "TINY HOLE", hpw + Vector((0.05, -0.2, -0.3)), 0.07, (0.05, 0.05, 0.1),
                           principled("HoleLabPlate", YELLOW, rough=0.5, emit=0.5))
    sr.pop_in(hole_lab, f_hole + 2, s[4][0] + 20)

    # the filler neck (cut open) under the tip and the tank below; fuel level rises in shot 6
    tipw = L(tip_point())
    neck_m = xray.glow("NeckGlass", (0.75, 0.9, 1.0), strength=0.35, alpha=0.22)
    neck_r, neck_top, neck_bot = 0.26, tipw.z + 0.12, tipw.z - 1.2
    neck = cyl("Neck", neck_r, neck_top - neck_bot, (tipw.x, tipw.y, (neck_top + neck_bot) / 2), (0, 0, 1), neck_m, verts=48)
    neck_rim = sr.torus("NeckRim", neck_r, 0.012, principled("NeckRim", (0.35, 0.37, 0.4), metal=0.8, rough=0.3),
                        loc=(tipw.x, tipw.y, neck_top))
    lvl0, lvl1 = tipw.z - 0.5, tipw.z + 0.09
    fuel_pool_m = liquid_mat("FuelPool", (0, 0, 1), [(f3 - 8, 0.0), (s[8][0], (s[8][0] - f3 + 8) * 0.01)],
                             scale=2.0, strength=1.2, alpha=0.8)
    fuel_e = empty("FuelLevel", (tipw.x, tipw.y, neck_bot))
    fuel = cyl("FuelPool", neck_r - 0.01, 1.0, (tipw.x, tipw.y, neck_bot + 0.5), (0, 0, 1), fuel_pool_m, verts=48)
    keep(fuel, fuel_e)
    f_rise, f_over = W("rises", 6), W("hole", 6)
    h0, h1 = lvl0 - neck_bot, lvl1 - neck_bot
    anim.keys(fuel_e, "scale", [(f3, (1, 1, h0)), (f_rise - 4, (1, 1, h0 + 0.06)), (f_over + 4, (1, 1, h1)),
                                (total, (1, 1, h1 + 0.02))])
    # fuel pouring out of the tip into the neck while it flows
    run = [(f3 - 8, 0.0), (f_click, (f_click - f3 + 8) * 0.06), (f_click + 3, (f_click - f3 + 11) * 0.06 - 0.06)]
    sdw = L(tip_point()) - L(SPOUT_BASE)
    jet_pts = [tipw + sdw.normalized() * 0.01, tipw + sdw.normalized() * 0.12 + Vector((0, 0, -0.06)),
               Vector((tipw.x + sdw.x * 0.25, tipw.y, lvl0 + 0.02))]
    jet = sr.tube("Jet", jet_pts, 0.032, liquid_mat("JetLiquid", (0, 0, -1), run, scale=4.0, strength=1.8, alpha=0.8))
    jet.data.resolution_u = 16
    show([jet], f3 - 8, f_click + 3)
    droplet_m = liquid_mat("Droplet", strength=1.4, alpha=0.9)
    flow("JetDrop", jet_pts, 6, f_click + 1, f_click + 14, lambda f: 0.05, 0.022, droplet_m, seed=2, jitter=0.02)
    # fuel rushing through the body (shots 3-7), stops on the click: one liquid column with travelling streaks,
    # plus a few bubbles riding it
    fp = [L(p) for p in X["fuel_path"]]
    fuel_dir = (fp[-1] - fp[0]).normalized()
    fuel_r = NOZ.get("spout_r", 0.01) * K * 0.72
    fuel_col = sr.tube("FuelColumn", fp, fuel_r, liquid_mat("FuelLiquid", fuel_dir, run, scale=3.0, strength=1.7))
    fuel_col.data.resolution_u = 16
    show([fuel_col], f3 - 8, s[8][0] + 2)
    bub_m = xray.glow("FuelBubble", (1.0, 0.93, 0.75), strength=2.0, alpha=0.6)
    flow("Fuel", fp, 9, f3, f_click + 2, lambda f: 0.0 if f >= f_click else 0.03, fuel_r * 0.3, bub_m, seed=1,
         jitter=fuel_r * 0.4)
    # air dots: in through the hole, up the tube to the chamber, out the venturi port into the fuel (shots 4-6)
    air_m = xray.glow("AirDot", AIR, strength=3.0, alpha=0.95)
    nw = (L(X["hole_n"]) - L(Vector())).normalized()
    ap = [hpw + nw * 0.3, hpw] + [L(p) for p in X["air_path"]] + [L(X["venturi_port"][1]), L(X["venturi_port"][0])]
    f_sips, f_runs = W("sips", 4), W("runs", 6)
    air_rate = lambda f: 0.0 if f >= f_over + 2 else (0.018 if f < f5 else 0.022)  # noqa: E731
    flow("Air", ap, 14, f_sips - 4, f_click + 2, air_rate, 0.024, air_m, seed=5)
    # suction arrows (shot 5): yellow arrows on the tube, pointing toward the throat
    arr_m = xray.glow("Arrow", YELLOW, strength=3.5, alpha=0.95)
    f_sucks = W("sucks", 5)
    arrows = []
    vp0, vp1 = L(X["venturi_port"][0]), L(X["venturi_port"][1])
    for k_, (a, b) in enumerate(((vp1 + Vector((-0.2, -0.15, 0.22)), vp1 + Vector((-0.04, -0.15, 0.05))),
                                 (vp1 + Vector((0.22, -0.15, 0.2)), vp1 + Vector((0.05, -0.15, 0.04))))):
        objs = sr.straight_arrow(f"Suck{k_}", a, b, arr_m, thick=0.016)
        sr.pop_in(objs, f_sucks + k_ * 3, s[6][0])
        arrows += objs
    # "zzz" over the diaphragm while it rests ("Very relaxed")
    f_rel = W("relaxed", 5)
    dia_w = L(Vector((0.1, 0, 0.03)))
    for i in range(3):
        z = sr.label(f"Zzz{i}", "z", dia_w + Vector((0.12 + i * 0.09, -0.15, 0.14 + i * 0.1)), size=0.08 + i * 0.025,
                     color=(0.05, 0.1, 0.35), strength=1.2)
        sr.pop_in([z], W("Very", 5) + i * 4, f6 + 4)
    # the air runs out: the air tube/chamber glows red-ish "EMPTY" hint, the mask lens fills with fuel
    # big snorkel mask on the macro nozzle (shot 4 "snorkel"), fills with fuel in shot 6
    lens_fill = principled("BigMaskLens", (0.7, 0.9, 1.0), rough=0.05, emit=0.3)
    big_mask, big_lens, big_cheeks, _ = snorkel("BigMask", X, K, mat_lens=lens_fill)
    f_snork = W("snorkel", 4)
    sr.pop_in(big_mask[:3], f_snork, f_click + 4)
    show(big_cheeks, total + 2)                                       # macro mask: no cheeks
    bl = lens_fill.node_tree.nodes["Principled BSDF"]
    anim.socket_keys(bl.inputs["Base Color"], [(f_rise, (0.7, 0.9, 1.0, 1)), (f_over + 6, (*AMBER, 1))])
    anim.socket_keys(bl.inputs["Emission Color"], [(f_rise, (0.7, 0.9, 1.0, 1)), (f_over + 6, (*AMBER, 1))])
    # shot 7: suction yanks the diaphragm (magenta), latch flips, valve slams shut
    f_yank, f_latch = W("yanks", 7), W("latch", 7)
    de, la, va = X["diaphragm"], X["latch"], X["valve"]
    anim.keys(de, "location", [(f_yank - 1, tuple(de.location)), (f_yank + 3, tuple(de.location + Vector((0, 0, 0.007))))])
    dm = X["diaphragm_mat"].node_tree.nodes["Principled BSDF"]
    anim.socket_keys(dm.inputs["Emission Color"], [(f_yank - 1, (0.45, 0.06, 0.12, 1)), (f_yank + 2, (1.0, 0.1, 0.75, 1))])
    anim.socket_keys(dm.inputs["Emission Strength"], [(f_yank - 1, 0.2), (f_yank + 2, 4.0)])
    anim.socket_keys(dm.inputs["Base Color"], [(f_yank - 1, (0.45, 0.06, 0.12, 1)), (f_yank + 2, (1.0, 0.1, 0.75, 1))])
    anim.keys(la, "rotation_euler", [(f_latch, (0, 0, 0)), (f_latch + 3, (0, math.radians(-28), 0))])
    anim.keys(va, "location", [(f_click - 2, tuple(va.location)), (f_click + 1, tuple(va.location + Vector((-0.011, 0, 0))))])
    anim.keys(X["lever"], "rotation_euler", [(1, (0, lev_on, 0)), (f_click - 1, (0, lev_on, 0)), (f_click + 2, (0, lev_off, 0))])
    yank_lab = fe.text_box("YankLabel", "YANK!", dia_w + Vector((-0.1, -0.2, 0.35)), 0.08, (1, 1, 1),
                           principled("YankPlate", (1.0, 0.1, 0.7), rough=0.5, emit=0.6))
    sr.pop_in(yank_lab, f_yank + 2, f_latch + 2)
    click_lab = fe.text_box("ClickLabel", "CLICK!", L(Vector((0.06, 0, -0.03))) + Vector((0, -0.3, -0.45)), 0.11,
                            (0.05, 0.05, 0.1), principled("ClickPlate", YELLOW, rough=0.5, emit=0.6))
    sr.pop_in(click_lab, f_click, f_thats + 6)
    arrow_m = xray.glow("LatchArrow", YELLOW, strength=3.5, alpha=0.95)
    lat_w = L(Vector((0.07, 0, -0.016)))
    sr.pop_in(sr.straight_arrow("YankArrow", dia_w + Vector((0, -0.2, -0.05)), dia_w + Vector((0, -0.2, 0.22)), arrow_m,
                                thick=0.016), f_yank, f_latch + 4)
    sr.pop_in(sr.straight_arrow("LatchArrowO", lat_w + Vector((0.2, -0.2, 0.0)), lat_w + Vector((-0.05, -0.2, -0.12)),
                                arrow_m, thick=0.016), f_latch, f_click + 6)

    # ================================================ TANK: the top-off diagram (shot 8)
    tank_m = xray.glow("TankGlass", (0.75, 0.9, 1.0), strength=0.35, alpha=0.25)
    T = TANK
    box("Tank", T + Vector((-0.75, -0.45, -0.35)), T + Vector((0.75, 0.45, 0.35)), tank_m, bevel=0.12)
    box("TankFloor", T + Vector((-0.75, -0.45, -0.37)), T + Vector((0.75, 0.45, -0.35)),
                    principled("TankFloor", (0.3, 0.32, 0.36), metal=0.6, rough=0.4))
    # filler neck up and to the left
    pipe_m = xray.glow("TankPipe", (0.85, 0.95, 1.0), strength=0.9, alpha=0.55)
    sr.tube("FillNeck", [T + Vector((-0.5, 0, 0.3)), T + Vector((-0.8, 0, 0.85)), T + Vector((-0.9, 0, 1.1))],
                    0.09, pipe_m)
    # vent line from the tank top to the charcoal canister on the right
    vent_pts = [T + Vector((0.45, 0, 0.35)), T + Vector((0.5, 0, 0.7)), T + Vector((0.55, 0, 1.05))]
    sr.tube("VentLine", vent_pts, 0.045, pipe_m)
    can_c = T + Vector((0.55, 0, 1.4))
    box("Canister", can_c + Vector((-0.3, -0.25, -0.35)), can_c + Vector((0.3, 0.25, 0.35)),
              principled("Canister", (0.12, 0.13, 0.15), rough=0.5), bevel=0.05)
    granule_m = principled("Charcoal", (0.03, 0.03, 0.03), rough=0.9)
    rnd = random.Random(11)
    for i in range(20):
        ball(f"Granule{i}", rnd.uniform(0.035, 0.06), can_c + Vector((rnd.uniform(-0.22, 0.22), -0.26,
                                                                       rnd.uniform(-0.28, 0.25))), granule_m, seg=8)
    fe.text_box("CanLabel", "TRAPS GAS FUMES", can_c + Vector((-0.15, -0.4, 0.5)), 0.065, (1, 1, 1),
                          principled("CanLabPlate", (0.1, 0.45, 0.2), rough=0.5, emit=0.5))
    # fuel in the tank: nearly full, rises to the top, then into the vent line (red), toward the canister
    tank_fuel_e = empty("TankFuelLevel", T + Vector((0, 0, -0.34)))
    tank_fuel = box("TankFuel", T + Vector((-0.71, -0.41, -0.34)), T + Vector((0.71, 0.41, 0.66)),
                    fuel_mat("TankFuel", 1.4, 0.7))
    keep(tank_fuel, tank_fuel_e)
    f_flood, f_traps = W("flood", 8), W("traps", 8)
    anim.keys(tank_fuel_e, "scale", [(f_extra - 10, (1, 1, 0.62)), (f_extra + 2, (1, 1, 0.66)), (f_flood, (1, 1, 0.68))])
    creep_m = xray.glow("Creep", (1.0, 0.12, 0.05), strength=3.5, alpha=0.9)
    creep = sr.tube("Creep", vent_pts + [can_c + Vector((0.0, 0, -0.1))], 0.026, creep_m)
    creep.data.bevel_factor_mapping_end = "SPLINE"
    creep.data.bevel_factor_end = 0.0
    creep.data.keyframe_insert("bevel_factor_end", frame=f_flood - 2)
    creep.data.bevel_factor_end = 1.0
    creep.data.keyframe_insert("bevel_factor_end", frame=f_traps + 10)
    show([creep], f_flood - 2)
    x_m = xray.glow("RedX", (1.0, 0.05, 0.03), strength=4.0, alpha=0.95)
    xs = []
    for k_, a in enumerate((45, -45)):
        o = box(f"RedX{k_}", (-0.32, -0.035, -0.04), (0.32, 0.035, 0.04), x_m)
        o.location = can_c + Vector((0, -0.4, 0))
        o.rotation_euler = (0, math.radians(a), 0)
        xs.append(o)
    sr.pop_in(xs, f_traps + 12, s[9][0] + 8)
    # the squeezing nozzle in the neck (2.2x): lever pumps, fuel pours, "or spill": drips run down
    Y = build_nozzle("TopNozzle")
    neck_top2 = T + Vector((-0.9, 0, 1.1))
    place(Y, neck_top2 + Vector((-0.38, 0, 0.32)), (0, 25, 0), 2.2)
    anim.keys(Y["lever"], "rotation_euler", [(f_extra - 12, (0, lev_off, 0)), (f_extra - 8, (0, lev_on, 0)),
                                             (f_traps + 10, (0, lev_on, 0)), (f_traps + 14, (0, lev_off, 0))])
    drip_m = fuel_mat("Drip", 2.0, 0.85)
    f_spill = W("spill", 8)
    for i in range(6):
        o = ball(f"Drip{i}", 0.03, neck_top2 + Vector((0.08, -0.06, 0)), drip_m, seg=10)
        fa = f_spill - 6 + i * 4
        anim.keys(o, "location", [(fa, tuple(neck_top2 + Vector((0.1, -0.1, -0.02)))),
                                  (fa + 10, tuple(neck_top2 + Vector((0.18, -0.1, -0.9))))])
        show([o], fa, fa + 10)
    spill_lab = fe.text_box("SpillLabel", "SPILL", neck_top2 + Vector((0.55, -0.3, -0.25)), 0.07, (1, 1, 1),
                            principled("SpillPlate", (0.85, 0.08, 0.05), rough=0.5, emit=0.6))
    sr.pop_in(spill_lab, f_spill, s[9][0] + 8)
    macro = [o for o in bpy.data.objects if o not in before]

    # each shot renders only its own set (soda_tab: ~4x faster frames)
    stb.hide_sets([(station, [(1, f3 + 9), (f_thats - 8, f_extra + 9), (f9 - 8, total)]),
                   (macro, [(f3 - 8, f_thats + 9), (f_extra - 8, f9 + 9)])], total)

    # ------------------------------------------------ camera anchors
    w.anchor("hook", lambda f: (sc.frame_set(f), nroot.matrix_world @ Vector((0.1, 0, 0.0)))[1], 0.16)
    w.anchor("nozzle", lambda f: (sc.frame_set(f), nroot.matrix_world @ Vector((0.11, 0, -0.01)))[1], 0.14)
    w.anchor("hand", lambda f: (sc.frame_set(f), nroot.matrix_world @ Vector((0.05, 0, 0.1)))[1], 0.42)
    w.anchor("man", tuple(MAN_AT + Vector((-0.25, 0.25, 1.15))), 0.75)
    w.anchor("hole", tuple(hpw + Vector((-0.05, 0, 0.02))), 0.32)
    w.anchor("spout", tuple(L(Vector((0.2, 0, -0.03)))), 0.62)
    w.anchor("body", tuple(L(Vector((0.1, 0, 0.0)))), 0.5)
    w.anchor("tip", tuple(tipw + Vector((0.0, 0, -0.05))), 0.42)
    w.anchor("chamber", tuple(L(Vector((0.08, 0, 0.0)))), 0.38)
    w.anchor("tank", tuple(T + Vector((-0.1, 0, 0.65))), 1.1)
    w.anchor("canister", tuple(can_c + Vector((-0.1, 0, 0.1))), 0.6)
    w.anchor("both", tuple((MAN_AT + WOMAN_AT) / 2 + Vector((0.0, -0.1, 1.05))), 1.3)
    w.anchor("pat", tuple(Vector((-1.6, -1.15, 1.2))), 0.8)
    w.anchor("hung", lambda f: (sc.frame_set(f), nroot.matrix_world @ (mask_c + Vector((-0.03, 0, 0.03))))[1], 0.3)
    w.anchor("joke", tuple(hang_at.lerp(WOMAN_AT, 0.5) + Vector((0.0, 0.0, 1.1))), 1.05)
    w.anchor("hang", tuple(hang_at.lerp(MAN_AT, 0.5) + Vector((0.0, -0.1, 1.15))), 0.8)


def _log_reach(side, dist):
    print(f"[gas_pump] reach {side}: hand {dist * 100:.1f} cm from target", flush=True)


def _eval(obj, f):
    sc = bpy.context.scene
    sc.frame_set(f)
    return obj.matrix_world.translation.copy()


SHOTS = {}
