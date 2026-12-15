"""'Why Mosquitoes Pick You' (mosquito_magnet): single set, one camera path (lib/world.py).

The sunny backyard of stuck_ring (lawn, fence, houses) with the roster cast (tools/cast.py: Mike + Rosalynx), and a
light-blue skin cutaway stage (MACRO) for the science beats. The hero mosquito (Sketchfab "MOSQUITO", CC BY) is shown
about ten times life size so it reads in a phone frame. Flights are baked per frame (location, heading, wing flap).
Mike holds his bitten forearm up to look at it from frame 1: that forearm is the landing pad.
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from lib import anim, common, people, stage, xray
from shots import falling_elevator as fe
from shots import saw_stop as st
from shots import stuck_ring as sr
from shots import tornado as tn

principled, box, ball, cyl, empty = st.principled, st.box, st.ball, st.cyl, st.empty
key, show = tn.key, tn.show

MAN_AT = Vector((-0.35, 0.0, 0.0))
WOMAN_AT = Vector((0.5, 0.3, 0.0))
SIDESTEP = Vector((0.2, 0.75, 0.0))          # shot 8: behind her shoulder
MACRO = Vector((40.0, -40.0, 5.0))
HERO_LEN = 0.15                              # about 10x life size
FOOT = 0.23                                  # feet below the body centre, in mosquito lengths
PINK = (1.0, 0.25, 0.6)
CO2_BLUE = (0.55, 0.85, 1.0)


def write_keys(o, path, frames, values):
    o.keyframe_insert(path, frame=frames[0])
    for fc in anim.fcurves(o, path):
        kps = fc.keyframe_points
        kps.add(len(frames) - len(kps))
        kps.foreach_set("co", [x for f, v in zip(frames, values) for x in (f, v[fc.array_index])])
        for kp in kps:
            kp.interpolation = "LINEAR"
        fc.update()


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ================================================================ mosquitoes
class Mosquitoes:
    """Imports the model once (meshes baked to world space, 1 unit long, head to -Y, centred), then make() builds
    light copies that share the mesh data."""

    def __init__(self):
        before = set(bpy.data.objects)
        bpy.context.scene.frame_set(1)
        bpy.ops.import_scene.gltf(filepath=common.asset("models", "mosquito", "mosquito.glb"))
        new = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        meshes = [o for o in new if o.type == "MESH"]
        for m in meshes:
            mw = m.matrix_world.copy()
            m.parent = None
            m.animation_data_clear()
            m.data.transform(mw)
            m.matrix_world = Matrix.Identity(4)
        for o in new:
            if o.type != "MESH":
                bpy.data.objects.remove(o, do_unlink=True)
        vs = [v.co for m in meshes for v in m.data.vertices]
        lo = Vector([min(v[i] for v in vs) for i in range(3)])
        hi = Vector([max(v[i] for v in vs) for i in range(3)])
        c, k = (lo + hi) / 2, 1.0 / (hi.y - lo.y)
        self.parts = []
        for m in meshes:
            m.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-c))
            wing = m.name.startswith("ala")
            hinge = Vector()
            if wing:
                xs = sorted(m.data.vertices, key=lambda v: abs(v.co.x))
                near = xs[:max(4, len(xs) // 30)]
                hinge = sum((v.co for v in near), Vector()) / len(near)
                m.data.transform(Matrix.Translation(-hinge))
                side = 1 if sum(v.co.x for v in m.data.vertices) > 0 else -1
            self.parts.append((m.data, hinge, side if wing else 0))
            m.hide_render = m.hide_viewport = True
        self.n = 0

    def make(self, name, length=HERO_LEN, bow=False, napkin=False):
        root = empty(name, (0, 0, -50))
        root.rotation_mode = "XYZ"
        wings = []
        for data, hinge, side in self.parts:
            o = bpy.data.objects.new(f"{name}.{data.name}", data)
            bpy.context.scene.collection.objects.link(o)
            o.parent = root
            o.location = hinge
            o.rotation_mode = "XYZ"
            if side:
                wings.append((o, side))
        root.scale = (length,) * 3
        bug = Bug(root, wings, length)
        if bow:
            m = principled("Bow", PINK, rough=0.45, emit=0.25)
            for sx in (-1, 1):
                b = ball(f"{name}.bow{sx}", 0.05, Vector((sx * 0.055, -0.2, 0.12)), m, seg=12)
                b.scale = (1.0, 0.45, 0.75)
                b.parent = root
            c = ball(f"{name}.bowknot", 0.028, Vector((0, -0.2, 0.12)), m, seg=10)
            c.parent = root
        if napkin:
            me = bpy.data.meshes.new(f"{name}.napkin")
            me.from_pydata([(-0.09, -0.36, 0.02), (0.09, -0.36, 0.02), (0.0, -0.39, -0.17)], [], [(0, 1, 2)])
            nap = bpy.data.objects.new(f"{name}.napkin", me)
            bpy.context.scene.collection.objects.link(nap)
            me.materials.append(principled("Napkin", (0.95, 0.95, 0.93), rough=0.8, emit=0.15))
            nap.parent = root
            bug.napkin = nap
        return bug


class Bug:
    def __init__(self, root, wings, length):
        self.root, self.wings, self.length = root, wings, length
        self.napkin = None

    def parts(self):
        return tn.tree_of(self.root)

    def bake(self, keys, f0, f1, seed=0, wiggle=1.0):
        """keys: [(frame, point or fn(frame), landed, heading_deg or None)], sorted. Between two landed keys on the
        same spot the bug sits; otherwise it flies a smooth curve through the key points with a small hover wobble.
        Heading follows the flight direction unless a key gives one (degrees: 0 = head to -Y, 90 = head to +X)."""
        r = random.Random(seed)
        ph = [r.uniform(0, 6.3) for _ in range(3)]
        pts = [(f, (p(f) if callable(p) else Vector(p)), landed, hd, p) for f, p, landed, hd in keys]

        def at(f):
            if f <= pts[0][0]:
                return pts[0][1], pts[0][2], pts[0][3], 0
            for i in range(len(pts) - 1):
                fa, pa, la, ha, src_a = pts[i]
                fb, pb, lb, hb, _ = pts[i + 1]
                if fa <= f <= fb:
                    if la and lb and callable(src_a):
                        return src_a(f), True, ha, i
                    if la and lb:
                        return pa, True, ha, i
                    p0 = pts[max(0, i - 1)][1]
                    p3 = pts[min(len(pts) - 1, i + 2)][1]
                    u = (f - fa) / max(1, fb - fa)
                    u = smooth(u) * 0.5 + u * 0.5
                    p = 0.5 * ((2 * pa) + (-p0 + pb) * u + (2 * p0 - 5 * pa + 4 * pb - p3) * u * u +
                               (-p0 + 3 * pa - 3 * pb + p3) * u ** 3)
                    return p, False, ha if ha is not None else None, i
            return pts[-1][1], pts[-1][2], pts[-1][3], len(pts) - 1

        frames = list(range(f0, f1 + 1))
        locs, rots, amps = [], [], []
        heading = math.radians(pts[0][3] or 0.0)
        for f in frames:
            p, landed, hd, _i = at(f)
            p = Vector(p)
            if not landed:
                k = 0.012 * wiggle * (self.length / HERO_LEN)
                p += Vector((math.sin(f * 0.9 + ph[0]), math.sin(f * 1.3 + ph[1]), math.sin(f * 1.1 + ph[2]))) * k
                if hd is None:
                    a, _, _, _ = at(f - 2)
                    b, _, _, _ = at(f + 2)
                    d = Vector(b) - Vector(a)
                    if d.to_2d().length > 1e-4:
                        target = math.atan2(d.y, d.x) + math.pi / 2
                        delta = (target - heading + math.pi) % (2 * math.pi) - math.pi
                        heading += delta * 0.35
                else:
                    heading = math.radians(hd)
            elif hd is not None:
                heading = math.radians(hd)
            locs.append(p)
            rots.append((0.0, 0.0, heading))
            amps.append(0.0 if landed else 1.0)
        write_keys(self.root, "location", frames, locs)
        write_keys(self.root, "rotation_euler", frames, rots)
        # wings: a fast flap (one stroke per frame: motion blur turns it into a buzz), folded when landed
        sm = []
        for i in range(len(amps)):
            win = amps[max(0, i - 3):i + 4]
            sm.append(sum(win) / len(win))
        for w, side in self.wings:
            vals = [(0.0, (-side) * math.radians(10 + 45 * a * (1 if i % 2 else -1)), 0.0) if a > 0.01
                    else (0.0, -side * math.radians(2), 0.0) for i, a in enumerate(sm)]
            write_keys(w, "rotation_euler", frames, vals)
        show(self.parts(), f0, f1 + 1)


# ================================================================ the set
def build_set(sc):
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.1)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.3, (1.0, 0.9, 0.76), math.radians(4)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(52), 0, math.radians(-28))
    tn.build_ground()
    ramp = next(n for n in bpy.data.materials["Lawn"].node_tree.nodes if n.type == "VALTORGB")
    ramp.color_ramp.elements[0].color = (0.05, 0.13, 0.016, 1)
    ramp.color_ramp.elements[1].color = (0.14, 0.27, 0.045, 1)
    tn.build_street()
    tn.fence()
    common.add_area_light((0.2, -2.6, 2.2), (0.0, 0.0, 1.3), power=35, size=1.5, color=(1.0, 0.94, 0.86), name="FaceFill")


def place_person(key_, at, rot_z, height=None):
    p = people.load(key_, location=tuple(at), rot_z=rot_z)
    if height and p.height > height * 1.03:
        k = height / p.height
        p.root.scale = tuple(v * k for v in p.root.scale)
        bpy.context.view_layer.update()
        zmin = min((m.matrix_world @ Vector(c)).z for m in p.meshes for c in m.bound_box)
        p.root.location.z -= zmin - at.z
        bpy.context.view_layer.update()
        p.height = height
    return p


def pin(obj, rig, pb, frame):
    """Child Of the pose bone, keeping obj where it is at `frame`."""
    sc = bpy.context.scene
    c = obj.constraints.new("CHILD_OF")
    c.target, c.subtarget = rig, pb.name
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    c.inverse_matrix = (rig.matrix_world @ pb.matrix).inverted()


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot: w.word(word, shot=shot)          # noqa: E731
    roster = w.script.get("roster", {"male": "mike", "female": "rosalynx"})
    build_set(sc)

    # ------------------------------------------------ people
    man = place_person(roster["male"], MAN_AT, 0.0, height=1.8)
    woman = place_person(roster["female"], WOMAN_AT, math.radians(-22), height=1.7)
    rig = man.rig
    pm = people.Poser(man)
    after = people.Poser.after
    dl, dr = pm.solve_down("l"), pm.solve_down("r")
    sgn_r = 1 if dr[1] > 0 else -1
    # left forearm held up in front, looked at (the landing pad): hang, then bend the elbow forward and in
    up_l = (dl[0] - 12, dl[1], dl[2] + 8)
    fore_l = after(up_l, (-84, 0, -24))
    arm_rest_r = after(dr, (-12, 0, 0))

    def stand(f, head=(18, 0, 6), spine=(4, 0, 0), right=None, right_fore=None):
        pm.pose(f, upperarm_l=up_l, lowerarm_l=fore_l, upperarm_r=right or dr, lowerarm_r=right_fore or arm_rest_r,
                head=head, spine_02=spine)

    # shot 1-2: frowning at his bitten arm; a little head shake on "imagination"
    stand(1, head=(34, 0, 8), spine=(8, 0, 0))
    stand(s[1][0] + 30, head=(32, 0, 4), spine=(8, 0, -2))
    f_im = W("imagination", 1)
    stand(f_im, head=(32, 0, -6), spine=(8, 0, 0))
    stand(f_im + 6, head=(32, 0, 10), spine=(8, 0, 0))
    stand(f_im + 12, head=(34, 0, 2), spine=(8, 0, 0))
    stand(s[2][0] + 10, head=(38, 0, 6), spine=(10, 0, 0))
    # shot 3: breathes out toward the trail, holds his breath (chin up, chest puffed), gasps on "Briefly"
    f_co2, f_hold, f_brief = W("carbon", 3), W("holding", 3), W("Briefly", 3)
    stand(s[3][0] + 4, head=(4, 0, 10), spine=(2, 0, 0))
    stand(f_hold, head=(0, 0, 10), spine=(0, 0, 0))
    stand(f_hold + 8, head=(-10, 0, 4), spine=(-6, 0, 0))
    stand(f_brief - 2, head=(-12, 0, 4), spine=(-7, 0, 0))
    stand(f_brief + 4, head=(16, 0, 10), spine=(12, 0, 0))
    stand(s[3][1], head=(10, 0, 8), spine=(6, 0, 0))
    # shot 6: an awkward wave at his fans with the right hand
    wave_up = (0, sgn_r * 25, 0)
    f6 = s[6][0]
    stand(f6 - 2, head=(6, 0, 0))
    for i, f in enumerate(range(f6 + 6, s[6][1] - 2, 5)):
        stand(f, head=(6, 0, 0), right=wave_up, right_fore=after(wave_up, (0, -sgn_r * (118 + (16 if i % 2 else -16)), 0)))
    # shot 7: sprays his raised forearm with the right hand
    f7, f_rep = s[7][0], W("repellent", 7)
    spot_spray = None
    stand(f7 - 2, head=(10, 0, 0))
    # the reach target: just above his left forearm
    sc.frame_set(f7)
    bpy.context.view_layer.update()
    fl = man.bone("lowerarm_l")
    hl_ = man.bone("hand_l")
    wrist_l = lambda: hl_.head                       # noqa: E731  (glTF bone tails are guesses: elbow -> wrist)
    fore_mid = rig.matrix_world @ fl.head.lerp(wrist_l(), 0.55)
    spot_spray = fore_mid + Vector((-0.12, -0.12, 0.16))
    reach = pm.solve_reach("r", spot_spray)
    stand(f7 + 8, head=(24, 0, -6), right=reach, right_fore=(0, 0, 0))
    stand(s[7][1] - 30, head=(24, 0, -6), right=reach, right_fore=(0, 0, 0))
    stand(s[7][1] - 14, head=(8, 0, 0))
    # shot 8: sidesteps behind her, arms relaxed
    f8 = s[8][0]
    pm.pose(f8 + 2, upperarm_l=up_l, lowerarm_l=fore_l)
    pm.pose(f8 + 12, upperarm_l=dl, lowerarm_l=after(dl, (-12, 0, 0)), head=(4, 0, -20))
    key(man.root, "location", f8 + 2, man.root.location.copy())
    step = SIDESTEP - MAN_AT
    for k, f in enumerate(range(f8 + 4, f8 + 22, 6)):
        key(man.root, "location", f, man.root.location + step * min(1, (k + 1) / 3) + Vector((0, 0, 0.03 * (k % 2))))
    key(man.root, "location", f8 + 22, man.root.location + step)
    pm.pose(total, head=(6, 0, -28))

    # old bites on the forearm (red bumps riding the bone)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    fore = rig.matrix_world @ fl.head.lerp(wrist_l(), 0.5)
    bite_m = principled("Bite", (0.75, 0.12, 0.1), rough=0.5)
    for i, (a, b) in enumerate(((0.3, 0.2), (0.55, -0.3), (0.72, 0.4))):
        p = rig.matrix_world @ fl.head.lerp(wrist_l(), a) + Vector((b * 0.02, 0, 0.038))
        o = ball(f"Bite{i}", 0.012, p, bite_m, seg=12)
        o.scale = (1, 1, 0.45)
        pin(o, rig, fl, 1)

    def arm_spot(f, along=0.62):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        return rig.matrix_world @ fl.head.lerp(wrist_l(), along) + Vector((0, 0, 0.04 + FOOT * HERO_LEN))

    pad = arm_spot(1)                               # the forearm does not move in shots 1-7
    print(f"[mosquito] landing pad {tuple(round(v, 3) for v in pad)}, mouth head {tuple(round(v, 2) for v in rig.matrix_world @ man.bone('head').head)}", flush=True)

    # ------------------------------------------------ mosquitoes
    mq = Mosquitoes()
    hero = mq.make("Hero", napkin=True)
    head_w = rig.matrix_world @ man.bone("head").head
    her_face = Vector((WOMAN_AT.x - 0.05, WOMAN_AT.y - 0.25, 1.6))
    f_land = f_im - 6
    end_spot = lambda f: arm_spot(f, 0.5)            # noqa: E731
    hero.bake([(1, Vector((1.15, -0.55, 1.75)), False, None),
               (14, her_face + Vector((0.12, -0.12, 0.05)), False, None),
               (26, her_face + Vector((-0.12, -0.2, -0.05)), False, None),
               (f_land - 14, pad + Vector((0.18, -0.1, 0.16)), False, None),
               (f_land, pad, True, 90),
               (f_rep + 2, pad, True, 90),
               (f_rep + 16, pad + Vector((0.5, -0.4, 0.35)), False, None),
               (s[8][0] - 4, Vector((0.95, -0.35, 1.5)), False, None),
               (f8 + 8, her_face + Vector((0.1, -0.3, 0.0)), False, -30),
               (f8 + 16, her_face + Vector((0.0, -0.3, 0.02)), False, 30),
               (f8 + 26, end_spot(f8 + 28) + Vector((0.1, -0.15, 0.12)), False, None),
               (f8 + 36, end_spot, True, 90),
               (total, end_spot, True, 90)], 1, total, seed=1)
    # the napkin: tucked in on "delicious", gone when the spray starts
    f_del = W("delicious", 2)
    sr.pop_in([hero.napkin], f_del, f_rep)

    # CO2 trail: puffs from his mouth drift forward-left; mosquitoes follow it in
    co2_m = xray.glow("CO2", CO2_BLUE, strength=2.5, alpha=0.6)
    trail_dir = Vector((-0.55, -0.83, -0.05)).normalized()
    mouth = lambda f: (sc.frame_set(f), rig.matrix_world @ man.bone("head").head + Vector((0, -0.11, 0.05)))[1]  # noqa: E731
    rnd = random.Random(4)
    puffs, i = [], 0
    windows = [(s[3][0], f_hold - 2, 4), (f_brief, f_brief + 10, 1)]
    for a, b, every in windows:
        for f in range(a, b, every):
            if every > 1 and (f - a) % 36 > 20:      # breathing rhythm: out, pause, out
                continue
            m0 = mouth(f)
            life = rnd.randint(26, 40)
            v = (trail_dir + Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.06, 0.1)))) * \
                (0.045 if every > 1 else 0.07)
            o = ball(f"Puff{i}", 0.02, m0, co2_m, seg=12)
            r1 = rnd.uniform(0.1, 0.16) * (1.6 if every == 1 else 1.0)
            anim.keys(o, "location", [(f, tuple(m0)), (f + life, tuple(m0 + v * life))])
            anim.keys(o, "scale", [(f, (0.6,) * 3), (f + life, (r1 / 0.02,) * 3)])
            show([o], f, f + life)
            puffs.append(o)
            i += 1
    m_mid = mouth(s[3][0]) + trail_dir * 1.1
    co2_lab = sr.label("CO2Label", "CO2", m_mid + Vector((0.0, -0.1, 0.32)), size=0.13, color=(0.02, 0.25, 0.6), strength=1.5)
    sr.pop_in([co2_lab], f_co2, s[4][0])
    hold_lab = fe.text_box("HoldLabel", "HOLDING...", head_w + Vector((0.32, -0.3, 0.18)), 0.06, (0.02, 0.05, 0.2),
                           principled("HoldPlate", (1, 1, 1), rough=0.6, emit=0.6))
    sr.pop_in(hold_lab, f_hold + 6, f_brief)
    trail_bugs = []
    for k in range(5):
        b = mq.make(f"Trail{k}", length=HERO_LEN * 0.9)
        far = mouth(s[3][0]) + trail_dir * (1.9 + k * 0.35) + Vector((rnd.uniform(-0.2, 0.2), 0, rnd.uniform(-0.15, 0.15)))
        near = mouth(s[3][0]) + trail_dir * (0.55 + k * 0.12) + Vector((rnd.uniform(-0.1, 0.1), 0, rnd.uniform(-0.08, 0.08)))
        lost = mouth(s[3][0]) + trail_dir * (1.0 + k * 0.2) + Vector((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.1, 0.3)))
        b.bake([(s[3][0] - 6, far, False, None), (f_hold, far.lerp(near, 0.6), False, None),
                (f_hold + 14, lost, False, None), (f_brief - 2, lost + Vector((0.1, 0, 0.05)), False, None),
                (f_brief + 12, near, False, None), (s[4][0] + 2, near + Vector((0.05, 0.02, 0)), False, None)],
               s[3][0] - 6, s[4][0] + 2, seed=10 + k)
        trail_bugs.append(b)

    # ------------------------------------------------ macro stage: skin cutaway, the scent, the queue
    stage.cyclorama(width=30, depth=10, height=20, color=(0.16, 0.45, 0.95), name="MacroBack")
    bpy.data.objects["MacroBack"].location = MACRO + Vector((0, 2.6, -3.0))
    common.add_area_light(tuple(MACRO + Vector((-1.6, -2.2, 1.9))), tuple(MACRO + Vector((0, 0, 0.2))),
                          power=60, size=1.4, color=(1.0, 0.93, 0.85), name="MacroKey")
    common.add_area_light(tuple(MACRO + Vector((2.0, -1.6, 0.9))), tuple(MACRO + Vector((0, 0, 0.2))),
                          power=18, size=2.0, color=(0.8, 0.9, 1.0), name="MacroFill")
    common.add_area_light(tuple(MACRO + Vector((0.8, 1.4, 1.8))), tuple(MACRO + Vector((0, 0, 0.2))),
                          power=30, size=1.0, name="MacroRim")
    top = MACRO.z
    layers = [("Epidermis", (0.86, 0.62, 0.5), 0.05), ("Dermis", (0.85, 0.42, 0.42), 0.13), ("Fat", (0.95, 0.8, 0.35), 0.12)]
    z = top
    for nm, col, th in layers:
        box(f"Skin{nm}", MACRO + Vector((-1.0, -0.45, z - top - th)), MACRO + Vector((1.0, 0.45, z - top)),
            principled(f"Skin{nm}", col, rough=0.55, emit=0.05), bevel=0.01)
        z -= th
    pore_m = principled("Pore", (0.25, 0.1, 0.08), rough=0.8)
    acid_m = xray.glow("Acid", "magenta", strength=3.0, alpha=0.9)
    pores = [Vector((0.45, -0.1, 0)), Vector((0.15, 0.2, 0)), Vector((0.62, 0.22, 0)), Vector((-0.1, -0.15, 0))]
    wisps = []
    f4 = s[4][0]
    for j, pp in enumerate(pores):
        c = MACRO + pp
        cyl(f"Pore{j}", 0.03, 0.006, c + Vector((0, 0, 0.001)), (0, 0, 1), pore_m, verts=24)
        for rep in range(2):
            pts = [c + Vector((0.035 * math.cos(t * 9 + j + rep * 2), 0.035 * math.sin(t * 9 + j + rep * 2), t * 0.42))
                   for t in [q / 30 for q in range(31)]]
            o = sr.tube(f"Wisp{j}.{rep}", pts, 0.008, acid_m)
            f_on = f4 + 14 + j * 6 + rep * 30
            anim.keys(o, "location", [(f_on, (0, 0, -0.25)), (f_on + 24, (0, 0, 0.0)), (s[5][1], (0, 0, 0.12))])
            anim.keys(o, "scale", [(f_on, (1, 1, 0.2)), (f_on + 24, (1, 1, 1.0))])
            show([o], f_on, s[5][1] + 1)
            wisps.append(o)
    f_sci = f4 + int((s[4][1] - f4) * 0.45)
    acid_lab = fe.text_box("AcidLabel", "CARBOXYLIC ACIDS", MACRO + Vector((0.2, -0.25, 0.58)), 0.085, PINK,
                           principled("AcidPlate", (1, 1, 1), rough=0.6, emit=0.6))
    sr.pop_in(acid_lab, f_sci + 10, s[5][0] + 4)
    # the queue: five mosquitoes line up at the best pore, a ticket sign, a shuffle forward on each ding
    post_m = principled("Post", (0.9, 0.9, 0.92), metal=0.4, rough=0.3)
    serve = MACRO + pores[0]
    cyl("TicketPost", 0.012, 0.32, serve + Vector((-0.18, 0.22, 0.16)), (0, 0, 1), post_m, verts=16)
    sign = fe.text_box("TicketSign", "TAKE A NUMBER", serve + Vector((-0.18, 0.2, 0.38)), 0.055, (0.9, 0.05, 0.05),
                       principled("SignPlate", (1, 1, 1), rough=0.6, emit=0.6))
    sr.pop_in(sign, f4 + 8, s[5][1] + 1)
    show([bpy.data.objects["TicketPost"]], f4, s[5][1] + 1)
    qlen = 0.32
    queue = []
    for k in range(5):
        b = mq.make(f"Queue{k}", length=qlen, napkin=(k == 0))
        spot = lambda k_, shift=0: serve + Vector((-0.2 - (k_ - shift) * 0.3, -0.02, FOOT * qlen))  # noqa: E731
        enter = serve + Vector((-1.6 - k * 0.3, -0.6, 0.6))
        keys = [(f4, enter, False, None), (f4 + 22 + k * 5, spot(k) + Vector((0, 0, 0.06)), False, -90),
                (f4 + 28 + k * 5, spot(k), True, -90)]
        f_shuffle = s[5][0] + 6
        keys += [(f_shuffle, spot(k), True, -90)]
        if k > 0:
            keys += [(f_shuffle + 8, spot(k, 1), True, -90)]
        keys += [(s[5][1] + 1, keys[-1][1], True, -90)]
        b.bake(keys, f4, s[5][1] + 1, seed=30 + k, wiggle=0.6)
        if b.napkin:
            show([b.napkin], f4, s[5][1] + 1)
        queue.append(b)
    # shot 5: a calendar flips YEAR 1 -> 3 (the study followed them for three years), the front one is a REGULAR
    f5 = s[5][0]
    cal_at = MACRO + Vector((-0.55, 0.38, 0.5))
    box("CalBack", cal_at + Vector((-0.2, 0.02, -0.2)), cal_at + Vector((0.2, 0.05, 0.22)),
        principled("CalBack", (0.15, 0.15, 0.18), rough=0.6))
    show([bpy.data.objects["CalBack"]], f5 - 2, s[5][1] + 1)
    f_years = W("years", 5)
    flips = [f5 - 2, f_years - 6, f_years + 4]
    for n, fa in enumerate(flips):
        hinge = empty(f"CalPage{n}", cal_at + Vector((0, -0.005 * n, 0.2)))
        pg = box(f"CalPaper{n}", cal_at + Vector((-0.18, -0.01, -0.18)), cal_at + Vector((0.18, 0.0, 0.2)),
                 principled("CalPaper", (0.97, 0.97, 0.95), rough=0.7, emit=0.3))
        lab = sr.label(f"CalText{n}", f"YEAR {n + 1}", cal_at + Vector((0, -0.02, -0.02)), size=0.08, color=(0.8, 0.04, 0.04),
                       strength=1.2)
        red = box(f"CalTop{n}", cal_at + Vector((-0.18, -0.012, 0.12)), cal_at + Vector((0.18, -0.002, 0.2)),
                  principled("CalTop", (0.85, 0.08, 0.06), rough=0.5, emit=0.3))
        for o in (pg, lab, red):
            st.keep(o, hinge)
        hinge.rotation_mode = "XYZ"
        f_off = flips[n + 1] if n + 1 < len(flips) else None
        if f_off:
            anim.keys(hinge, "rotation_euler", [(f_off, (0, 0, 0)), (f_off + 6, (math.radians(-175), 0, 0))])
        show([pg, lab, red], fa, (f_off + 7) if f_off else s[5][1] + 1)
    f_reg = W("regular", 5)
    badge = fe.text_box("Regular", "REGULAR", serve + Vector((-0.12, -0.15, 0.3)), 0.06, (0.1, 0.05, 0.0),
                        principled("BadgePlate", (1.0, 0.8, 0.1), rough=0.4, emit=0.8))
    sr.pop_in(badge, f_reg, s[5][1] + 1)

    # ------------------------------------------------ shot 6: the fan club, all ladies (bows)
    f_fem = W("females", 6)
    fans = []
    face_w = head_w + Vector((0, -0.1, 0.02))
    row = [face_w + Vector((-0.55 + k * 0.22, -0.6 + abs(k - 2.5) * 0.04, -0.1 + 0.05 * (k % 2))) for k in range(6)]
    for k in range(6):
        b = mq.make(f"Fan{k}", length=HERO_LEN, bow=True)
        start = row[k] + Vector((0.8 - k * 0.2, -1.6, 0.6))
        # shot 7: they try to land, bounce off the shield, try again
        ang = math.radians(-60 + k * 24)
        shield_c = MAN_AT + Vector((0, 0, 1.05))
        R = 1.05
        out_p = shield_c + Vector((math.sin(ang), -math.cos(ang), 0.25 - 0.1 * (k % 3))) * (R + 0.35)
        hit_p = shield_c + Vector((math.sin(ang), -math.cos(ang), 0.25 - 0.1 * (k % 3))) * (R + 0.05)
        f_sh = W("registered", 7) + 6
        hits = []
        for h in range(3):
            fh = f_sh + 8 + k * 3 + h * 26
            hits += [(fh, hit_p, False, None), (fh + 6, out_p + Vector((0, -0.1, 0.1)), False, None),
                     (fh + 18, out_p, False, None)]
        keys = [(f6 - 14, start, False, None), (f6 + 6, row[k], False, 0), (s[6][1], row[k] + Vector((0, 0, 0.03)), False, 0),
                (f7 + 6, out_p, False, None)] + [x for x in hits if x[0] < s[7][1] - 2] + [(s[7][1] + 2, out_p, False, None)]
        b.bake(keys, f6 - 14, s[7][1] + 2, seed=50 + k)
        fans.append(b)
    fem_lab = fe.text_box("FemLabel", "ONLY FEMALES BITE", face_w + Vector((-0.05, -0.62, 0.32)), 0.055, (1, 1, 1),
                          principled("FemPlate", PINK, rough=0.5, emit=0.6))
    sr.pop_in(fem_lab, f_fem, s[7][0])

    # ------------------------------------------------ shot 7: spray, shield, the serious line
    can_m = principled("Can", (0.1, 0.45, 0.2), metal=0.6, rough=0.3)
    cap_m = principled("CanCap", (0.95, 0.95, 0.95), rough=0.4)
    hand_r = man.bone("hand_r")
    sc.frame_set(f7 + 8)
    bpy.context.view_layer.update()
    hp = rig.matrix_world @ hand_r.head
    can = cyl("SprayCan", 0.028, 0.16, hp + Vector((0, 0, 0.02)), (0, 0, 1), can_m, verts=24)
    capo = cyl("SprayCap", 0.022, 0.03, hp + Vector((0, 0, 0.115)), (0, 0, 1), cap_m, verts=20)
    for o in (can, capo):
        pin(o, rig, hand_r, f7 + 8)
    show([can, capo], f7 - 2, s[7][1] - 10)
    mist_m = xray.glow("Mist", (0.92, 0.97, 1.0), strength=0.8, alpha=0.3)
    nozzle = hp + Vector((0, 0, 0.13))
    rnd = random.Random(9)
    for j in range(40):
        f = f_rep - 2 + j // 2
        tgt = fore_mid + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.06, 0.06), rnd.uniform(0.0, 0.08)))
        o = ball(f"Mist{j}", 0.012, nozzle, mist_m, seg=10)
        anim.keys(o, "location", [(f, tuple(nozzle)), (f + 10, tuple(tgt))])
        anim.keys(o, "scale", [(f, (0.5,) * 3), (f + 10, (3.0,) * 3)])
        show([o], f, f + 12)
    shield_m = xray.glow("Shield", (0.45, 0.75, 1.0), strength=0.6, alpha=0.12)
    shield = ball("Shield", 1.05, MAN_AT + Vector((0, 0, 1.05)), shield_m, seg=48)
    shield.scale = (0.85, 0.85, 1.0)
    f_shield = W("registered", 7) + 4
    sr.pop_in([shield], f_shield, s[7][1] + 1)
    epa = fe.text_box("EPALabel", "EPA-REGISTERED", MAN_AT + Vector((0.55, -0.75, 2.05)), 0.06, (0.02, 0.05, 0.2),
                      principled("EPAPlate", (1, 1, 1), rough=0.6, emit=0.6))
    sr.pop_in(epa, f_shield, W("disease", 7) - 2)
    dis = fe.text_box("DiseaseLabel", "SOME SPREAD DISEASE", MAN_AT + Vector((0.55, -0.75, 2.05)), 0.06, (1, 1, 1),
                      principled("DisPlate", (0.8, 0.05, 0.04), rough=0.5, emit=0.6))
    sr.pop_in(dis, W("disease", 7), s[7][1] + 1)

    # ------------------------------------------------ camera anchors
    w.anchor("hook", lambda f: _eval(hero.root, f), 0.13)
    w.anchor("arm", lambda f: pad + Vector((0.0, -0.02, 0.03)), 0.16)
    w.anchor("co2", lambda f: mouth(s[3][0]) + trail_dir * 0.3 + Vector((0, 0, -0.02)), 0.33)
    w.anchor("skin", tuple(MACRO + Vector((0.1, 0, 0.2))), 0.55)
    w.anchor("queue", tuple(serve + Vector((-0.5, 0, 0.18))), 0.42)
    w.anchor("regular", tuple(serve + Vector((-0.4, 0.15, 0.25))), 0.45)
    w.anchor("fans", tuple(face_w + Vector((-0.05, -0.3, -0.02))), 0.3)
    w.anchor("spray", tuple(MAN_AT + Vector((0.05, -0.1, 1.15))), 0.85)
    w.anchor("both", tuple((MAN_AT + WOMAN_AT) / 2 + Vector((0.05, 0.1, 1.15))), 0.8)


def _eval(obj, f):
    sc = bpy.context.scene
    sc.frame_set(f)
    return obj.matrix_world.translation.copy()


SHOTS = {}
