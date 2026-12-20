"""'How A Tiny Domino Topples A Giant' (domino_chain): the park kit + real rigid-body falls (lib/rigid.py, lib/domino.py).

PARK (origin): a picnic table carrying the 13-domino run (5 mm to 65 cm, each 1.5x the last) and a paved yard in front of
it for the stone slab (lifting, bonk, gnome). GIANTS (G, 400 m away): numbers 14 to 29 at TRUE scale, up to 426 m, beside a
real house. Each set renders only in its own shots; they swap on clean cuts.
Cameras are placed here as plain positions (domino.set_view); script.json keeps the targets and words.
"""
import math
import random

import bpy
from mathutils import Matrix, Quaternion, Vector, noise

from lib import anim, common, limb, outdoor, rigid
from lib import domino as dm
from shots import mosquito_magnet as mm
from shots import power_line as pl
from shots import quicksand as qs
from shots import saw_stop as st
from shots import soda_tab as stb
from shots import stuck_ring as sr

principled, box, ball, cyl, keep = st.principled, st.box, st.ball, st.cyl, st.keep
hide_keys, stand, warp, dust = pl.hide_keys, dm.stand, dm.warp, dm.dust
rad, V, TH = math.radians, Vector, dm.TH

TAB = V((1.2, 1.4, 0.0))                   # picnic table centre, long side along X
RUN = V((-0.06, 1.36, 0.742))              # first (tiny) domino on the table
YARD = V((0.75, -1.5, 0.0))                # the paved yard: slab shots
G = V((400.0, 0.0, 0.0))                   # true-scale giants
H1 = 0.005                                 # first height; every next one is 1.5x
SLAB = 0.97                                # number 14: the stone one people handle
YELLOW, NAVY = (1.0, 0.82, 0.05), (0.05, 0.08, 0.25)


# ================================================================ props
def cotton_wisp():
    """A pinch of cotton wool: hundreds of fine curling fibres round a soft core."""
    rnd = random.Random(5)
    m = principled("Cotton", (0.93, 0.93, 0.92), rough=0.95)
    g3 = lambda: V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))     # noqa: E731
    cu = bpy.data.curves.new("CottonWisp", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.00007, 1
    for _ in range(1500):
        p = g3().normalized() * 0.0062 * rnd.random() ** 0.45
        p.z *= 1.25
        d = g3().normalized()
        sp = cu.splines.new("POLY")
        sp.points.add(9)
        for q in sp.points:
            q.co = (*p, 1)
            d = (d + g3() * 0.42 - p * 25).normalized()
            p = p + d * 0.00085
    cu.materials.append(m)
    o = bpy.data.objects.new("CottonWisp", cu)
    bpy.context.scene.collection.objects.link(o)
    core = ball("CottonCore", 0.0046, (0, 0, 0), m, seg=24)
    core.parent = o
    return o


def clipboard():
    """Clipboard with a building permit on it, facing -Y, centre at the origin. Returns (board, the DENIED stamp)."""
    wood = dm.photo_mat("Hardboard", "weathered_planks", 3.0, (0.49, 1.2, 0.75), 0.6, 0.1)
    board = box("Clipboard", (-0.115, 0.0, -0.16), (0.115, 0.004, 0.16), wood, bevel=0.003)
    steel = principled("ClipSteel", (0.75, 0.76, 0.78), metal=1.0, rough=0.25)
    ink, red = principled("PermitInk", (0.03, 0.05, 0.15), rough=0.7), principled("PermitRed", (0.75, 0.03, 0.03), rough=0.6)
    parts = [box("Permit", (-0.103, -0.0016, -0.148), (0.103, -0.0004, 0.132), principled("PermitPaper", (0.9, 0.9, 0.87), rough=0.8)),
             box("Clip", (-0.05, -0.008, 0.128), (0.05, 0.006, 0.158), steel, bevel=0.004),
             cyl("ClipRod", 0.006, 0.09, (0, -0.006, 0.146), (1, 0, 0), steel, verts=24)]

    def line(txt, size, z, mat, turn=0.0):
        cu = bpy.data.curves.new("PermitText", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = txt, size, "CENTER", "CENTER", 0.0002
        cu.font = bpy.data.fonts.load(common.ROOT + "/assets/fonts/Montserrat-Black.ttf", check_existing=True)
        cu.materials.append(mat)
        o = bpy.data.objects.new("PermitText", cu)
        bpy.context.scene.collection.objects.link(o)
        o.location, o.rotation_euler = (0, -0.0021, z), (rad(90), turn, 0)
        parts.append(o)
        return o
    line("BUILDING", 0.034, 0.098, ink)
    line("PERMIT", 0.044, 0.062, ink)
    line("1 domino", 0.026, 0.02, ink)
    line("426 metres", 0.026, -0.012, ink)
    for i in range(3):
        parts.append(box(f"PermitRule{i}", (-0.08, -0.002, -0.045 - i * 0.018), (0.08, -0.0014, -0.043 - i * 0.018), ink))
    stamp = line("DENIED", 0.046, -0.105, red, rad(-12))
    for o in parts:
        keep(o, board)
    return board, stamp


def true_giants(ink, rnd):
    """Numbers 14 to 29 at real size and real spacing, running away along +Y. Returns (objects, {n: (y, height)})."""
    out, marks, h, y = [], {}, H1 * 1.5 ** 13, 0.0
    for n in range(14, 30):
        per = 1.0 if h < 3 else min(6.0, h / 9.0)                             # the concrete keeps about its real grain
        m = dm.photo_mat(f"Giant{n}", "concrete_pavement", per, (0.5, 0.55, 1.25), 0.9, 0.25, far=1500.0)
        o = dm.make(f"Giant{n}", h, (rnd.randint(1, 6), rnd.randint(1, 6)), m, ink)
        o.location, o.rotation_quaternion = G + V((0, y, 0)), Quaternion((0, 0, 1), rad(90))
        out.append(o)
        marks[n] = (y, h)
        y += TH * h / 2 + 0.6 * h + TH * h * 1.5 / 2
        h *= 1.5
    return out, marks


def table_grain(meshes):
    """Fine wood fibres on the table's own photo texture: the macro shots look at 3 cm of it."""
    for m in {sl.material for o in meshes for sl in o.material_slots}:
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        src = b.inputs["Base Color"].links[0].from_socket
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (500, 60, 500)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        n1 = dm.node(nt, "ShaderNodeTexNoise", Scale=1.6, Detail=9.0, Roughness=0.7)
        nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
        mr = dm.node(nt, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.7, "To Min": 0.62, "To Max": 1.2})
        nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "SCALE"
        nt.links.new(src, mul.inputs[0])
        nt.links.new(mr.outputs["Result"], mul.inputs["Scale"])
        nt.links.new(mul.outputs[0], b.inputs["Base Color"])


def play_yaw(o, sm, i, t, a, b, org, yaw):
    """rigid.play turned about the vertical (the slab falls the other way)."""
    z, last = Quaternion((0, 0, 1), yaw), None
    for f in range(a, b + 1):
        p, q = rigid.sample(sm, i, t(f))
        qq = z @ q @ z.inverted()
        if last is not None and qq.dot(last) < 0:
            qq.negate()
        last = qq.copy()
        o.location, o.rotation_quaternion = V(org) + z @ p, qq
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion", frame=f)


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    rnd = random.Random(7)

    # falls first, in their own scratch scene (a few seconds of CPU)
    chain = dm.chain(13, H1)
    sim = rigid.simulate(chain, push=(0, 14), seconds=4.2, friction=0.6)
    demo_p = dm.chain(5, 0.12)
    demo = rigid.simulate(demo_p, push=(0, 12), seconds=4.0, friction=0.6)
    slab_size = (SLAB * TH, SLAB / 2, SLAB)
    bonk = rigid.simulate([{"size": (0.016, 0.08, 0.16), "x": 0.0}, {"size": slab_size, "x": 0.17}], push=(0, 12), seconds=3.0, friction=0.3)
    single = rigid.simulate([{"size": slab_size, "x": 0.0}], push=(0, 7.5), seconds=3.0, friction=0.7)
    down = [rigid.time_when(sim, i, 60) for i in range(13)]
    print("[domino_chain] chain down at", [round(x, 2) if x else x for x in down], "demo", rigid.time_when(demo, 4, 80), flush=True)
    if any(x is None for x in down) or rigid.tilt(bonk, 1, 2.9) > 1:
        raise RuntimeError("domino physics: the chain stalled or the huge one moved")

    # ------------------------------------------------ park
    before = set(bpy.data.objects)
    outdoor.build("park", seed=11)
    env = next(n for n in sc.world.node_tree.nodes if n.type == "MAPPING")
    env.inputs["Rotation"].default_value[2] = rad(210)                         # the photo's sun behind the camera, right
    sun = next(o for o in bpy.data.objects if o.name.startswith("Sun_"))
    sun.rotation_euler = (rad(52), 0, rad(32))
    for c in bpy.data.objects["park_wooden_picnic_table"].children_recursive:
        c.hide_render = c.hide_viewport = True                                 # the kit's far table: ours is the hero
    _troot, tmesh = st.place_prop("wooden_picnic_table", "RunTable", tuple(TAB), rot_z=90)
    table_grain(tmesh)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def top(x, y):
        hit, p, *_ = sc.ray_cast(dg, V((x, y, 2.5)), V((0, 0, -1)))
        return p.z if hit else RUN.z

    ink = principled("PipInk", (0.012, 0.012, 0.014), rough=0.35)
    bone = dm.ivory()
    wood = [dm.photo_mat(f"DominoWood{i}", "weathered_planks", 1.3, (0.5 + 0.01 * (i - 2), 1.5, 1.25 - 0.08 * (i % 3)), 0.55, 0.25,
                         rot=(0, rad(90), 0)) for i in range(5)]
    # the run: 13 bone dominoes, each 1.5x the last
    faces = [(6, 6), (5, 4), (3, 6), (2, 5), (4, 4), (6, 1), (5, 3), (2, 2), (6, 4), (1, 5), (3, 3), (6, 5), (5, 5)]
    run, spots = [], []
    for i, p in enumerate(chain):
        o = dm.make(f"Run{i + 1}", p["size"][2], faces[i], bone, ink)
        x, hw = RUN.x + p["x"], p["size"][1] * 0.4
        spots.append(V((x, RUN.y, max(top(x, RUN.y), top(x, RUN.y - hw), top(x, RUN.y + hw)))))
        stand(o, 1, spots[i])
        run.append(o)
    tiny, t0 = run[0], spots[0]
    # demo chain (shot 2): five wooden ones, 12 cm up
    D0 = V((0.18, RUN.y, 0.7422))
    demo_o = []
    for i, p in enumerate(demo_p):
        o = dm.make(f"Demo{i + 1}", p["size"][2], [(2, 3), (4, 1), (6, 2), (3, 5), (6, 6)][i], wood[i], ink)
        stand(o, 1, D0 + V((p["x"], 0, 0)))
        demo_o.append(o)
    # the stone slab (yard shots) with the energy fill, and the little one that bonks it
    stone, level = dm.photo_mat("SlabStone", "concrete_pavement", 1.0, (0.5, 0.6, 1.2), 0.9, 0.45, charge=True)
    slab = dm.make("Slab", SLAB, (6, 5), stone, ink)
    small = dm.make("Small", 0.16, (2, 1), wood[1], ink)
    dust_m = dm.puff_mat("Dust", (0.72, 0.63, 0.5), density=1.3)
    plate = principled("PlateY", YELLOW, rough=0.5, emit=0.15)

    # ------------------------------------------------ people
    man = qs.Actor(w.script["roster"]["male"], V((0, 0, 0)), 1.8)
    man.tee("@WhyInsideFilms", 0.034)
    wom = qs.Actor(w.script["roster"]["female"], V((0, 0, 0)), 1.68)
    EAST, WEST = pl.yaw_to(V((1, 0, 0))), pl.yaw_to(V((-1, 0, 0)))
    KW, KM = V((-0.62, 1.62, 0)), V((-0.6, 0.86, 0))                          # their places at the table's left end
    miss = {}

    def note(tag, v):
        if v > 0.012:
            miss[tag] = round(v, 3)

    def fingers(a, sd, curl, thumb, index):
        k = 1 if sd == "l" else -1
        return {**a.grip(sd, curl, thumb), **{f"index_0{j + 1}_{sd}": (0, k * d, 0) for j, d in enumerate(index)}}
    point_hand = lambda a, sd: fingers(a, sd, 70, 30, (12, 16, 8))           # noqa: E731
    pinch = lambda a, sd: fingers(a, sd, 48, 30, (38, 46, 20))               # noqa: E731
    stood = dict(upperleg_l=(0, 0, 0), lowerleg_l=(0, 0, 0), upperleg_r=(0, 0, 0), lowerleg_r=(0, 0, 0))

    def scene_start(a, f, at, yaw, **bones):
        """People change place on a hard cut only: freeze the old pose on f-1, take the new one on f."""
        if f > 1:
            limb.hold(a, f - 1)
        a.put(f, at, yaw)
        a.P.pose(f, **{**stood, **a.hang("l"), **a.hang("r"), **a.soft(), "hand_l": (0, 0, 0), "hand_r": (0, 0, 0),
                       "head": (0, 0, 0), "spine_02": (0, 0, 0), **bones})

    # ---- shot 1: her fingertip teases the tiny domino; he watches
    f_row, f_emp, f_press = W("twenty-ninth", 1), W("Empire", 1), W("pressure", 1)
    scene_start(wom, 1, KW, EAST, head=(16, 0, 0), spine_02=(20, 0, 0), **point_hand(wom, "r"))
    scene_start(man, 1, KM, EAST, head=(26, 0, 10), spine_02=(10, 0, 0))
    tip_at = lambda gap, dz: t0 + V((-TH * H1 / 2 - 0.0045 - gap, 0, H1 * 0.8 + 0.0035 + dz))       # noqa: E731
    fdir, palm = V((0.93, 0.12, -0.42)), V((-0.42, 0, -0.9))
    for f, g, dz in ((1, 0.011, 0.002), (6, 0.004, 0.0), (9, 0.0, 0.0), (13, 0.0, 0.0), (19, 0.007, 0.001), (26, 0.003, 0.0), (31, 0.0, 0.0),
                     (36, 0.009, 0.002), (f_row + 6, 0.012, 0.004), (f_emp - 1, 0.01, 0.004)):
        note(f"finger{f}", limb.touch(wom, f, "r", tip_at(g, dz), fdir, palm, pole=(-0.2, -0.6, -1)))
    for f, d in ((1, 0), (9, 0), (11, 3.4), (14, 4.4), (17, -2.2), (20, 1.4), (23, -0.7), (26, 0), (30, 0), (32, 3.2), (35, 4.6), (38, -2.4),
                 (41, 1.5), (44, -0.8), (47, 0.3), (50, 0)):
        stand(tiny, f, t0, abs(d), 1 if d >= 0 else -1)
    man.P.pose(f_emp, head=(20, 0, 4), spine_02=(8, 0, 0))
    man.P.pose(f_press - 4, head=(-14, 0, 12), spine_02=(0, 0, 4))                      # looks up at where 29 would end...
    man.P.pose(f_press + 6, head=(-12, 0, 10))
    man.P.pose(s[1][1], head=(4, 0, -38), spine_02=(2, 0, -14))                         # ...and at us

    # ---- shot 2: five wooden ones in slow motion
    f2, f2e = s[2]
    f_k, f_same, f_bul = W("knock", 2), W("same", 2), W("bullying", 2)
    hit = [rigid.time_when(demo, i, 2.0) for i in range(5)]
    endt = rigid.time_when(demo, 4, 80)
    wt = warp([(f_k - 12, 0.0), (f_k + 2, hit[1]), (f_same - 4, hit[2] - 0.01), (f_same + 2, hit[2] + 0.03), (f_bul + 4, hit[4]),
               (f_bul + 22, endt), (f_bul + 40, endt + 0.6)])
    for i, o in enumerate(demo_o):
        rigid.play(o, demo, i, wt, f_k - 12, f2e, D0)
    for k in range(6):                                                                   # the first one leans into its fall
        stand(demo_o[0], f_k - 18 + k, D0, 12 * (k / 6) ** 2)
    hide_keys(demo_o, [(1, True), (f2, False), (s[3][0], True)])
    hide_keys(run, [(1, False), (f2, True), (s[3][0], False)])
    scene_start(man, f2, KM + V((-0.1, 0.1, 0)), EAST, head=(22, 0, 0), spine_02=(6, 0, 0))
    scene_start(wom, f2, KW, EAST, head=(20, 0, 0), spine_02=(4, 0, 0))
    man.P.pose(f_bul - 4, head=(22, 0, 0))
    man.P.pose(f_bul + 14, head=(14, 0, 0), spine_02=(-5, 0, 0))
    wom.P.pose(f_bul + 16, head=(12, 0, 0), spine_02=(-3, 0, 0))
    for i, (txt, word) in enumerate((("1x", "domino"), ("1.5x", "half"))):
        p = demo_p[i]
        o = pl.tbox(f"Lab{txt}", txt, D0 + V((p["x"] - 0.01, -p["size"][1] / 2 - 0.02, p["size"][2] + 0.04)), 0.045, NAVY, plate)
        sr.pop_in(o, W(word, 2), f_same - 2)

    # ---- shot 3: the cotton touches the first domino; the real chain starts
    f3 = s[3][0]
    f_hit = W("billion", 4) + 2                                                          # number 13 lands on "billion"
    f_go = f_hit - round(rigid.time_when(sim, 12, 84) * 24 / 0.88)
    scene_start(wom, f3, KW, EAST, head=(16, 0, 0), spine_02=(20, 0, 0), **pinch(wom, "r"))
    scene_start(man, f3, KM + V((-0.08, 0, 0)), EAST, head=(24, 0, 8), spine_02=(6, 0, 0))
    cot_at = lambda gap: t0 + V((-TH * H1 / 2 - 0.0062 - gap, 0, 0.0075))               # noqa: E731
    for f, g in ((f3, 0.034), (f3 + 18, 0.02), (f_go - 24, 0.016), (f_go - 10, 0.007), (f_go - 1, 0.0005), (f_go + 4, -0.0015), (f_go + 14, 0.02)):
        note(f"cotton{f}", limb.touch(wom, f, "r", cot_at(g) + V((-0.009, 0, 0.0085)), V((0.8, 0.1, -0.6)), V((-0.6, 0, -0.8)), pole=(-0.2, -0.6, -1)))
    cot = cotton_wisp()
    sc.frame_set(f3 + 18)
    cot.location = cot_at(0.02)
    bpy.context.view_layer.update()
    mm.pin(cot, wom.rig, wom.p.bone("hand_r"), f3 + 18)
    wom.P.pose(f_go + 8, head=(10, 0, 0))
    for i, o in enumerate(run):
        rigid.play(o, sim, i, lambda f: (f - f_go) / 24 * 0.88, f_go, f_hit + 24, V((RUN.x, RUN.y, spots[i].z)))
    for k in range(6):
        stand(tiny, f_go - 6 + k, t0, 14 * (k / 6) ** 2)
    land = V((RUN.x + chain[12]["x"] + chain[12]["size"][2] * 0.55, RUN.y, 0.745))
    dust("SlamA", land, f_hit, 0.36, 0.19, 0.16, 26, dust_m, life=40, seed=3)

    # ---- shot 4: they jump back from the slam; she hides the evidence
    f_cot = W("Cotton", 4)
    limb.hold(man, f_hit - 2)
    limb.hold(wom, f_hit - 2)
    man.P.pose(f_hit + 5, head=(8, 0, 0), spine_02=(-12, 0, 0), **man.off("l", 0.3, 0.3, -0.3), **man.off("r", 0.3, 0.3, -0.3))
    man.put(f_hit + 6, KM + V((-0.2, 0, 0)), EAST)
    man.P.pose(f_cot + 10, head=(14, 0, -10), spine_02=(0, 0, 0), **man.hang("l"), **man.hang("r"))
    wom.P.pose(f_hit + 5, head=(0, 0, 0), spine_02=(-8, 0, 0), **wom.off("r", 0.16, 0.5, -0.05), **wom.off("l", 0.3, 0.3, -0.4), hand_r=(0, 0, 0))
    wom.P.pose(f_cot - 2, head=(26, 0, -8), spine_02=(0, 0, 0), **wom.off("r", 0.1, 0.52, -0.1), **wom.hang("l"))      # looks at the wisp
    wom.P.pose(f_cot + 12, head=(22, 0, -10), **wom.off("r", 0.12, 0.5, -0.14))
    wom.P.pose(f_cot + 21, head=(4, 0, -34), spine_02=(0, 0, -8), **wom.off("r", 0.34, 0.02, -0.72, pole=(-0.6, 1, -0.2)))
    wom.P.pose(f_cot + 29, head=(2, 0, -44), spine_02=(0, 0, -12), **wom.off("r", -0.1, -0.3, -0.7, pole=(-1, 0.8, 0)))   # behind her back
    hide_keys([cot, *cot.children], [(1, True), (f3, False), (s[5][0], True)])

    # ---- shot 5: he heaves the slab upright, it charges, he lets it go
    f5, f_fall, f_go5 = s[5][0], W("falling", 5), W("go", 5)
    B5 = YARD.copy()
    scene_start(wom, f5, V((-0.05, -0.2, 0)), rad(38), head=(8, 0, 10))
    wom.P.pose(f5, **wom.arm("l", V((0.2, -0.04, 1.0)), pole=(1, 0.3, 0)), **wom.arm("r", V((-0.2, -0.04, 1.0)), pole=(-1, 0.3, 0)))
    scene_start(man, f5, B5 + V((1.1, 0, 0)), WEST)
    hip_z = man.hip_off.z
    sc.frame_set(f5)
    bpy.context.view_layer.update()
    foot_z = man.bone_w("foot_l").z
    f_stand = W("Lifting", 5) + 6
    steps = {"l": [(0.0, 1.12), (0.42, 0.86), (1.0, 0.62)], "r": [(0.0, 1.36), (0.25, 1.1), (0.75, 0.84), (1.0, 0.84)]}

    def along(pts, u):
        for (a, x), (b, y) in zip(pts, pts[1:]):
            if u <= b:
                k = (u - a) / max(1e-6, b - a)
                return x + (y - x) * (k * k * (3 - 2 * k)), 0.05 * math.sin(math.pi * k) if x != y else 0.0
        return pts[-1][1], 0.0
    for i, f in enumerate([*range(f5, f_stand, 3), f_stand]):
        u = (f - f5) / (f_stand - f5)
        k = u * u * (3 - 2 * u)
        th = 60 * (1 - k) + (1.4 if i % 2 else -1.4) * (1 - u) * (u > 0.02)               # shakes with the effort
        stand(slab, f, B5, max(0.0, th), 1)
        q, loc = slab.rotation_quaternion.copy(), slab.location.copy()
        man.put_hip(f, B5 + V((1.22 - 0.5 * k, 0, 0.66 + (hip_z - 0.70) * k)), WEST, rad(34 * (1 - k) + 6))
        man.P.pose(f, spine_02=(14 * (1 - k) + 2, 0, 0), head=(-24 * (1 - k) + 4, 0, 5 if i % 2 else -2), **man.grip("l", 26, 10), **man.grip("r", 26, 10))
        for sd, yy in (("l", -0.13), ("r", 0.13)):                                       # facing -X his left is at -Y
            x, lift = along(steps[sd], u)
            note(f"foot{sd}{f}", limb.plant(man, f, sd, B5 + V((x, yy, foot_z + lift)), pole=(-1, 0, 0.2)))
            nrm = q @ V((1, 0, 0))                                                       # palms flat on the raised face
            hold_p = loc + q @ V((TH * SLAB / 2, yy * 1.1, 0.67 * SLAB)) + nrm * 0.035
            note(f"palm{sd}{f}", limb.reach(man, f, sd, hold_p, pole=(0.3, yy * 4, -1)))
            limb.turn_hand(man, f, sd, q @ V((0, 0, 1)), -nrm)
    limb.hold(man, f_fall - 3)
    flat = rigid.time_when(single, 0, 86)
    t5 = warp([(f_fall, 0.0), (f_go5 + 1, flat), (f_go5 + 26, flat + 1.0)])
    stand(slab, f_fall - 7, B5)
    for k in range(6):
        stand(slab, f_fall - 6 + k, B5, 7.5 * (k / 6) ** 2, -1)
    play_yaw(slab, single, 0, t5, f_fall, s[5][1], B5, math.pi)
    man.P.pose(f_fall + 3, **man.off("l", 0.2, 0.72, 0.0), **man.off("r", 0.2, 0.72, 0.0), spine_02=(8, 0, 0), hand_l=(0, 0, 0), hand_r=(0, 0, 0))
    man.P.pose(f_go5 + 8, **man.hang("l"), **man.hang("r"), **man.soft(), spine_02=(0, 0, 0), head=(20, 0, 0), hand_l=(0, 0, 0), hand_r=(0, 0, 0))
    man.P.pose(W("basically", 5), head=(16, 0, 4))
    man.P.pose(W("batteries", 5), head=(2, 0, 42), spine_02=(0, 0, 14))                    # out of breath, at us
    man.P.pose(s[5][1], head=(5, 0, 46), spine_02=(3, 0, 16))
    wom.P.pose(f_go5 - 2, head=(8, 0, 10), spine_02=(0, 0, 0))
    wom.P.pose(f_go5 + 5, head=(16, 0, 6), spine_02=(-5, 0, 0))
    pl.key_socket(level, [(1, -0.1), (f5, 0.02), (f_stand, 0.8), (W("stores", 5), 0.9), (W("energy", 5, 2), 1.03), (f_go5, 1.03), (f_go5 + 4, 1.1),
                          (f_go5 + 14, -0.1), (total, -0.1)])
    dust("SlamB", B5 + V((-SLAB / 2, 0, 0.02)), f_go5 + 1, 0.5, 0.25, 0.22, 26, dust_m, life=42, seed=5, gone=s[6][0])

    # ---- shot 6: a small one bonks the huge one; everyone waits
    f6, f_big, f_just = s[6][0], W("big", 6), W("just", 6)
    B6 = YARD + V((0.35, 0, 0))
    stand(slab, f6, B6 + V((0.17, 0, 0)))
    t_b = rigid.time_when(bonk, 0, 28)
    rigid.play(small, bonk, 0, warp([(f_big - 8, 0.0), (f_big + 3, t_b), (f_big + 34, t_b + 1.2)]), f_big - 8, f_big + 34, B6)
    for k in range(6):
        stand(small, f_big - 14 + k, B6, 12 * (k / 6) ** 2)
    hide_keys([small], [(1, True), (f6, False), (s[7][0], True)])
    knees = lambda a: {**a.off("l", 0.12, 0.52, -0.8, pole=(1, 0.6, -0.2)), **a.off("r", 0.12, 0.52, -0.8, pole=(-1, 0.6, -0.2))}       # noqa: E731
    scene_start(man, f6, B6 + V((-0.36, 0.72, 0)), rad(12), head=(26, 0, 0))
    scene_start(wom, f6, B6 + V((0.62, 0.78, 0)), rad(-14), head=(26, 0, 0))
    for a, dly in ((man, 0), (wom, 5)):
        a.P.pose(f_big + 6, **a.hang("l"), **a.hang("r"), head=(26, 0, 0), spine_02=(2, 0, 0))
        a.P.pose(f_just + dly, **knees(a), spine_02=(22, 0, 0), head=(16, 0, 0))          # both lean in: nothing happens
        a.P.pose(f_just + 22 + dly, spine_02=(26, 0, 0), head=(14, 0, 0))
    f_look = W("looking", 6)
    man.P.pose(f_look + 12, head=(6, 0, 34))                                              # they look at each other
    wom.P.pose(f_look + 15, head=(6, 0, -34))
    for a in (man, wom):
        a.P.pose(W("perfect", 6), **a.hang("l"), **a.hang("r"), spine_02=(2, 0, 0), head=(18, 0, 0))
    sr.pop_in(pl.tbox("LabMax", "MAX 2x", B6 + V((0.14, -0.36, 0.52)), 0.15, NAVY, plate), W("double", 6), s[7][0])

    # ------------------------------------------------ the true-size giants (posed in order: each shot's hold reads the one before)
    near = set(bpy.data.objects)
    giants, marks = true_giants(ink, rnd)
    outdoor.plane("GiantGround", 140.0, outdoor.pbr_material("leafy_grass", 3.0, name="GiantGrass", tint=(0.56, 1.35, 0.8), fade=(45, 68)), loc=tuple(G))
    outdoor.lawn("GiantLawn", sx=34.0, sy=34.0, center=(G.x + 4, G.y + 3), density=70, seed=4)
    y20 = marks[20][0]
    y29, h29 = marks[29]
    pl.import_scaled(("models", "american_house", "scene.gltf"), "House", 8.2, G + V((14.5, y20 + 1.5, 0)))
    rt = random.Random(21)
    for i, (t, x, y, k) in enumerate((("jacaranda_tree", -11, 17, 1.0), ("island_tree_01", -8.5, 25, 1.1), ("tree_small_02", -15, 12, 1.2),
                                      ("jacaranda_tree", 27, 24, 1.1), ("island_tree_01", -18, 27, 1.3), ("tree_small_02", 4.6, 27, 1.2),
                                      ("shrub_02", -4.6, 13, 1.2), ("shrub_01", 5.4, 10, 1.1), ("shrub_04", -6.5, 9.5, 1.2),
                                      ("island_tree_01", -26, 40, 1.4), ("jacaranda_tree", -15, 44, 1.3))):
        outdoor.scatter_one(t, f"GTree{i}", (G.x + x, G.y + y), rt.uniform(0, 360), k, rt)
    cloud_m = dm.haze(dm.puff_mat("Cloud", (1.0, 1.0, 1.0), density=2.4, scale=1.7), 5000.0)
    for i in range(34):                                                                    # a bank that swallows its top
        a = rt.uniform(0, 2 * math.pi)
        q = G + V((math.cos(a) * rt.uniform(20, 250), y29 - 40 + math.sin(a) * rt.uniform(10, 70), h29 * 0.8 + rt.gauss(0, 20)))
        r = rt.uniform(42, 85)
        o = ball(f"Cloud{i}", 1.0, q, cloud_m, seg=48)
        for v in o.data.vertices:
            v.co *= 1 + 0.4 * noise.noise(v.co * 1.3 + V((i * 2.7, 1, 0))) + 0.16 * noise.noise(v.co * 3.6 + V((i, 5, 0)))
        o.scale = (r * 1.35, r, r * 0.62)
        o.visible_shadow = False
        anim.keys(o, "location", [(1, tuple(q)), (total, tuple(q + V((38, 0, 0))))])
    hide_keys(giants[:5], [(1, True), (f_emp, False), (f_press, True)])                    # 14-18 would hide number 20's foot
    # shot 7: him at the foot of number 20, her with the paperwork
    f7, f_29, f_perm = s[7][0], W("twenty-nine", 7), W("permit", 7)
    scene_start(man, f7, G + V((-1.5, y20 - 1.1, 0)), rad(180), head=(-30, 0, 0), spine_02=(-8, 0, 0))
    man.P.pose(f7 + 26, head=(-40, 0, 0), spine_02=(-12, 0, 0))
    man.P.pose(f_29, head=(-42, 0, -10))
    WF = G + V((-3.3, -5.5, 0))
    scene_start(wom, f7, WF, rad(8))
    board, stamp = clipboard()
    board.matrix_world = Matrix.Translation(WF + V((0.1, -0.36, 1.24))) @ Matrix.Rotation(rad(6), 4, "Z") @ Matrix.Rotation(rad(-8), 4, "X")
    bpy.context.view_layer.update()
    for sd, k in (("l", 1), ("r", -1)):
        wom.P.pose(f7, **wom.grip(sd, 50, 20))
        side_p = board.matrix_world @ V((k * 0.118, 0.012, -0.04))
        note(f"board{sd}", limb.reach(wom, f7, sd, side_p + V((k * 0.055, 0.085, -0.05)), pole=(k, 0.2, -1)))
        limb.turn_hand(wom, f7, sd, V((-k * 0.45, -0.75, 0.35)), V((-k * 0.8, 0.5, 0)))
    wom.P.pose(f_perm - 3, head=(14, 0, 4))
    wom.P.pose(f_perm + 5, head=(0, 0, 4))
    wom.P.pose(s[7][1], head=(3, 0, -4))
    sr.pop_in([stamp], f_perm + 3, None)
    far = [o for o in bpy.data.objects if o not in near and not (o.hide_render and not o.animation_data)]

    # ---- shot 8: she pulls him and the gnome out of the way of number thirteen
    f8, f_thir, f_wei = s[8][0], W("thirteen", 8), W("weighed", 8)
    B8 = YARD + V((-0.55, 0, 0))
    stand(slab, f8, B8)
    rigid.play(slab, single, 0, warp([(f_thir - 4, 0.0), (f_wei + 2, flat), (f_wei + 30, flat + 1.0)]), f_thir - 4, s[8][1], B8)
    for k in range(6):
        stand(slab, f_thir - 10 + k, B8, 7.5 * (k / 6) ** 2)
    hide_keys([slab], [(1, True), (f5, False), (s[7][0], True), (f8, False), (s[9][0], True)])
    gn, gnm = st.place_prop("garden_gnome", "Gnome", (0, 0, 0))
    P0, go8, WO = B8 + V((0.72, 0, 0)), V((0.9, 0.02, 0)), V((0.62, 0.1, 0))
    scene_start(man, f8, P0, WEST, head=(-4, 0, 0))
    scene_start(wom, f8, P0 + WO, WEST, head=(6, 0, 0))
    hug = {**man.arm("l", V((-0.04, -0.33, 1.02)), pole=(1, 0.2, -0.7)), **man.arm("r", V((0.03, -0.31, 1.16)), pole=(-1, 0.2, -0.7)),
           **man.grip("l", 30, 10), **man.grip("r", 30, 10)}
    man.P.pose(f8, **hug)
    sc.frame_set(f8)
    gn.matrix_world = Matrix.Translation(P0 + V((-0.235, 0, 0.87))) @ Matrix.Rotation(WEST + rad(8), 4, "Z") @ Matrix.Scale(0.82, 4)
    bpy.context.view_layer.update()
    mm.pin(gn, man.rig, man.p.bone("spine_03"), f8)
    hide_keys([o for o in gnm if not o.hide_render], [(1, True), (f8, False), (s[9][0], True)])
    f_a, f_b, n_st = f8 + 5, W("ones", 8) + 4, 5                                          # dragged back in five quick steps
    for i in range(n_st + 1):
        f, u = f_a + round((f_b - f_a) * i / n_st), i / n_st
        sw = 0 if i in (0, n_st) else (16 if i % 2 else -16)
        for a, p0 in ((man, P0), (wom, P0 + WO)):
            a.put(f, p0 + go8 * u, WEST, pitch=rad(-7 if 0 < i < n_st else 0))
            a.P.pose(f, upperleg_l=(-sw, 0, 0), upperleg_r=(sw, 0, 0), lowerleg_l=(max(0, sw) * 1.1, 0, 0), lowerleg_r=(max(0, -sw) * 1.1, 0, 0),
                     head=(-6 if a is man else 8, 0, 6 if i % 2 else -4))
    for f in range(f8, f_thir + 2, 3):                                                    # her hands stay on his shoulders
        for sd in "lr":
            sc.frame_set(f)
            bpy.context.view_layer.update()
            sh = man.bone_w(f"upperarm_{sd}")
            note(f"pull{sd}{f}", limb.reach(wom, f, sd, sh + V((0.15, 0, 0.075)), pole=(0, -1 if sd == "l" else 1, -1)))
            limb.turn_hand(wom, f, sd, V((-1, 0, 0.05)), V((-0.25, 0, -1)))
    limb.hold(wom, s[8][1] - 1)
    man.P.pose(f_thir, head=(10, 0, 0), **hug)
    man.P.pose(f_wei, head=(16, 0, 0), spine_02=(0, 0, 0))
    man.P.pose(f_wei + 7, head=(4, 0, 0), spine_02=(-4, 0, 0))                            # flinches at the slam
    f_joke = W("That", 8)
    man.P.pose(f_joke - 4, head=(14, 0, 0), spine_02=(-1, 0, 0))
    man.P.pose(f_joke + 8, head=(4, 0, 46), spine_02=(0, 0, 8))
    dust("SlamC", B8 + V((SLAB / 2, 0, 0.02)), f_wei + 2, 0.5, 0.25, 0.26, 30, dust_m, life=60, seed=9, gone=s[9][0])

    # ---- shot 9: she offers him the honour; nobody wants it
    f9, f_stnd, f_nob, f_who, f_first = s[9][0], W("stand", 9), W("nobody", 9), W("whoever", 9), W("first", 9)
    hw9, yw9, ym9 = KW + V((0.02, -0.02, 0)), EAST + rad(-34), EAST + rad(30)
    scene_start(wom, f9, hw9, yw9, head=(6, 0, -14), **pinch(wom, "r"))
    scene_start(man, f9, KM, ym9, head=(10, 0, 10))
    give = wom.off("r", -0.12, 0.62, -0.2, pole=(-1, 0.2, -1))
    wom.P.pose(f_who - 3, **wom.off("r", 0.05, 0.4, -0.35, pole=(-1, 0.2, -1)))
    wom.P.pose(f_who + 8, **give, head=(4, 0, -18))                                       # "you do it"
    wom.P.pose(f_first + 4, **give, head=(10, 0, -16))
    man.P.pose(f_who + 8, head=(22, 0, 8))
    man.P.pose(f_first - 4, head=(20, 0, 6), **man.hang("l"), **man.hang("r"))
    man.P.pose(f_first + 8, **man.off("l", 0.2, 0.46, 0.0, pole=(1, 0.2, -1)), **man.off("r", 0.2, 0.46, 0.0, pole=(-1, 0.2, -1)),
               head=(0, 0, -18), spine_02=(-6, 0, 0), hand_l=(-50, 0, 0), hand_r=(-50, 0, 0))                              # no thanks
    for a, home, yy in ((man, KM, ym9), (wom, hw9, yw9)):
        a.put(f_stnd + 8, home, yy)
        a.put(f_stnd + 34, home + V((-0.4, 0, 0)), yy)
    man.P.pose(f_stnd + 26, **man.hang("l"), **man.hang("r"), head=(12, 0, -10), spine_02=(0, 0, 0), hand_l=(0, 0, 0), hand_r=(0, 0, 0))
    wom.P.pose(f_stnd + 26, **wom.hang("l"), **wom.hang("r"), head=(12, 0, 12))
    sc.frame_set(f_nob - 1)
    for i, o in enumerate(run):                                                            # all standing again for the last look
        o.keyframe_insert("location", frame=f_nob - 1)
        o.keyframe_insert("rotation_quaternion", frame=f_nob - 1)
        stand(o, f_nob, spots[i])
    for k, f in enumerate(range(f_nob, total + 4, 3)):                                     # still wobbling when the video ends
        stand(tiny, f, t0, 3.6, 1 if k % 2 else -1)
    park = [o for o in bpy.data.objects if o not in before and o not in set(far) and not (o.hide_render and not o.animation_data)]
    people = set(man.p.meshes + wom.p.meshes + man.prints + wom.prints)

    if miss:
        print("[domino_chain] hands/feet short of target (m):", miss, flush=True)

    # ------------------------------------------------ each set renders only in its own shots
    g_spans = [(f_emp, f_press - 1), s[7]]
    p_spans = [(1, f_emp - 1), (f_press, s[6][1]), (s[8][0], total)]
    stb.hide_sets([([o for o in park if o not in people and not o.name.startswith("Sun_")], p_spans), (far, g_spans)], total)
    hide_keys(list(people), [(1, False), (f_emp, True), (f_press, False)])

    # ------------------------------------------------ cameras
    def face(a, off=(0, 0, 0.05)):
        return lambda f: (sc.frame_set(f), a.head_w() + V(off))[1]
    view = dm.set_view
    view(w, 1, [
        (None, "tiny", t0 + V((0.016, -0.066, 0.022)), t0 + V((-0.001, 0, 0.0042)), {"lens": 60, "end": 1.18}),
        ("twenty-ninth", "row", (0.1, -1.55, 1.42), (0.28, RUN.y, 1.04), {"lens": 40, "in_frames": 9, "end": 1.1}),
        ("Empire", "giant", G + V((7.5, -17.0, 1.5)), G + V((-2.0, 60.0, 33.0)), {"lens": 30, "in": "cut", "end": 1.12}),
        ("pressure", "man_face", (0.75, -0.35, 1.66), face(man), {"lens": 50, "in": "cut", "end": 1.1})])
    d1 = D0 + V((demo_p[1]["x"], 0, 0))
    view(w, 2, [
        (None, "pair_small", D0 + V((-0.22, -1.0, 0.3)), D0 + V((0.07, 0, 0.13)), {"lens": 55, "in": "cut", "end": 1.14}),
        ("half", "pair_big", d1 + V((0.5, -1.15, 0.36)), d1 + V((0.1, 0, 0.17)), {"end": 1.1}),
        ("bullying", "row", (1.55, -0.62, 1.38), (0.66, RUN.y, 1.0), {"lens": 42, "end": 1.1})])
    view(w, 3, [
        (None, "cotton", t0 + V((0.05, -0.2, 0.07)), t0 + V((-0.008, 0, 0.012)), {"lens": 55, "in": "cut", "end": 1.3}),
        ("cotton", "woman_face", (0.55, 0.0, 1.5), face(wom, (0.05, 0, -0.02)), {"lens": 50, "end": 1.08})])
    view(w, 4, [
        (None, "row", (0.5, -0.9, 1.5), (0.36, RUN.y, 0.96), {"in": "glide", "lens": 38, "end": 1.06}),
        ("grown", "thirteen", (1.95, -0.55, 1.5), land + V((-0.22, 0, 0.16)), {"lens": 40, "end": 1.08}),
        ("Cotton", "woman", (0.75, -0.15, 1.5), face(wom, (0, 0, -0.2)), {"lens": 42, "end": 1.12})])
    view(w, 5, [
        (None, "lift", B5 + V((-0.75, -3.1, 1.15)), B5 + V((0.5, 0, 0.78)), {"lens": 42, "in": "cut", "end": 1.1}),
        ("stores", "thirteen", B5 + V((-1.5, -2.5, 0.95)), B5 + V((-0.05, 0, 0.55)), {"lens": 42, "end": 1.04}),
        ("basically", "man_face", B5 + V((-0.75, -1.5, 1.62)), face(man, (0, 0, 0)), {"lens": 50, "end": 1.14})])
    bc = B6 + V((0.12, 0, 0.45))
    view(w, 6, [
        (None, "bonk", B6 + V((-0.95, -1.75, 0.62)), B6 + V((0.08, 0, 0.36)), {"lens": 45, "in": "cut", "end": 1.12}),
        ("stands", "couple", bc + V((0.15, -3.1, 1.0)), bc + V((0.02, 0.4, 0.42)), {"lens": 42, "end": 1.1}),
        ("perfect", "bonk", bc + V((0.6, -2.4, 0.4)), bc + V((0.02, 0, 0.1)), {"lens": 45, "end": 1.12})])
    view(w, 7, [
        (None, "twenty", G + V((6.0, -21.0, 1.6)), G + V((4.2, y20, 6.4)), {"lens": 28, "in": "cut", "end": 1.1}),
        ("twenty-nine", "giant", G + V((9.0, -19.0, 1.6)), G + V((-4.0, 70.0, 44.0)), {"lens": 28, "in_frames": 10, "end": 1.1}),
        ("permit", "woman", WF + V((0.35, -1.75, 1.42)), WF + V((0.02, 0, 1.42)), {"lens": 42, "in": "cut", "end": 1.1})])
    mid8 = P0 + go8 / 2
    view(w, 8, [
        (None, "couple", mid8 + V((-0.9, -3.5, 1.25)), mid8 + V((0.02, 0, 0.92)), {"lens": 40, "in": "cut", "end": 1.06}),
        ("thirteen", "thirteen", B8 + V((-0.35, -3.0, 0.85)), B8 + V((0.72, 0, 0.6)), {"lens": 40, "end": 1.08}),
        ("That", "man_face", P0 + go8 + V((-0.85, -1.35, 1.6)), face(man, (0, 0, -0.1)), {"lens": 48, "end": 1.1})])
    view(w, 9, [
        (None, "couple", (1.35, -0.75, 1.62), (-0.42, 1.24, 1.3), {"lens": 40, "in": "cut", "end": 1.08}),
        ("stand", "row", (1.9, -0.75, 1.75), (0.45, RUN.y, 0.95), {"lens": 36, "end": 1.06}),
        ("nobody", "tiny", t0 + V((-0.035, -0.1, 0.045)), t0 + V((0.006, 0, 0.005)), {"lens": 50, "in": "cut", "end": 1.5})])
