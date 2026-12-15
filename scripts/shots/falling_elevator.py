"""'Should You Jump In A Falling Elevator?' (falling_elevator): single set, one camera path (lib/world.py).

One elevator shaft, 15 floors (3 m each) in front of the light-blue cutaway backdrop. The car (2 x 1.8 m, 2.4 m
high, front wall removed so the camera can look in) drops from floor 15 until its safety brakes grab the guide rail
at "grab", then hangs at floor 4. Everything in the car rides on the "Car" empty. Cast from script.json roster
(tools/cast.py): the man rides the car, the woman waits on the floor-4 landing for the last shot.
Anchors follow the car, so the camera falls with it.
"""
import math
import random

import bpy
from mathutils import Euler, Vector

from lib import anim, common, fx, people, stage, xray
from shots import saw_stop as st
from shots import soda_tab as soda
from shots import stuck_ring as sr
from shots import tornado as tn

principled, box, ball, cyl, empty = st.principled, st.box, st.ball, st.cyl, st.empty
key, show = tn.key, tn.show

FLOOR_H = 3.0
TOP_Z = 14 * FLOOR_H              # floor 15
STOP_Z = 3 * FLOOR_H              # floor 4
CW, CD, CH = 1.0, 1.4, 2.4        # car half width, half depth, height (inside): a big hospital-size car
RAIL_X = CW + 0.12
MAN_LOCAL = Vector((0.05, 0.6, 0.0))


def car_z_fn(f_grab, total):
    """Car floor height per frame: already falling on frame 1, faster and faster, then the brakes stop it."""
    def z(f):
        if f <= f_grab:
            u = (f - 1 + 14) / (f_grab - 1 + 14)
            u0 = 14 / (f_grab - 1 + 14)
            k = (u ** 2 - u0 ** 2) / (1 - u0 ** 2)
            return TOP_Z - (TOP_Z - STOP_Z - 0.35) * k
        d = f - f_grab
        if d < 8:                                     # brakes bite: last 35 cm, then a small bounce
            return STOP_Z + 0.35 * (1 - d / 8) ** 2
        return STOP_Z + 0.025 * math.sin(min(d - 8, 12) / 12 * math.pi) * (1 if d < 20 else 0)
    return z


def text_box(name, text, loc, size, color, back, parent=None, pad=1.25):
    """Bold label on a rounded plate (speed readouts, speech bubble)."""
    t = sr.label(name, text, loc, size=size, color=color, strength=1.2)
    bpy.context.view_layer.update()
    lo = Vector(t.bound_box[0])
    hi = Vector(t.bound_box[6])
    w_ = (hi.x - lo.x) * t.scale.x * pad / 2 + size * 0.3
    h_ = size * 0.85
    c = t.matrix_world.translation + Vector(((lo.x + hi.x) / 2 * t.scale.x, 0.012, size * 0.35))
    plate = box(name + ".plate", c - Vector((w_, 0.006, h_)), c + Vector((w_, 0.012, h_)), back, bevel=size * 0.25)
    if parent:
        st.keep(t, parent)
        st.keep(plate, parent)
    return [t, plate]


def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot: w.word(word, shot=shot)          # noqa: E731
    roster = w.script.get("roster", {"male": "manuel", "female": "claudia"})
    f_grab = W("grab", 6)
    car_z = car_z_fn(f_grab, total)

    # ------------------------------------------------ light
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.35)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle = 2.4, math.radians(8)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-30))

    # ------------------------------------------------ the shaft (fixed)
    before = set(bpy.data.objects)
    back = stage.flat_material("ShaftBack", stage.LIGHT_BLUE)
    box("Backdrop", Vector((-14, CD + 1.6, -6)), Vector((14, CD + 1.7, TOP_Z + 14)), back)
    steel = principled("RailSteel", (0.36, 0.37, 0.4), metal=0.9, rough=0.35)
    for sx in (-1, 1):                                   # T-rails: blade along Y, facing the car
        box(f"Rail{sx}", Vector((sx * RAIL_X - 0.012, -0.035, -0.5)), Vector((sx * RAIL_X + 0.012, 0.035, TOP_Z + 6)), steel)
        box(f"RailFoot{sx}", Vector((sx * (RAIL_X + 0.04) - 0.06, -0.06, -0.5)),
            Vector((sx * (RAIL_X + 0.04) + 0.06, -0.045, TOP_Z + 6)), steel)
    concrete = principled("ShaftWall", (0.62, 0.66, 0.72), rough=0.85)
    box("ShaftRear", Vector((-1.4, CD + 0.35, -0.6)), Vector((1.4, CD + 0.45, TOP_Z + 6)), concrete)
    line_m = xray.glow("FloorLine", (1.0, 0.78, 0.05), strength=1.2, alpha=1.0)
    marks = []
    for k in range(15):
        z = k * FLOOR_H
        marks.append(box(f"FloorMark{k}", Vector((-1.38, CD + 0.33, z - 0.02)), Vector((1.38, CD + 0.35, z + 0.02)), line_m))
        marks.append(sr.label(f"FloorNo{k}", "G" if k == 0 else str(k + 1), Vector((-1.25, CD + 0.3, z + 0.12)),
                              size=0.32, color=(0.02, 0.05, 0.2), strength=1.0))
    pit = principled("Pit", (0.2, 0.2, 0.22), rough=0.9)
    box("PitFloor", Vector((-1.4, -1.4, -0.6)), Vector((1.4, CD + 0.4, -0.5)), pit)
    spring_m = principled("Buffer", (0.9, 0.75, 0.05), metal=0.3, rough=0.4)
    for sx in (-0.45, 0.45):
        cyl(f"Buffer{sx}", 0.12, 0.5, Vector((sx, 0, -0.25)), (0, 0, 1), spring_m)
    shaft = [o for o in bpy.data.objects if o not in before]

    # ------------------------------------------------ the car
    before = set(bpy.data.objects)
    car = empty("Car", (0, 0, 0))                # built at the origin, the fall is keyed at the end
    wall = principled("CarWall", (0.72, 0.73, 0.75), metal=0.85, rough=0.32)
    wood = principled("CarPanel", (0.42, 0.25, 0.13), rough=0.5)
    floor = principled("CarFloor", (0.12, 0.12, 0.13), rough=0.7)
    t = 0.04
    parts = [box("CarFloor", Vector((-CW - t, -CD - t, -0.1)), Vector((CW + t, CD + t, 0)), floor),
             box("CarRoof", Vector((-CW - t, -CD - t, CH)), Vector((CW + t, CD + t, CH + 0.12)), wall),
             box("CarBack", Vector((-CW - t, CD, 0)), Vector((CW + t, CD + t, CH)), wall),
             box("CarLeft", Vector((-CW - t, -CD, 0)), Vector((-CW, CD, CH)), wall),
             box("CarRight", Vector((CW, -CD, 0)), Vector((CW + t, CD, CH)), wall),
             box("CarPanel", Vector((-0.6, CD - 0.012, 0.25)), Vector((0.6, CD, 2.1)), wood),
             box("Handrail", Vector((-0.7, CD - 0.09, 0.92)), Vector((0.7, CD - 0.05, 0.96)), steel)]
    lamp = principled("CeilingLight", (1, 0.97, 0.9), emit=1.6)
    parts.append(box("CeilingLight", Vector((-0.5, -0.5, CH - 0.02)), Vector((0.5, 0.5, CH)), lamp))
    for o in parts:
        st.keep(o, car)
    inner = bpy.data.lights.new("CarLight", "AREA")
    inner.energy, inner.size, inner.color = 110, 1.2, (1.0, 0.95, 0.88)
    lo_ = bpy.data.objects.new("CarLight", inner)
    sc.collection.objects.link(lo_)
    lo_.location = (0, -0.2, CH - 0.05)
    st.keep(lo_, car)
    fill = bpy.data.lights.new("CarFill", "AREA")
    fill.energy, fill.size = 35, 1.5
    fo = bpy.data.objects.new("CarFill", fill)
    sc.collection.objects.link(fo)
    fo.location = (0.3, -CD - 0.8, 1.5)
    fo.rotation_euler = (math.radians(90), 0, 0)
    st.keep(fo, car)

    # floor display above the panel: the number counts down while it falls
    disp_m = principled("Display", (0.02, 0.02, 0.02), rough=0.4)
    st.keep(box("Display", Vector((-0.22, CD - 0.02, 2.14)), Vector((0.22, CD, 2.34)), disp_m), car)
    floor_at = lambda f: max(1, int((car_z(f) + 0.3) // FLOOR_H) + 1)      # noqa: E731
    spans, prev, f0 = [], floor_at(1), 1
    for f in range(2, total + 2):
        n = floor_at(min(f, total))
        if n != prev or f == total + 1:
            spans.append((prev, f0, f - 1))
            prev, f0 = n, f
    for n, a, b in spans:
        d = sr.label(f"Disp{n}.{a}", str(n), Vector((0, CD - 0.03, 2.18)), size=0.12, color=(1.0, 0.2, 0.05), strength=4.0)
        st.keep(d, car)
        show([d], a, b)

    # alarm panel on the right wall (as the camera looks in: +X), its bell button glows when pressed
    panel_m = principled("Panel", (0.55, 0.56, 0.6), metal=0.9, rough=0.25)
    st.keep(box("CallPanel", Vector((CW - 0.02, -0.75, 0.9)), Vector((CW, -0.45, 1.5)), panel_m), car)
    btn = xray.glow("AlarmBtn", (1.0, 0.05, 0.02), strength=0.4, alpha=1.0)
    alarm = cyl("AlarmButton", 0.035, 0.02, Vector((CW - 0.025, -0.6, 1.08)), (1, 0, 0), btn)
    st.keep(alarm, car)
    for i in range(6):
        st.keep(cyl(f"FloorBtn{i}", 0.022, 0.015, Vector((CW - 0.025, -0.66 + (i % 2) * 0.12, 1.2 + (i // 2) * 0.08)), (1, 0, 0),
                    principled(f"Btn{i}", (0.85, 0.85, 0.8), metal=0.6, rough=0.3)), car)
    front = []                                    # front wall + doors: only the landing shot sees them
    for sx in (-1, 1):
        front.append(box(f"Front{sx}", Vector((min(sx * 0.55, sx * (CW + t)), -CD - t, 0)),
                         Vector((max(sx * 0.55, sx * (CW + t)), -CD, CH)), wall))
    front.append(box("FrontTop", Vector((-0.55, -CD - t, 2.1)), Vector((0.55, -CD, CH)), wall))
    doors = [box(f"Door{sx}", Vector((min(0, sx * 0.55), -CD - 0.03, 0)), Vector((max(0, sx * 0.55), -CD - 0.01, 2.1)),
                 principled(f"DoorMat{sx}", (0.75, 0.76, 0.78), metal=0.95, rough=0.2)) for sx in (-1, 1)]
    for o in front + doors:
        st.keep(o, car)
    # the brakes: one safety gear per rail under the car, wedges either side of the blade
    gear_m = principled("Gear", (0.15, 0.15, 0.17), metal=0.8, rough=0.4)
    wedge_m = xray.glow("Wedge", (1.0, 0.1, 0.02), strength=0.3, alpha=1.0)
    wedges = []
    for sx in (-1, 1):
        st.keep(box(f"GearBack{sx}", Vector((sx * RAIL_X - 0.09, 0.1, -0.28)), Vector((sx * RAIL_X + 0.09, 0.16, -0.02)),
                    gear_m), car)
        for sy in (-1, 1):
            wdg = box(f"Wedge{sx}{sy}", Vector((sx * RAIL_X - 0.07, -0.03, -0.26)), Vector((sx * RAIL_X + 0.07, 0.03, -0.04)),
                      wedge_m)
            st.keep(wdg, car)
            wedges.append((wdg, sy))
    car_parts = [o for o in bpy.data.objects if o not in before]

    # ------------------------------------------------ the man, riding the car
    man = people.load(roster["male"], location=tuple(MAN_LOCAL))
    st.keep(man.root, car)
    base = man.root.location.copy()               # car space (the car is still at the origin)
    pm = people.Poser(man)
    down_l, down_r = pm.solve_down("l"), pm.solve_down("r")
    button = Vector((CW - 0.04, -0.6, 1.08))
    press_at, press_turn = Vector((CW - 0.52, -0.5, base.z)), math.radians(72)     # a step to the panel, turned to it
    man.root.location, man.root.rotation_euler.z = press_at, press_turn
    best = []
    for sd in ("r", "l"):
        rot = pm.solve_reach(sd, button)
        pm._set(f"upperarm_{sd}", rot)
        best.append(((pm._tip(sd) - button).length, sd, rot))
        pm._set(f"upperarm_{sd}", (0, 0, 0))
    _, side, reach = min(best)
    man.root.location, man.root.rotation_euler.z = base, 0.0
    print(f"[elevator] reach with {side}: {reach}, miss {min(best)[0]:.3f} m; down l {down_l} r {down_r}", flush=True)
    other = "l" if side == "r" else "r"
    down_side, down_other = (down_r, down_l) if side == "r" else (down_l, down_r)

    def stand(f, crouch=0.0, arms=(0, 0), head=(0, 0, 0)):
        """crouch 0..1 bends hips/knees (the root drops to keep the feet down); arms = forward swing degrees."""
        pm.pose(f, **{f"upperarm_{side}": (down_side[0] - arms[0], down_side[1], down_side[2]),
                      f"upperarm_{other}": (down_other[0] - arms[1], down_other[1], down_other[2]),
                      "lowerarm_l": (-25 - 30 * crouch, 0, 0), "lowerarm_r": (-25 - 30 * crouch, 0, 0),
                      "upperleg_l": (-70 * crouch, 0, 0), "upperleg_r": (-70 * crouch, 0, 0),
                      "lowerleg_l": (110 * crouch, 0, 0), "lowerleg_r": (110 * crouch, 0, 0),
                      "spine_02": (25 * crouch, 0, 0), "head": head})

    spot = {"at": base}

    def lift(f, dz):
        key(man.root, "location", f, spot["at"] + Vector((0, 0, dz)))

    def turn(f, deg):
        key(man.root, "rotation_euler", f, Euler((0, 0, math.radians(deg))))

    crouch_dz = -0.36
    # shot 1-2: crouched, ready to hop, already on frame 1; a determined nod on "Bold"
    f_bold, f_math = W("Bold", 2), W("math", 2)
    stand(1, 0.55, (25, 25), (12, 0, 0))
    lift(1, crouch_dz * 0.55)
    stand(W("jump", 1), 0.6, (35, 35), (8, 0, 0))
    lift(W("jump", 1), crouch_dz * 0.6)
    stand(f_bold, 0.6, (35, 35), (-4, 0, 0))
    stand(f_bold + 5, 0.6, (35, 35), (8, 0, 0))
    stand(f_math, 0.6, (35, 35), (4, 0, 0))
    lift(s[3][0] + 12, crouch_dz * 0.6)
    # shot 4: the perfect jump (a small hop) on "Jump"
    f_j = W("Jump", 4)
    for f, c, dz in ((f_j - 3, 0.7, crouch_dz * 0.7), (f_j + 3, 0.05, 0.28), (f_j + 9, 0.05, 0.3), (f_j + 14, 0.45, crouch_dz * 0.45),
                     (f_j + 20, 0.3, crouch_dz * 0.3)):
        stand(f, c, (60 if c < 0.2 else 25, 60 if c < 0.2 else 25), (0, 0, 0))
        lift(f, dz)
    # shot 5: jumps early, head into the ceiling
    f_e, f_ceil = W("early", 5), W("ceiling", 5)
    head_room = CH - man.height - 0.03
    for f, c, dz, hd in ((f_e - 6, 0.3, crouch_dz * 0.3, (0, 0, 0)), (f_e, 0.75, crouch_dz * 0.75, (10, 0, 0)),
                         (f_ceil - 2, 0.0, head_room, (-6, 0, 0)), (f_ceil + 1, 0.0, head_room, (14, 0, 0)),
                         (f_ceil + 9, 0.5, crouch_dz * 0.5, (20, 0, 8)), (s[5][1], 0.35, crouch_dz * 0.35, (6, 0, 4))):
        stand(f, c, (70 if c == 0 else 20, 80 if c == 0 else 20), hd)
        lift(f, dz)
    star_m = xray.glow("Star", (1.0, 0.85, 0.05), strength=2.0, alpha=1.0)
    stars = []
    head_top = MAN_LOCAL + Vector((0, -0.02, CH - 0.08))
    for i in range(5):
        a = i / 5 * 2 * math.pi
        o = ball(f"Star{i}", 0.035, head_top + Vector((0.2 * math.cos(a), 0.2 * math.sin(a) - 0.1, -0.05)), star_m, seg=10)
        st.keep(o, car)
        stars.append(o)
    bonk = sr.label("Bonk", "BONK!", Vector((0.05, -0.2, CH - 0.32)), size=0.16, color=(1.0, 0.85, 0.05), strength=2.5)
    st.keep(bonk, car)
    sr.pop_in(stars + [bonk], f_ceil, s[6][0] - 4)
    # shot 6: the brakes jolt him down
    stand(f_grab - 2, 0.3, (20, 20), (0, 0, 0))
    lift(f_grab - 2, crouch_dz * 0.3)
    stand(f_grab + 4, 0.65, (40, 40), (18, 0, 0))
    lift(f_grab + 4, crouch_dz * 0.65)
    stand(f_grab + 16, 0.1, (5, 5), (0, 0, 0))
    lift(f_grab + 16, crouch_dz * 0.1)
    # shot 7: presses the alarm calmly, a voice answers
    f_press, f_stay = W("press", 7), W("stay", 7)
    stand(s[7][0], 0.0, (5, 5), (0, 0, 0))
    lift(s[7][0], 0.0)
    turn(s[7][0], 0)
    spot["at"] = press_at
    stand(f_press - 10, 0.0, (5, 5), (0, 0, 0))
    lift(f_press - 10, 0.0)
    turn(f_press - 10, 72)
    pm.pose(f_press - 2, **{f"upperarm_{side}": reach, f"lowerarm_{side}": (0, 0, 0), "head": (6, 0, -30)})
    pm.pose(W("leave", 7) - 4, **{f"upperarm_{side}": reach, f"lowerarm_{side}": (0, 0, 0), "head": (6, 0, -30)})
    stand(W("leave", 7) + 6, 0.0, (5, 5), (0, 0, -8))
    em = next(n for n in btn.node_tree.nodes if n.type == "EMISSION")
    for f, v in ((1, 0.4), (f_press, 0.4), (f_press + 2, 6.0), (s[7][1], 6.0)):
        em.inputs["Strength"].default_value = v
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    bubble = text_box("Bubble", "Help is coming!", Vector((0.8, -0.6, 1.92)), 0.05, (0.02, 0.05, 0.2),
                      principled("BubbleMat", (1, 1, 1), rough=0.6, emit=0.6), parent=car)
    sr.pop_in(bubble, f_press + 12, s[8][0])
    # shot 8: tiny practice hops while the doors open on her
    f8 = s[8][0]
    stand(f8 - 8, 0.0, (5, 5), (0, 0, 0))
    lift(f8 - 8, 0.0)
    turn(f8 - 8, 72)
    spot["at"] = base
    lift(f8 + 4, 0.0)
    turn(f8 + 4, 0)
    for i, f in enumerate(range(W("go", 8) - 4, total, 7)):
        up = i % 2 == 1
        stand(f, 0.0 if up else 0.25, (30, 30), (0, 0, 0))
        lift(f, 0.07 if up else crouch_dz * 0.25)

    # ------------------------------------------------ floating coffee in the hook shot (the car falls faster than it)
    cup_m = principled("Cup", (0.95, 0.95, 0.93), rough=0.35)
    cof_m = principled("Coffee", (0.18, 0.08, 0.03), rough=0.1)
    cup = cyl("Cup", 0.045, 0.11, Vector((0.45, 0.1, 1.05)), (0, 0, 1), cup_m)
    st.keep(cup, car)
    cup.rotation_mode = "XYZ"
    anim.keys(cup, "location", [(1, (0.45, 0.1, 1.05)), (s[3][0], (0.38, 0.05, 1.75))])
    anim.keys(cup, "rotation_euler", [(1, (0.3, 0.1, 0)), (s[3][0], (2.4, 0.6, 0.5))])
    rnd = random.Random(5)
    blobs = []
    for i in range(14):
        p0 = Vector((0.45 + rnd.uniform(-0.03, 0.03), 0.1 + rnd.uniform(-0.03, 0.03), 1.1))
        p1 = p0 + Vector((rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.1), rnd.uniform(0.25, 0.75)))
        b = ball(f"Drop{i}", rnd.uniform(0.012, 0.028), p0, cof_m, seg=12)
        st.keep(b, car)
        anim.keys(b, "location", [(1, tuple(p0)), (s[3][0], tuple(p1))])
        blobs.append(b)
    show([cup] + blobs, None, s[5][0])

    # ------------------------------------------------ cutaway graphics: height, speed, sad confetti
    bar_m = xray.glow("Height", (1.0, 0.78, 0.05), strength=1.6, alpha=1.0)
    hbar = sr.straight_arrow("HeightBar", Vector((-1.55, -0.3, TOP_Z)), Vector((-1.55, -0.3, 0.0)), bar_m, thick=0.06)
    hlab = sr.label("FifteenFloors", "15 FLOORS", Vector((-1.45, -0.4, TOP_Z - 2.5)), size=0.36)
    f_fif = W("fifteen", 3)
    sr.pop_in(hbar + [hlab], f_fif, s[5][0])
    red_plate = principled("SpeedPlate", (0.85, 0.05, 0.03), rough=0.5, emit=0.5)
    sp72 = text_box("Speed72", "72 MPH", Vector((CW + 0.45, -0.4, 2.1)), 0.28, (1, 1, 1), red_plate, parent=car)
    sp65 = text_box("Speed65", "65 MPH", Vector((CW + 0.45, -0.4, 2.1)), 0.28, (1, 1, 1),
                    principled("SpeedPlate2", (0.95, 0.45, 0.02), rough=0.5, emit=0.5), parent=car)
    f_72, f_65 = W("seventy", 3), W("sixty", 4)
    sr.pop_in(sp72, f_72, f_65 - 1)
    sr.pop_in(sp65, f_65, s[5][0])
    conf = []
    rnd = random.Random(8)
    cols = [(1, 0.2, 0.3), (0.2, 0.6, 1), (1, 0.85, 0.1), (0.3, 0.9, 0.4)]
    f_con = W("Congratulations", 4)
    for i in range(40):
        o = box(f"Conf{i}", Vector((-0.02, -0.002, -0.012)), Vector((0.02, 0.002, 0.012)),
                principled(f"ConfM{i % 4}", cols[i % 4], rough=0.5, emit=0.4))
        st.keep(o, car)
        p0 = Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.9, 0.5), CH - 0.1))
        p1 = p0 + Vector((rnd.uniform(-0.1, 0.1), 0, -rnd.uniform(0.8, 1.5)))
        o.location = p0
        anim.keys(o, "location", [(f_con, tuple(p0)), (s[5][0] + 4, tuple(p1))])
        anim.keys(o, "rotation_euler", [(f_con, (0, 0, 0)), (s[5][0] + 4, (rnd.uniform(2, 6), rnd.uniform(2, 6), 0))])
        conf.append(o)
    show(conf, f_con, s[5][0])

    # ------------------------------------------------ the brakes grab: wedges squeeze the rail, sparks
    for wdg, sy in wedges:
        y0, y1 = sy * 0.07, sy * 0.037
        b0 = Vector(wdg.location)
        anim.keys(wdg, "location", [(1, tuple(b0 + Vector((0, y0, 0)))), (f_grab - 2, tuple(b0 + Vector((0, y0, 0)))),
                                    (f_grab + 2, tuple(b0 + Vector((0, y1, 0.06))))])
    em_w = next(n for n in wedge_m.node_tree.nodes if n.type == "EMISSION")
    for f, v in ((1, 0.3), (f_grab - 2, 0.3), (f_grab + 1, 5.0), (f_grab + 30, 1.0)):
        em_w.inputs["Strength"].default_value = v
        em_w.inputs["Strength"].keyframe_insert("default_value", frame=f)
    spark_m = xray.glow("Spark", (1.0, 0.6, 0.1), strength=8.0, alpha=1.0)
    rnd = random.Random(3)
    sparks = []
    for i in range(60):
        sx = -1 if i % 2 else 1
        start = f_grab - 4 + rnd.randint(0, 12)
        p0 = Vector((sx * RAIL_X, rnd.uniform(-0.04, 0.04), car_z(start) - 0.15))
        v = Vector((sx * rnd.uniform(0.05, 0.5), rnd.uniform(-0.6, -0.1), rnd.uniform(-0.2, 0.5)))
        o = ball(f"Spark{i}", rnd.uniform(0.006, 0.012), p0, spark_m, seg=8)
        dur = rnd.randint(6, 12)
        anim.keys(o, "location", [(start, tuple(p0)), (start + dur, tuple(p0 + v + Vector((0, 0, -0.4))))])
        show([o], start, start + dur)
        sparks.append(o)
    blab = sr.label("Brakes", "BACKUP BRAKES", Vector((-RAIL_X, -0.35, -0.55)), size=0.075)
    st.keep(blab, car)
    barrow = sr.straight_arrow("BrakeArrow", Vector((-RAIL_X + 0.25, -0.3, -0.5)), Vector((-RAIL_X + 0.05, -0.2, -0.2)),
                               bar_m, thick=0.02)
    for o in barrow:
        st.keep(o, car)
    sr.pop_in([blab] + barrow, W("brakes", 6), s[7][0])
    squeeze = []
    for sy in (-1, 1):                               # yellow arrows: the wedges squeeze the rail
        squeeze += sr.straight_arrow(f"Squeeze{sy}", Vector((-RAIL_X, sy * 0.3, -0.15)), Vector((-RAIL_X, sy * 0.1, -0.15)),
                                     bar_m, thick=0.025)
    for o in squeeze:
        st.keep(o, car)
    sr.pop_in(squeeze, f_grab - 3, s[7][0])

    # ------------------------------------------------ the floor-4 landing (last shot)
    before = set(bpy.data.objects)
    hall_wall = principled("HallWall", (0.86, 0.84, 0.8), rough=0.8)
    hall_floor = principled("HallFloor", (0.55, 0.5, 0.45), rough=0.5)
    z0 = STOP_Z
    box("HallFloor", Vector((-4, -6, z0 - 0.1)), Vector((4, -CD - 0.05, z0)), hall_floor)
    for sx in (-1, 1):
        box(f"HallWall{sx}", Vector((min(sx * 0.6, sx * 4), -CD - 0.2, z0)), Vector((max(sx * 0.6, sx * 4), -CD - 0.08, z0 + 3)),
            hall_wall)
    box("HallLintel", Vector((-0.6, -CD - 0.2, z0 + 2.15)), Vector((0.6, -CD - 0.08, z0 + 3)), hall_wall)
    box("HallCeiling", Vector((-4, -6, z0 + 3)), Vector((4, -CD - 0.08, z0 + 3.1)), hall_wall)
    hl = bpy.data.lights.new("HallLight", "AREA")
    hl.energy, hl.size = 120, 2.0
    ho = bpy.data.objects.new("HallLight", hl)
    sc.collection.objects.link(ho)
    ho.location = (0.5, -2.8, z0 + 2.9)
    woman = people.load(roster["female"], location=(0.25, -CD - 1.3, z0), rot_z=math.pi)
    if woman.rig:
        pw = people.Poser(woman)
        dl, dr = pw.solve_down("l"), pw.solve_down("r")
        pw.pose(1, upperarm_l=dl, upperarm_r=dr, lowerarm_l=(-20, 0, 0), lowerarm_r=(-20, 0, 0))
        pw.pose(f8 + 10, upperarm_l=dl, upperarm_r=dr, head=(0, 0, 0))
        pw.pose(f8 + 22, upperarm_l=dl, upperarm_r=dr, head=(-8, 6, 10))
    landing = [o for o in bpy.data.objects if o not in before]
    for i, d in enumerate(doors):
        sx = -1 if i == 0 else 1
        anim.keys(d, "location", [(1, (0, 0, 0)), (f8 - 2, (0, 0, 0)), (f8 + 16, (sx * 0.52, 0, 0))])

    # ------------------------------------------------ the fall (keyed after everything is parented)
    for f in range(1, total + 1):                   # every frame, like the camera (no drift = no false blur)
        key(car, "location", f, Vector((0, 0, car_z(f))))
    anim.set_interpolation(car, "LINEAR")

    # ------------------------------------------------ visibility per place
    soda.hide_sets([(front + doors, [(s[8][0] - 14, total)]),
                    (landing, [(s[8][0] - 14, total)]),
                    ([o for o in marks], [(s[3][0] - 10, s[5][0] + 8), (s[6][0] - 10, s[7][0] + 8)])], total)

    # ------------------------------------------------ camera anchors (follow the falling car)
    def on_car(local):
        return lambda f: (Vector((0, 0, car_z(f))) + Vector(local))

    w.anchor("hook", on_car(MAN_LOCAL + Vector((0.15, -0.3, 1.15))), 0.4)
    head = man.rig and people.Person.bone(man, "head")

    def face_at(f):
        bpy.context.scene.frame_set(f)
        return man.rig.matrix_world @ head.head + Vector((0, -0.04, 0.06))
    w.anchor("face", face_at, 0.2)
    w.anchor("shaft", on_car((0, 0, 0.4)), 2.6)
    w.anchor("car", on_car((0, 0, 1.1)), 1.6)
    w.anchor("ceiling", on_car(MAN_LOCAL + Vector((0, -0.1, 1.75))), 0.55)
    w.anchor("brake", on_car((-RAIL_X, -0.05, -0.2)), 0.36)
    w.anchor("alarm", on_car((CW - 0.3, -0.45, 1.3)), 0.36)
    w.anchor("door", lambda f: Vector((0.0, -CD, STOP_Z + 1.15)), 1.1)
    sc.view_settings.exposure = -0.3


SHOTS = {}
