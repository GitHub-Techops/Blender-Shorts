"""'How Stitches Actually Heal You' (stitches): single set, one camera path (lib/world.py).

A clinic exam room (DotBow's "Medical Examination Room", CC BY) with the roster cast (tools/cast.py: Manuel holds up his
cut forearm, Carla, in her blazer, stitches it), and a light-blue cutaway stage (MACRO): a block of skin about thirty
times life size, cut in two. The halves slide together (crack, not a canyon), skin cells in hard hats crawl over the
top, magenta fibroblasts spin collagen strands across the gap, a buried violet stitch gets nibbled away, and a
strength bar stops at 80 %. Each shot renders only its own set (soda_tab.hide_sets).
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from lib import anim, common, people, stage, xray
from shots import falling_elevator as fe
from shots import gas_pump as gp
from shots import mosquito_magnet as mm
from shots import saw_stop as st
from shots import sneeze
from shots import soda_tab as stb
from shots import stuck_ring as sr
from shots import tornado as tn
from shots import yawn as yw

principled, box, ball, cyl, empty, keep = st.principled, st.box, st.ball, st.cyl, st.empty, st.keep
key, show = tn.key, tn.show
smooth, write_keys, flow = gp.smooth, gp.write_keys, gp.flow

ROOM_S = 0.0145                                   # DotBow room units -> metres (2.75 m ceiling)
ROOM_AT = Vector((9 * ROOM_S, 0.0, 270 * ROOM_S))
MAN_AT = Vector((-1.0, 0.3, 0.0))                # faces -Y (the camera side), cut left forearm held up in front
WOMAN_AT = Vector((-0.48, 0.14, 0.0))
WOMAN_ROT = -80.0                                 # turned toward his forearm
MACRO = Vector((40.0, -40.0, 5.0))
BW, BD = 3.0, 1.6                                 # skin block width (x, across the cut) and depth (y)
EPI, DER, FAT = 0.12, 0.55, 0.42                  # layer thicknesses
GAP_OPEN, GAP_SHUT = 0.34, 0.012                  # half-gap of the cut
BLUE_THREAD = (0.05, 0.18, 0.75)
CELL_BLUE = (0.35, 0.75, 1.0)
FIBRO = (1.0, 0.15, 0.7)
COLLAGEN = (1.0, 0.55, 0.75)
YELLOW = (1.0, 0.82, 0.05)
VIOLET = (0.55, 0.25, 1.0)


def hide_keys(objs, keys):
    sneeze.hide_keys(objs, keys)


def visible(objs, spans, total):
    """Visible only inside the (f0, f1) spans."""
    keys = [(1, True)]
    for a, b in spans:
        keys += [(max(1, a), False), (b, True)]
    keys.sort()
    hide_keys(objs, keys)


# ================================================================ the room
def build_room(sc):
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.8)
    # camera rays see the cutaway's light blue (whips between the room and the stage pass through it, not a field)
    nt = sc.world.node_tree
    outn = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    src = outn.inputs["Surface"].links[0].from_socket
    lp = nt.nodes.new("ShaderNodeLightPath")
    blue = nt.nodes.new("ShaderNodeBackground")
    blue.inputs["Color"].default_value = (0.3, 0.55, 1.0, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(src, mix.inputs[1])
    nt.links.new(blue.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], outn.inputs["Surface"])
    root, meshes = st.import_any(("models", "exam_room", "scene.glb"), "ExamRoom")
    root.scale = (ROOM_S,) * 3
    root.location = tuple(ROOM_AT)
    bpy.context.view_layer.update()
    # the front (-Y) wall is cut away: the cameras stand where it was (a film set's missing fourth wall)
    import bmesh
    for m in meshes:
        if not any(k in m.name for k in ("Walls", "Detail")):
            continue
        mw = m.matrix_world
        bm = bmesh.new()
        bm.from_mesh(m.data)
        gone = [f for f in bm.faces if all((mw @ v.co).y < -1.25 for v in f.verts)]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(m.data)
        bm.free()
    mn, mx = yw.bounds(meshes)
    print(f"[stitches] room {tuple(round(v, 2) for v in mn)} - {tuple(round(v, 2) for v in mx)}", flush=True)
    # ceiling panel + window light + a soft key on the faces
    common.add_area_light((0.0, 0.0, mx.z - 0.05), (0.0, 0.0, 0.0), power=260, size=1.6, color=(1.0, 0.97, 0.92),
                          name="CeilingPanel")
    common.add_area_light((mx.x - 0.3, 0.0, 1.6), (0.0, 0.1, 1.2), power=180, size=1.6, color=(1.0, 0.96, 0.9),
                          name="WindowLight")
    common.add_area_light((-0.6, -1.0, 1.9), (0.1, 0.15, 1.4), power=90, size=1.2, color=(1.0, 0.95, 0.9),
                          name="FaceKey")
    return mn, mx


# ================================================================ the cutaway skin block
def skin_mats():
    epi = principled("Epidermis", (0.86, 0.6, 0.5), rough=0.5)
    b = epi.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.25
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    nt = epi.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 18.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    der = principled("Dermis", (0.85, 0.42, 0.42), rough=0.6)
    der.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.2
    fat = principled("Fat", (0.98, 0.84, 0.45), rough=0.45)
    fat.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.2
    return epi, der, fat


def build_half(name, side, mats):
    """One half of the cut skin block, its cut wall at x = 0 (moved by its root), outer edge at side * BW/2."""
    epi, der, fat = mats
    root = empty(name, MACRO)
    x0, x1 = (0.0, BW / 2) if side > 0 else (-BW / 2, 0.0)
    parts = []
    z = MACRO.z
    for nm, th, m in (("Epi", EPI, epi), ("Der", DER, der), ("Fat", FAT, fat)):
        o = box(f"{name}.{nm}", (MACRO.x + x0, MACRO.y - BD / 2, z - th), (MACRO.x + x1, MACRO.y + BD / 2, z), m,
                bevel=0.025 if nm == "Epi" else 0.012)
        parts.append(o)
        z -= th
    for o in parts:
        keep(o, root)
    # a vessel running through the dermis, cut at the wall
    vmat = principled(f"{name}Vessel", (0.75, 0.05, 0.08), rough=0.3, emit=0.3)
    xs = [x0 + 0.05, (x0 + x1) / 2, x1 - 0.05] if side > 0 else [x0 + 0.05, (x0 + x1) / 2, x1 - 0.05]
    pts = [Vector((MACRO.x + x, MACRO.y - BD / 2 - 0.005 + 0.25, MACRO.z - EPI - 0.3 - 0.04 * i)) for i, x in enumerate(xs)]
    keep(sr.tube(f"{name}.Vessel", pts, 0.05, vmat), root)
    return root


def loop_curve(name, pts, radius, mat, hooks):
    """POLY curve through pts; each point follows the empty hooks[i] (or stays put if None)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 4, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(mat)
    bpy.context.view_layer.update()
    for e in {h for h in hooks if h is not None}:
        idx = [i for i, h in enumerate(hooks) if h is e]
        hk = o.modifiers.new(f"Hook.{e.name}", "HOOK")
        hk.object = e
        hk.vertex_indices_set(idx)
        hk.matrix_inverse = e.matrix_world.inverted()
    return o


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1: w.word(word, occ, shot=shot)       # noqa: E731
    roster = w.script.get("roster", {"male": "manuel", "female": "carla"})

    before = set(bpy.data.objects)
    rmn, rmx = build_room(sc)

    # ------------------------------------------------ people
    man = mm.place_person(roster["male"], MAN_AT, 0.0, height=1.78)
    woman = mm.place_person(roster["female"], WOMAN_AT, 0.0, height=1.68)
    rig, wrig = man.rig, woman.rig
    gp.chest_print(man, "@WhyInsideFilms")
    pm, pw = people.Poser(man), people.Poser(woman)
    after = people.Poser.after
    dl, dr = pm.solve_down("l"), pm.solve_down("r")
    # his left forearm held up in front of him, across his body (mosquito_magnet's bitten-arm pose)
    q_up = Euler((math.radians(-30), 0, 0)).to_quaternion() @ Euler([math.radians(v) for v in dl]).to_quaternion()
    up_l = tuple(math.degrees(v) for v in q_up.to_euler())     # hang, THEN lift forward (world X)
    fore_l = after(up_l, (-62, 0, -42))
    rest_r = after(dr, (-12, 0, 0))

    def stand(f, head=(22, 0, 8), spine=(4, 0, 0), right=None, right_fore=None, left=None, left_fore=None, **kw):
        pm.pose(f, upperarm_l=left or up_l, lowerarm_l=left_fore or fore_l, upperarm_r=right or dr,
                lowerarm_r=right_fore or rest_r, head=head, spine_02=spine, **kw)

    stand(1)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    fl, hl = man.bone("lowerarm_l"), man.bone("hand_l")
    a_el, a_wr = rig.matrix_world @ fl.head, rig.matrix_world @ hl.head
    axis = (a_wr - a_el).normalized()
    mid = a_el.lerp(a_wr, 0.55)
    # the cut: on the forearm's surface that faces the camera and up
    view = Vector((-0.15, -1.0, 0.8)).normalized()
    dg = bpy.context.evaluated_depsgraph_get()
    hit, wpt, wn, *_ = sc.ray_cast(dg, mid + view * 0.3, -view)
    if not hit:
        wpt, wn = mid + view * 0.04, view
    wn = Vector(wn).normalized()
    side = axis.cross(wn).normalized()
    print(f"[stitches] cut at {tuple(round(v, 3) for v in wpt)}, normal {tuple(round(v, 2) for v in wn)}", flush=True)
    arm_fr = yw.bone_frame(rig, fl.name, "ForearmFrame")

    def on_arm(objs):
        for o in objs:
            yw.parent_keep(o, arm_fr)

    # wound line (fresh until shot 9, then a faint scar)
    L = 0.06
    cut_pts = [wpt - axis * L / 2 + wn * 0.0008, wpt + wn * 0.0008, wpt + axis * L / 2 + wn * 0.0008]
    wound = sr.tube("Wound", cut_pts, 0.0016, principled("WoundMat", (0.42, 0.05, 0.07), rough=0.45))
    scar = sr.tube("Scar", cut_pts, 0.0011, principled("ScarMat", (0.74, 0.42, 0.4), rough=0.55))
    on_arm([wound, scar])
    f9 = s[9][0]
    f_out = W("out", 9)
    hide_keys([wound], [(1, False), (f9, True)])
    hide_keys([scar], [(1, True), (f9, False)])
    # the stitches: four blue loops across the cut, tied off, each with two short tails
    thread_m = principled("Nylon", BLUE_THREAD, rough=0.3, coat=0.4)
    loops = []
    for i, a in enumerate((-0.4, -0.13, 0.14, 0.41)):
        c = wpt + axis * a * L
        pts = [c - side * 0.007, c - side * 0.004 + wn * 0.0025, c + wn * 0.0032, c + side * 0.004 + wn * 0.0025,
               c + side * 0.007]
        lp = sr.tube(f"Stitch{i}", pts, 0.001, thread_m)
        knot = ball(f"Knot{i}", 0.0016, c - side * 0.004 + wn * 0.003, thread_m, seg=10)
        tails = [sr.tube(f"Tail{i}{k}", [c - side * 0.004 + wn * 0.003,
                                         c - side * (0.008 + 0.002 * k) + axis * (0.004 * (1 if k else -1)) + wn * 0.005],
                         0.0005, thread_m) for k in (0, 1)]
        loops.append([lp, knot] + tails)
        on_arm([lp, knot] + tails)
    # stitches appear one by one in shots 1-2 (the last one is being tied at frame 1), and are snipped out in shot 9
    f_tie = [-30, -12, 4, W("shut", 2) - 4]
    for i, grp in enumerate(loops):
        f_cut = f_out - 6 + i * 4
        hide_keys(grp, [(1, f_tie[i] > 1), (max(1, f_tie[i]), False), (f_cut, True)])

    # ------------------------------------------------ Carla: holds his wrist, stitches with the right hand
    def char_pt(p, at, yaw_deg, home):
        v = Matrix.Rotation(math.radians(-yaw_deg), 3, "Z") @ (Vector(p) - Vector((at.x, at.y, 0)))
        return Vector((home.x, home.y, 0)) + v

    def fine_reach(P_, side_, target, step=2.5, span=4):
        best = P_.solve_reach(side_, target)
        bd = None
        for i in range(-span, span + 1):
            for k in range(-span, span + 1):
                for j in (-2, 0, 2):
                    d_ = (best[0] + i * step, best[1] + j * step * 2, best[2] + k * step)
                    P_._set(f"upperarm_{side_}", d_)
                    dist = (P_._tip(side_) - Vector(target)).length
                    if bd is None or dist < bd[0]:
                        bd = (dist, d_)
        P_._set(f"upperarm_{side_}", (0, 0, 0))
        print(f"[stitches] reach {side_}: hand {bd[0] * 100:.1f} cm from target", flush=True)
        return bd[1]

    W_ = lambda p: char_pt(p, WOMAN_AT, WOMAN_ROT, WOMAN_AT)          # noqa: E731
    needle_at = wpt + wn * 0.08 + Vector((0.03, 0.11, 0.0))      # behind the arm (camera side is -Y)
    hold = fine_reach(pw, "l", W_(a_wr + Vector((0.02, 0.07, -0.04))))
    sew_lo = fine_reach(pw, "r", W_(needle_at))
    sew_hi = fine_reach(pw, "r", W_(needle_at + Vector((0.05, 0.04, 0.16))))
    wdl, wdr = pw.solve_down("l"), pw.solve_down("r")
    wrest_l, wrest_r = after(wdl, (-10, 0, 0)), after(wdr, (-10, 0, 0))

    def wpose(f, head=(26, 0, 0), spine=(8, 0, 0), right=None, right_fore=(0, 0, 0), left=None, left_fore=(0, 0, 0)):
        pw.pose(f, upperarm_l=left or hold, lowerarm_l=left_fore, upperarm_r=right or sew_lo, lowerarm_r=right_fore,
                head=head, spine_02=spine)

    # shot 1-2: three pulls of the thread, the last on "shut"
    f_shut = W("shut", 2)
    pulls = [1, 18, s[2][0] + 6, f_shut - 8]
    for i, f in enumerate(pulls):
        wpose(f, right=sew_lo)
        wpose(f + 6, right=sew_hi)
    wpose(f_shut + 2, right=sew_hi, head=(18, 0, -8))
    wpose(f_shut + 10, right=wdr, right_fore=wrest_r, left=wdl, left_fore=wrest_l, head=(12, 0, -10), spine=(2, 0, 0))
    # shot 9 (a week later): snipping the stitches out
    wpose(f9 - 4, right=sew_lo, head=(26, 0, 0))
    for k in range(4):
        wpose(f_out - 8 + k * 4, right=sew_lo if k % 2 == 0 else sew_hi)
    wpose(s[9][1] - 2, right=wdr, right_fore=wrest_r, left=wdl, left_fore=wrest_l, head=(10, 0, -6), spine=(2, 0, 0))
    # shot 12 (serious): presses a folded gauze on the forearm with her right hand
    press = fine_reach(pw, "r", W_(wpt + wn * 0.03))
    f12 = s[12][0]
    wpose(f12 - 2, right=wdr, right_fore=wrest_r, left=wdl, left_fore=wrest_l, head=(10, 0, 0))
    wpose(f12 + 6, right=press, head=(24, 0, 0), spine=(8, 0, 0))
    wpose(s[12][1] - 6, right=press, head=(24, 0, 0), spine=(8, 0, 0))
    wpose(s[12][1] + 4, right=wdr, right_fore=wrest_r, left=wdl, left_fore=wrest_l, head=(8, 0, 0), spine=(0, 0, 0))
    # shot 15: leans in to look at his "stitches", unimpressed head shake
    f15 = s[15][0]
    f_taking = W("taking", 15)
    pw.pose(f15 + 6, head=(20, 0, 0), spine_02=(12, 0, 0))
    for i, f in enumerate(range(f_taking - 4, f_taking + 26, 7)):
        pw.pose(f, head=(14, 0, 12 if i % 2 else -12), spine_02=(6, 0, 0))
    pw.pose(total, head=(10, 0, 0), spine_02=(2, 0, 0))
    woman.root.rotation_euler = (0, 0, math.radians(WOMAN_ROT))
    bpy.context.view_layer.update()

    # ------------------------------------------------ Manuel's performance
    # shots 1-2: wincing (head turned away, shoulders up), relaxes after "shut"
    stand(1, head=(10, 0, -30), spine=(2, 0, 0))
    stand(16, head=(14, 0, -24), spine=(2, 0, 0))
    stand(f_shut - 2, head=(16, 0, -28), spine=(2, 0, 0))
    stand(f_shut + 4, head=(-4, 0, -34), spine=(-4, 0, 0))                 # the knot: flinch
    stand(f_shut + 14, head=(28, 0, 4), spine=(4, 0, 0))
    # shot 9: watches the snips; shot 10: face/legs labels, he marches on the spot (legs bending)
    stand(f9, head=(30, 0, 6))
    f10 = s[10][0]
    f_legs = W("Legs", 10)
    stand(f10 + 4, head=(6, 0, 0))
    for i, f in enumerate(range(f_legs - 2, s[10][1] - 4, 9)):
        lift = i % 2 == 0
        stand(f, head=(4, 0, 0), upperleg_l=(-38, 0, 0) if lift else (0, 0, 0),
              lowerleg_l=(50, 0, 0) if lift else (0, 0, 0),
              upperleg_r=(0, 0, 0) if lift else (-38, 0, 0), lowerleg_r=(0, 0, 0) if lift else (50, 0, 0))
    stand(s[10][1] - 2, head=(8, 0, 0), upperleg_l=(0, 0, 0), lowerleg_l=(0, 0, 0), upperleg_r=(0, 0, 0),
          lowerleg_r=(0, 0, 0))
    # shot 12: looks at the gauze; shot 14: pats the scar fondly with his right hand
    stand(f12 + 4, head=(30, 0, 4))
    f14 = s[14][0]
    # (his right hand cannot reach across to the scar: he admires it instead, head tilting side to side)
    for i, f in enumerate(range(f14 + 2, s[14][1], 8)):
        stand(f, head=(30, (8 if i % 2 else -8), 2))
    # shot 15: shows it off, chin up, turned to her
    stand(f15 + 2, head=(8, 0, 4))
    stand(f15 + 10, head=(-6, 0, 22), spine=(-3, 0, 0))
    stand(f_taking + 4, head=(-2, 0, 18), spine=(-2, 0, 0))
    stand(total, head=(4, 0, 14))

    # ------------------------------------------------ needle and thread (pinned to her right hand)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    hr = woman.bone("hand_r")
    hand_w = wrig.matrix_world @ hr.tail
    steel = principled("Steel", (0.82, 0.83, 0.85), metal=1.0, rough=0.18)
    arc = [hand_w + Vector((0.012 * math.cos(t), 0.0, -0.012 * math.sin(t))) + Vector((0.0, 0.0, -0.015))
           for t in [math.pi * k / 8 for k in range(9)]]
    needle = sr.tube("Needle", arc, 0.00045, steel)
    holder = sr.tube("NeedleHolder", [hand_w + Vector((0, 0, 0.01)), hand_w + Vector((0.0, 0.0, -0.012))], 0.0018,
                     principled("Holder", (0.75, 0.76, 0.78), metal=1.0, rough=0.25))
    mm.pin(needle, wrig, hr, 1)
    mm.pin(holder, wrig, hr, 1)
    eye = empty("NeedleEye", arc[0])
    mm.pin(eye, wrig, hr, 1)
    knot_pt = wpt + axis * 0.14 * L + wn * 0.003
    thread = loop_curve("Thread", [knot_pt, knot_pt.lerp(arc[0], 0.5) + Vector((0, 0, 0.01)), arc[0]], 0.00045, thread_m,
                        [None, None, eye])
    show([needle, holder, thread], 1, f_shut + 6)
    show([needle, holder], f_out - 10, f_out + 12)

    # ------------------------------------------------ shot 10: healing-time labels (face / legs)
    head_w = rig.matrix_world @ man.bone("head").head
    knee_w = rig.matrix_world @ man.bone("lowerleg_l").head
    f_face = W("Face", 10)
    lab_face = fe.text_box("LabFace", "FACE: 3-5 DAYS", head_w + Vector((-0.42, -0.25, 0.1)), 0.08, (0.05, 0.08, 0.25),
                           principled("LabFacePlate", YELLOW, rough=0.5, emit=0.5))
    lab_legs = fe.text_box("LabLegs", "LEGS: 10-14 DAYS", knee_w + Vector((-0.5, -0.3, 0.1)), 0.08, (1, 1, 1),
                           principled("LabLegsPlate", (0.1, 0.35, 0.95), rough=0.5, emit=0.5))
    sr.pop_in(lab_face, f_face, s[10][1] + 2)
    sr.pop_in(lab_legs, f_legs, s[10][1] + 2)
    # shot 12: gauze pad + a 5 cm ruler beside the forearm
    gauze = box("Gauze", (-0.035, -0.025, -0.004), (0.035, 0.025, 0.004), principled("Gauze", (0.97, 0.97, 0.95), rough=0.9),
                bevel=0.003)
    sc.frame_set(f12 + 8)
    bpy.context.view_layer.update()
    gauze.location = hand_w * 0 + (wrig.matrix_world @ hr.tail) + Vector((0, 0, -0.02))
    mm.pin(gauze, wrig, hr, f12 + 8)
    show([gauze], f12 + 4, s[12][1] - 4)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    ruler_m = principled("Ruler", YELLOW, rough=0.5, emit=0.3)
    r0 = wpt + wn * 0.02 - side * 0.035 - axis * 0.025
    ruler = [sr.tube("Ruler", [r0, r0 + axis * 0.05], 0.0018, ruler_m)]
    for k in range(6):
        p = r0 + axis * 0.01 * k
        ruler.append(sr.tube(f"RulerTick{k}", [p, p - side * (0.006 if k % 5 else 0.01)], 0.0007, ruler_m))
    ruler_lab = sr.label("RulerLab", "5 cm", r0 + axis * 0.025 - side * 0.02 + wn * 0.005, size=0.014,
                         color=(0.05, 0.05, 0.1), strength=0.4)
    f_five = W("five", 12)
    for o in ruler + [ruler_lab]:
        yw.parent_keep(o, arm_fr)
    sr.pop_in(ruler + [ruler_lab], f_five, s[12][1])
    # shot 15: x-ray flash under the scar, his cells waving
    cell_m = xray.glow("ArmCell", CELL_BLUE, strength=3.0, alpha=0.9)
    fib_m = xray.glow("ArmFibro", FIBRO, strength=3.0, alpha=0.9)
    f_cells = W("work", 15)
    arm_cells = []
    rnd = random.Random(4)
    for i in range(7):
        p = wpt + axis * rnd.uniform(-0.5, 0.5) * L + side * rnd.uniform(-0.01, 0.01) + wn * 0.002
        o = ball(f"ArmCell{i}", 0.003, p, cell_m if i % 2 else fib_m, seg=10)
        arm_cells.append(o)
    on_arm(arm_cells)
    sr.pop_in(arm_cells, f_cells - 4, total + 1)
    for i, o in enumerate(arm_cells):
        anim.keys(o, "scale", [(f_cells + 4 + i * 2, (1, 1, 1)), (f_cells + 8 + i * 2, (1.5, 1.5, 1.5)),
                               (f_cells + 12 + i * 2, (1, 1, 1)), (f_cells + 16 + i * 2, (1.4, 1.4, 1.4))])

    room = [o for o in bpy.data.objects if o not in before]

    # ================================================ MACRO: the cut skin block
    before = set(bpy.data.objects)
    stage.cyclorama(width=40, depth=12, height=20, color=(0.16, 0.45, 0.95), name="MacroBack")
    bpy.data.objects["MacroBack"].location = MACRO + Vector((0, 3.0, -1.6))
    common.add_area_light(tuple(MACRO + Vector((-2.2, -3.0, 2.6))), tuple(MACRO), power=420, size=2.5,
                          color=(1.0, 0.95, 0.88), name="MacroKey")
    common.add_area_light(tuple(MACRO + Vector((2.6, -2.4, 1.0))), tuple(MACRO), power=160, size=3.0,
                          color=(0.82, 0.9, 1.0), name="MacroFill")
    common.add_area_light(tuple(MACRO + Vector((0.5, 2.2, 2.4))), tuple(MACRO), power=220, size=2.0, name="MacroRim")
    mats = skin_mats()
    LH, RH = build_half("SkinL", -1, mats), build_half("SkinR", 1, mats)
    f3, f4, f5, f6, f7, f8 = (s[n][0] for n in (3, 4, 5, 6, 7, 8))
    f_tog = W("together", 4)

    def half_x(f, sgn):
        if f < f_tog - 2:
            g = GAP_OPEN
        else:
            g = GAP_OPEN + (GAP_SHUT - GAP_OPEN) * smooth((f - f_tog + 2) / 22)
        return MACRO + Vector((sgn * g, 0, 0))

    for e, sgn in ((LH, -1), (RH, 1)):
        anim.keys(e, "location", [(1, tuple(half_x(1, sgn))), (f_tog - 2, tuple(half_x(f_tog - 2, sgn))),
                                  (f_tog + 20, tuple(half_x(f_tog + 20, sgn)))])
    # the stitch loops (blue, life thread x30): in through the top of one half, under the gap, out of the other
    big_thread = principled("BigNylon", BLUE_THREAD, rough=0.3, coat=0.5)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    big_loops = []
    for i, y in enumerate((-0.48, 0.0, 0.48)):
        yy = MACRO.y + y
        zt = MACRO.z
        lx = LH.matrix_world.translation.x
        rx = RH.matrix_world.translation.x
        pts = [Vector((lx - 0.55, yy, zt + 0.02)), Vector((lx - 0.5, yy, zt - 0.25)), Vector((lx - 0.2, yy, zt - 0.42)),
               Vector((rx + 0.2, yy, zt - 0.42)), Vector((rx + 0.5, yy, zt - 0.25)), Vector((rx + 0.55, yy, zt + 0.02)),
               Vector((rx + 0.3, yy, zt + 0.1)), Vector((lx - 0.3, yy, zt + 0.1)), Vector((lx - 0.55, yy, zt + 0.02))]
        hooks = [LH, LH, LH, RH, RH, RH, RH, LH, LH]
        big_loops.append(loop_curve(f"BigStitch{i}", pts, 0.035, big_thread, hooks))
        kn = ball(f"BigKnot{i}", 0.07, pts[7] + Vector((0.08, 0, 0.0)), big_thread, seg=16)
        keep(kn, LH)
        big_loops.append(kn)
    # labels: CANYON over the open gap, CRACK when it shuts
    lab_can = fe.text_box("LabCanyon", "CANYON", MACRO + Vector((0, -BD / 2 - 0.1, 0.75)), 0.16, (1, 1, 1),
                          principled("CanyonPlate", (0.85, 0.12, 0.1), rough=0.5, emit=0.5))
    lab_crack = fe.text_box("LabCrack", "CRACK", MACRO + Vector((0, -BD / 2 - 0.1, 0.75)), 0.16, (0.05, 0.08, 0.25),
                            principled("CrackPlate", YELLOW, rough=0.5, emit=0.5))
    f_crack, f_canyon = W("crack", 4), W("canyon", 4)
    sr.pop_in(lab_crack, f_crack, f_canyon - 2)
    sr.pop_in(lab_can, f_canyon, s[4][1] + 2)
    # a worried cell on the left edge peering into the canyon
    cell_m2 = xray.glow("EdgeCell", CELL_BLUE, strength=2.2, alpha=0.95)
    eye_m = principled("CellEye", (0.02, 0.02, 0.03), rough=0.3)
    peek = ball("PeekCell", 0.09, MACRO + Vector((-GAP_OPEN - 0.12, -0.5, 0.07)), cell_m2, seg=20)
    peek.scale = (1.0, 1.0, 0.7)
    for k in (-1, 1):
        e_ = ball(f"PeekEye{k}", 0.018, MACRO + Vector((-GAP_OPEN - 0.07, -0.5 - 0.06 + k * 0.035, 0.12)), eye_m, seg=10)
        keep(e_, peek)
        show([e_], f4 - 4, f5 + 2)
    keep(peek, LH)
    sr.pop_in([peek], f4 - 4, f5 + 2)

    # shots 5-6: skin cells crawl over the top from both sides and meet; the two leaders wear hard hats
    f_day = W("day", 5)
    crawl = []
    rnd = random.Random(8)
    for i in range(14):
        sgn = -1 if i % 2 == 0 else 1
        y = MACRO.y + rnd.uniform(-0.6, 0.6)
        start = Vector((MACRO.x + sgn * rnd.uniform(0.55, 1.2), y, MACRO.z + 0.035))
        end = Vector((MACRO.x + sgn * rnd.uniform(0.04, 0.3), y, MACRO.z + 0.035))
        o = ball(f"SkinCell{i}", 0.075, start, cell_m2, seg=16)
        o.scale = (1.3, 1.0, 0.45)
        anim.keys(o, "location", [(f5 - 2, tuple(start)), (s[6][1] - 10, tuple(end))])
        crawl.append(o)
    hat_m = principled("HardHat", YELLOW, rough=0.35, emit=0.2)
    hats = []
    for i, sgn in enumerate((-1, 1)):
        y = MACRO.y - 0.45
        start = Vector((MACRO.x + sgn * 1.0, y, MACRO.z + 0.05))
        end = Vector((MACRO.x + sgn * 0.09, y, MACRO.z + 0.05))
        c = ball(f"CrewCell{i}", 0.09, start, cell_m2, seg=20)
        c.scale = (1.25, 1.0, 0.55)
        dome = ball(f"Hat{i}", 0.06, start + Vector((0, 0, 0.05)), hat_m, seg=16)
        dome.scale = (1, 1, 0.7)
        brim = cyl(f"HatBrim{i}", 0.085, 0.008, start + Vector((0, 0, 0.045)), (0, 0, 1), hat_m, verts=24)
        for o in (dome, brim):
            keep(o, c)
            crawl.append(o)
        f_road = W("road", 6)
        anim.keys(c, "location", [(f5 - 2, tuple(start)), (f_road, tuple(start.lerp(end, 0.7))), (s[6][1] - 14, tuple(end))])
        hats.append(c)
    dc1 = fe.text_box("Day1", "DAY 1", MACRO + Vector((-1.1, -BD / 2 - 0.05, 0.55)), 0.12, (1, 1, 1),
                      principled("DayPlate", (0.1, 0.35, 0.95), rough=0.5, emit=0.5))
    dc2 = fe.text_box("Day2", "DAY 2", MACRO + Vector((-1.1, -BD / 2 - 0.05, 0.55)), 0.12, (1, 1, 1),
                      principled("DayPlate2", (0.1, 0.35, 0.95), rough=0.5, emit=0.5))
    f_two = W("two", 5)
    sr.pop_in(dc1, f_day, f_two)
    sr.pop_in(dc2, f_two, s[6][1])
    # a smooth new top layer grows over the seam as they meet
    seal = box("Seal", (-0.32, -BD / 2, 0.0), (0.32, BD / 2, 0.03), xray.glow("SealGlow", CELL_BLUE, strength=1.0, alpha=0.55),
               bevel=0.012)
    seal.location = MACRO + Vector((0, 0, -0.012))
    anim.keys(seal, "scale", [(s[6][1] - 16, (0.05, 1, 1)), (s[6][1] - 4, (1, 1, 1))])
    show([seal], s[6][1] - 16, s[8][1] + 2)
    show(crawl + hats, f5 - 4, s[6][1] + 2)

    # shots 7-8: fibroblasts spin collagen strands across the gap (seen on the cut face, -Y)
    fib_m2 = xray.glow("Fibroblast", FIBRO, strength=2.5, alpha=0.95)
    col_m = xray.glow("Collagen", COLLAGEN, strength=2.0, alpha=0.9)
    f_fib = W("fibroblasts", 7)
    strands = []
    rnd = random.Random(11)
    fy = MACRO.y - BD / 2 - 0.02
    for i in range(16):
        z = MACRO.z - EPI - 0.06 - rnd.uniform(0, DER - 0.12)
        y = fy + rnd.uniform(0.0, 0.08)
        a = Vector((MACRO.x - rnd.uniform(0.35, 0.65), y, z))
        b = Vector((MACRO.x + rnd.uniform(0.35, 0.65), y, z + rnd.uniform(-0.08, 0.08)))
        mid_ = a.lerp(b, 0.5) + Vector((0, 0, rnd.uniform(-0.05, 0.05)))
        cu = sr.tube(f"Strand{i}", [a, mid_, b], 0.012, col_m)
        cu.data.bevel_factor_end = 0.0
        f0 = f_fib + 2 + i * 3
        cu.data.bevel_factor_end = 0.0
        cu.data.keyframe_insert("bevel_factor_end", frame=f0)
        cu.data.bevel_factor_end = 1.0
        cu.data.keyframe_insert("bevel_factor_end", frame=f0 + 14)
        strands.append(cu)
    fibs = []
    for i in range(5):
        z = MACRO.z - EPI - 0.12 - i * 0.09
        p0 = Vector((MACRO.x - 0.55 + (i % 2) * 1.1, fy - 0.02, z))
        o = ball(f"Fibro{i}", 0.06, p0, fib_m2, seg=16)
        o.scale = (2.2, 0.8, 0.8)
        o.rotation_euler = (0, math.radians(rnd.uniform(-20, 20)), 0)
        frames = list(range(f7 - 4, s[8][1] + 2))
        locs = [p0 + Vector((math.sin((f - f7) * 0.18 + i) * 0.35 * (1 if i % 2 == 0 else -1), 0, 0)) for f in frames]
        write_keys(o, "location", frames, locs)
        fibs.append(o)
    show(fibs, f7 - 4, s[8][1] + 2)
    hide_keys(big_loops, [(1, False), (s[8][1] + 2, True)])
    hide_keys(strands, [(1, True), (f7 - 4, False), (s[8][1] + 2, True), (s[11][0] - 8, False), (s[13][1] + 2, True)])
    # shot 8: arrows on the strands, the blue thread dims (just holding)
    arr_m = xray.glow("Arrow", YELLOW, strength=3.5, alpha=0.95)
    f_sew = W("sewing", 8)
    arrows = []
    for k, (a, b) in enumerate(((Vector((-0.55, -BD / 2 - 0.15, -0.15)), Vector((-0.1, -BD / 2 - 0.15, -0.28))),
                                (Vector((0.55, -BD / 2 - 0.15, -0.45)), Vector((0.1, -BD / 2 - 0.15, -0.32))))):
        objs = sr.straight_arrow(f"SewArrow{k}", MACRO + a, MACRO + b, arr_m, thick=0.03)
        sr.pop_in(objs, f8 + k * 3, s[8][1] + 2)
        arrows += objs
    lab_body = fe.text_box("LabBody", "YOUR BODY SEWS", MACRO + Vector((0, -BD / 2 - 0.2, -1.25)), 0.11, (1, 1, 1),
                           principled("BodyPlate", FIBRO, rough=0.5, emit=0.5))
    sr.pop_in(lab_body, f_sew - 4, s[8][1] + 2)

    # shot 11: a buried dissolvable stitch (violet) nibbled to nothing by small cells
    f11 = s[11][0]
    f_eat = W("eating", 11)
    vio_m = principled("Dissolve", VIOLET, rough=0.35, emit=0.4)
    bz = MACRO.z - EPI - 0.3
    pieces = []
    nib_m = xray.glow("Nibbler", (0.85, 0.95, 1.0), strength=2.0, alpha=0.95)
    nibblers = []
    for k in range(8):
        t0, t1 = k / 8, (k + 1) / 8
        pts = [MACRO + Vector((0.42 * math.cos(math.pi * (1 + t)), -BD / 2 - 0.04, bz - 0.18 * math.sin(math.pi * t)))
               for t in (t0, (t0 + t1) / 2, t1)]
        pc = sr.tube(f"Dissolve{k}", pts, 0.03, vio_m)
        pieces.append(pc)
        f_go = W("breaks", 11) + k * 5
        anim.keys(pc, "scale", [(f_go, (1, 1, 1)), (f_go + 10, (0.02, 0.02, 0.02))])
        c_ = pts[1]
        pc.data.transform(Matrix.Translation(-c_))
        pc.location = c_
        nb = ball(f"Nibbler{k}", 0.045, c_ + Vector((0.25, -0.06, 0.2)), nib_m, seg=12)
        anim.keys(nb, "location", [(f_go - 10, tuple(c_ + Vector((0.35, -0.08, 0.25)))), (f_go, tuple(c_ + Vector((0.03, -0.05, 0.03)))),
                                   (f_go + 10, tuple(c_ + Vector((0.0, -0.05, 0.0))))])
        anim.keys(nb, "scale", [(f_go, (1, 1, 1)), (f_go + 4, (1.3, 1.3, 1.3)), (f_go + 8, (1, 1, 1))])
        nibblers.append(nb)
    show(pieces + nibblers, f11 - 8, s[11][1] + 2)
    lab_eat = fe.text_box("LabDissolve", "DISSOLVING", MACRO + Vector((0, -BD / 2 - 0.15, 0.45)), 0.11, (1, 1, 1),
                          principled("DissolvePlate", VIOLET, rough=0.5, emit=0.5))
    sr.pop_in(lab_eat, W("dissolve", 11), f_eat + 30)

    # shot 13: the strength bar fills to 80 % and stops
    f13 = s[13][0]
    f_80 = W("eighty", 13)
    bar_at = MACRO + Vector((0, -BD / 2 - 0.25, 0.75))
    frame_m = principled("BarFrame", (0.95, 0.95, 0.97), rough=0.4)
    bar_parts = [box("BarFrameTop", bar_at + Vector((-1.02, -0.02, 0.1)), bar_at + Vector((1.02, 0.02, 0.13)), frame_m),
                 box("BarFrameBot", bar_at + Vector((-1.02, -0.02, -0.13)), bar_at + Vector((1.02, 0.02, -0.1)), frame_m),
                 box("BarFrameL", bar_at + Vector((-1.02, -0.02, -0.13)), bar_at + Vector((-0.99, 0.02, 0.13)), frame_m),
                 box("BarFrameR", bar_at + Vector((0.99, -0.02, -0.13)), bar_at + Vector((1.02, 0.02, 0.13)), frame_m)]
    fill = box("BarFill", (0.0, -0.015, -0.1), (1.98, 0.015, 0.1), xray.glow("BarFillGlow", (0.25, 0.95, 0.45),
                                                                              strength=2.5, alpha=0.95))
    fill.location = bar_at + Vector((-0.99, 0, 0))
    anim.keys(fill, "scale", [(f13 + 4, (0.02, 1, 1)), (f_80, (0.8, 1, 1)), (f_80 + 3, (0.79, 1, 1)), (f_80 + 6, (0.8, 1, 1))])
    tick100 = box("Bar100", bar_at + Vector((0.97, -0.03, -0.16)), bar_at + Vector((0.99, 0.03, 0.16)),
                  principled("Bar100", (0.8, 0.1, 0.1), rough=0.5, emit=0.4))
    lab80 = fe.text_box("Lab80", "80%", bar_at + Vector((0.6, -0.03, 0.32)), 0.12, (0.05, 0.08, 0.25),
                        principled("Lab80Plate", YELLOW, rough=0.5, emit=0.5))
    sr.pop_in(bar_parts + [fill, tick100], f13 - 2, s[13][1] + 2)
    sr.pop_in(lab80, f_80, s[13][1] + 2)

    macro = [o for o in bpy.data.objects if o not in before]

    # ------------------------------------------------ which set renders when
    room_spans = [(1, s[3][0] + 9), (s[9][0] - 8, s[11][0] + 9), (s[12][0] - 8, s[13][0] + 9), (s[14][0] - 8, total + 2)]
    macro_spans = [(s[3][0] - 8, s[9][0] + 9), (s[11][0] - 8, s[12][0] + 9), (s[13][0] - 8, s[14][0] + 9)]
    stb.hide_sets([(room, room_spans), (macro, macro_spans)], total)

    # ------------------------------------------------ camera anchors
    def arm_pt(off=Vector()):
        return lambda f: (sc.frame_set(f), arm_fr.matrix_world @ (wpt + off))[1]

    head_c = lambda: (rig.matrix_world @ man.bone("head").head)                          # noqa: E731
    w.anchor("hook", arm_pt(Vector((0, 0, 0.01))), 0.08)
    w.anchor("arm", arm_pt(Vector((0, 0, 0.02))), 0.16)
    w.anchor("press", arm_pt(Vector((0, 0, 0.05))), 0.32)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    both = (head_c() + wpt) / 2 + Vector((0.12, 0, 0.0))
    w.anchor("both", tuple(both), 0.55)
    w.anchor("show", tuple(both + Vector((0.05, 0, -0.05))), 0.6)
    w.anchor("body", tuple(Vector((MAN_AT.x + 0.05, MAN_AT.y - 0.05, 1.0))), 0.95)
    w.anchor("block", tuple(MACRO + Vector((0, 0, -0.3))), 1.7)
    w.anchor("gap", tuple(MACRO + Vector((0, -0.3, -0.05))), 1.05)
    w.anchor("top", tuple(MACRO + Vector((0, -0.2, 0.05))), 1.25)
    w.anchor("crew", tuple(MACRO + Vector((0, -0.45, 0.12))), 0.6)
    w.anchor("under", tuple(MACRO + Vector((0, -BD / 2, -0.4))), 1.0)
    w.anchor("strands", tuple(MACRO + Vector((0, -BD / 2, -0.32))), 0.7)
    w.anchor("buried", tuple(MACRO + Vector((0, -BD / 2, bz - MACRO.z - 0.05))), 0.7)
    w.anchor("bar", tuple(MACRO + Vector((0, -BD / 2, 0.15))), 1.15)
