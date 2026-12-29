"""The film: videos/dust_wall in Unreal. SET=town|desert SHOTS=1,2 STEP=12 (every 12th frame, for checking) ue.sh -r dust_wall.py 900 -> videos/dust_wall/frames_unreal/shotNN (STEP: renders/metahuman/town/check/shotNN)"""
import sys, os, json, math, random, time; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
os.environ["FILM"] = "D:/AI/Blender-Shorts/unreal/scripts/dust_wall.py"
import unreal, town, dustfx, wear, moves, mh, pose; from town import V, R, E, LV; from pose import ease
ROOT = "D:/AI/Blender-Shorts/"; SET = os.environ.get("SET", "town"); STEP = int(os.environ.get("STEP", "1")); FPS = 24; EV = 1.4; GZ = 2.6; FN = unreal.FrameNumber; A = unreal.EditorAssetLibrary; ML = unreal.MaterialEditingLibrary; st = {}; T0 = time.time(); TL = {s["shot"]: s["frames"] for s in json.load(open(ROOT + "videos/dust_wall/timeline.json", encoding="utf-8"))["shots"]}; TL[16] = 1
HE, SHE = "hero", "heroine"; BODY = {w: f"/Game/Cast/{w}/Body/SKM_{w}_BodyMesh" for w in (HE, SHE)}; AN = "/Game/CitySampleCrowd/Character/Anims/Loco/"
MV = dict(run=lambda w: (f"/Game/Moves/run_{w}", None), idle=lambda w: (AN + dict(hero="MTN_Set/MTN_N_Idle_C", heroine="FTN_Set/FTN_N_Idle_VarA")[w], 1), quick=lambda w: (AN + dict(hero="MTN_N_WalkQuickly_F", heroine="FTN_Set/FTN_N_Walk_F_Quickly")[w], 1))
sin = math.sin
def shake(s, k=1.0): return V(0, (1.1 * sin(s * 41) + .7 * sin(s * 67)) * k, (1.2 * sin(s * 53 + 1) + .5 * sin(s * 31)) * k)
def breath(t, P, k=1): P.turn("spine_04", (1, 0, 0), 2.2 * k * sin(t * 9)); [P.turn("clavicle_" + s, (0, 1, 0), (-1 if s == "l" else 1) * 2.5 * k * sin(t * 9)) for s in "lr"]
def path(x0, y, v, yaw=90, sway=0): return lambda s: (x0 - v * s, y + sway * sin(s * 5), yaw)
def on(q, d, t): return q if t <= 0 else d
MOUTH = dict(hero=(0, 13.5, 0), heroine=(0, 12.5, 0))
def cover(P, w, s, k, eyes=False):
    """a hand over nose and mouth (or over the eyes)"""
    side = 1 if s == "l" else -1; z = 13 if eyes else 3; T = P.at("head", (side * (12 if eyes else 8), 15.5 if eyes else 14.5, z - 8)); P.reach(s, T, fingers=(-side, .10, .75), palm=(-side * .12, -1, 0), w=k, elbow=(side * .25, .15, -1)); P.curl(s, 14 * k)
# ---------------------------------------------------------------- what they do
def e1h(t, P): breath(t, P); P.twist(ease(t, (0, 34), (.25, 34), (.85, 0))); P.headyaw(ease(t, (0, 38), (.25, 38), (.75, 0))); P.nod(ease(t, (0, -10), (.8, 2)))
def e1w(t, P): breath(t, P); P.twist(ease(t, (0, 25), (1.3, 25), (1.9, 0))); P.headyaw(ease(t, (0, 45), (1.2, 45), (1.8, -8))); k = ease(t, (1.4, 0), (2.0, 1)); P.reach("r", P.at("spine_05", (-22, 24, 8)), (.2, .3, 1), (.5, 1, 0), k); P.curl("r", 12 * k)
def e4h(t, P):
    P.bend(30 + 5 * sin(t * 9)); P.nod(-26); breath(t, P, 1.6); P.tilt(6 * sin(t * 4.5)); P.reach("r", P.at("spine_01", (-15, 13, 5)), (.85, .45, -.2), (.6, -.8, 0), 1, (-.6, -.8, -.4)); P.curl("r", 10); P.reach("l", P.at("spine_05", (30, 38 + 4 * sin(t * 7), -20)), (0, 1, .1), (-1, 0, 0), 1)
def e4w(t, P): P.bend(10); P.twist(-38); P.headyaw(ease(t, (0, -45), (.9, -45), (1.3, -10), (1.9, -40))); P.reach("r", P.at("spine_05", (-32, -30 + 4 * sin(t * 7), -12)), (0, -1, -.1), (1, 0, 0), 1, (-1, 0, -.4)); P.curl("r", 38)
def e6w(t, P): P.twist(ease(t, (0, 0), (.45, -42), (3, -46))); P.headyaw(ease(t, (0, 0), (.45, -48), (1.05, -50), (1.35, -20), (3, -15))); k = ease(t, (.6, 0), (1.0, 1)); P.reach("l", P.at("spine_05", (14, 30, 22)), (.1, .1, 1), (0, 1, 0), k); P.curl("l", 10 * k)
def e6h(t, P): P.bend(8); k = ease(t, (.8, 0), (1.2, 1)); P.reach("r", P.at("head", (-14, 24, 6)), (.7, .1, .7), (0, 1, 0), k); P.nod(14 * k)
def e7h(t, P):
    c = max(0, sin(max(0, t - .15) * 10.5)) ** 2 * (1 if t < 1.35 else .4); P.bend(14 + 13 * c); P.nod(6 + 9 * c); breath(t, P); T = P.at("head", (-3, 19, -4)); P.reach("r", T, (.8, -.1, .5), (.35, -1, .1), 1, (-.35, .1, -1)); P.curl("r", 62)
def e7w(t, P): P.bend(12); P.headyaw(20 * sin(t * 2.2)); cover(P, SHE, "r", 1)
def e8h(t, P): k = ease(t, (.1, 0), (.95, 1)); P.nod(5); P.headyaw(-8); P.bend(6 * k); T = P.at("spine_05", (-9, 61 + 1.5 * sin(t * 6), 15 + sin(t * 4))); P.reach("r", T, (.05, 1, .35), (0, .35, -1), k, (-.5, -.2, -1)); P.turn("neck_01", (1, 0, 0), -3 * k)
def e9h(t, P): P.nod(-16); P.headyaw(ease(t, (0, 0), (1.0, 0), (1.5, 26), (2.4, 26)))
def e9w(t, P): P.nod(-18); k = ease(t, (.7, 0), (1.2, 1)); P.reach("r", P.at("spine_05", (-16, 48, 26)), (0, 1, .5), (.6, 0, -.6), k); P.curl("r", 10)
def e10h(t, P): k = ease(t, (1.45, 0), (1.8, 1)); P.bend(-7 * k); P.nod(-12 + 8 * k); P.reach("r", P.at("spine_05", (-26, 26, 20)), (.1, .1, 1), (0, 1, 0), k); breath(t, P, k)
def e10w(t, P): k = ease(t, (1.5, 0), (1.95, 1)); P.nod(-14 + 8 * k); P.bend(-5 * k); [P.reach(s, P.at("head", (d * 13, 10, 2)), (-d * .3, 0, 1), (-d, 0, 0), k) for s, d in (("l", 1), ("r", -1))]
def e11(t, P): k = ease(t, (.15, 0), (.5, 1), (1.0, 1), (1.6, .15)); P.bend(-9 * k); P.nod(-5 * k); [P.reach(s, P.at("spine_05", (d * 21, 31, 24)), (0, .1, 1), (-d * .2, 1, 0), k) for s, d in (("l", 1), ("r", -1))]
def e12(s): 
    def f(t, P): P.bend(20); P.nod(-6); cover(P, HE, s, ease(t, (.5, 1), (.75, 0))) if s == "l" else P.reach("r", P.at("spine_05", (-14, 50, -14)), (0, 1, .2), (1, 0, 0), ease(t, (.35, 0), (.65, 1)))
    return f
def e13w(t, P): breath(t, P, .6); k = ease(t, (.75, 0), (1.25, 1)); P.bend(12 * k); P.nod(12 * k); cover(P, SHE, "r", k); cover(P, SHE, "l", ease(t, (2.0, 0), (2.4, 1)), True); P.headyaw(9 * sin(t * 1.7) * k)
def e13h(t, P):
    k = ease(t, (.85, 0), (1.35, 1), (3.0, 1), (3.12, .0)); hit = ease(t, (2.98, 0), (3.06, 1), (3.5, 0)); P.bend(12 * k - 20 * hit); P.nod(10 * k - 26 * hit); cover(P, HE, "r", k); cover(P, HE, "l", ease(t, (2.1, 0), (2.5, 1), (3.0, 1), (3.12, 0)), True)
    p = ease(t, (3.3, 0), (3.65, 1)); T = P.at("spine_05", (15 + 7 * max(0, sin((t - 3.6) * 13)) * (t > 3.6), 42, 8)); P.reach("l", T, (-.1, .55, 1), (-1, 0, 0), p); P.headyaw(-6 * p); P.tilt(-9 * p)
def e14(d): return lambda t, P: (breath(t, P, .5), P.bend(ease(t, (0, 12), (1.0, -4))), P.nod(ease(t, (0, 16 if d > 0 else 5), (.95, -15))), P.headyaw(d * ease(t, (0, 0), (1.2, 0), (1.7, 16))), [P.reach(s, P.at("spine_05", (q * 30, 24, -16 + ease(t, (.7, 0), (1.3, 14)))), (q * .35, .9, .2), (0, 0, 1), ease(t, (.5, 0), (1.2, 1))) for s, q in (("l", 1), ("r", -1))] if d < 0 else None)
def e15h(t, P): j = ease(t, (.02, 0), (.1, 1), (.5, 0)); breath(t, P, .5); P.nod(ease(t, (0, -12), (.12, -4), (.8, 3), (1.25, 3), (1.75, -12)) - 4 * j); P.headyaw(ease(t, (1.2, 0), (1.8, 22))); P.twist(ease(t, (1.2, 0), (1.8, 14)))
def e15w(t, P): P.nod(ease(t, (0, -14), (.5, -14), (.9, 6))); [P.reach(s, P.at("head", (d * 9, 13, 14)), (-d, .1, .2), (0, 0, 1), ease(t, (.45, 0), (.85, 1))) for s, d in (("l", 1), ("r", -1))]
def e16h(t, P): breath(t, P); P.twist(-14); P.nod(-3); P.tilt(4)
# ---------------------------------------------------------------- the shots. s = seconds in the shot
L0 = dict(Haze=1, CenY=-450, SkyDist=300000); lerp = lambda a, b, s, n: a + (b - a) * min(1, max(0, s / n)); F = {}
def shot(n, set_, people, cam, look, focal, stop, dust, near=8, focus=None, **k): F[n] = dict(set=set_, people=people, cam=cam, look=look, focal=focal, stop=stop, dust=dust, near=near, focus=focus, **k)
al, te, sh = "alarm", "terror", "shout"
shot(1, "town", {HE: ("idle", 3, [(0, al, .9), (.5, al, 1), (.95, te, .8), (3.2, te, 1)], e1h, path(600, -478, 0)), SHE: ("idle", 8, [(0, al, 1), (1.6, al, 1), (2.1, te, 1), (3.2, te, 1)], e1w, path(715, -392, 0))},
     lambda s: V(408 + 14 * s, -455, 150 + 2 * s) + shake(s, .5), lambda s: V(640, -457, 190 - 3 * s), 24, 5.6, lambda s: dict(Front=lerp(36000, 20000, s, 3), Height=36000, Wild=1.9), focus=lambda s: V(600, -478, 172))
shot(2, "town", {HE: ("run", 0, [(0, te, 1), (.4, sh, 1), (1.3, te, 1)], None, path(2300, -500, 560)), SHE: ("run", .5, [(0, te, 1), (.6, sh, .8), (1.3, te, 1)], None, path(2360, -400, 560))},
     lambda s: V(2300 - 560 * s - 400 + 30 * s, -452, 112) + shake(s, 2), lambda s: V(2320 - 560 * s, -452, 160), 27, 5.6, lambda s: dict(Front=lerp(9500, 5600, s, 1.25), Height=26000), focus=lambda s: V(2300 - 560 * s, -500, 160))
shot(3, "town", {HE: ("run", .2, [(0, te, 1), (2, sh, 1)], None, path(2350, -500, 540)), SHE: ("run", .7, [(0, sh, 1), (2, te, 1)], None, path(2230, -390, 540))},
     lambda s: V(330, -600, 205 - 12 * s) + shake(s, .8), lambda s: V(2000, -470, 430 - 30 * s), 29, 8, lambda s: dict(Front=lerp(11500, 2650, s, 1.8), Height=24000), focus=lambda s: V(1800 - 540 * s, -500, 130))
shot(4, "town", {HE: ("quick", .3, [(0, "gasp", 1), (2, "gasp", 1)], e4h, path(1700, -500, 207), dict(rate=.85)), SHE: ("quick", .8, [(0, sh, .8), (.8, te, 1), (1.2, sh, 1), (2, te, 1)], e4w, path(1622, -428, 207))},
     lambda s: V(1340 - 190 * s, -470, 128) + shake(s, 1), lambda s: V(1660 - 200 * s, -466, 146), 28, 5.6, lambda s: dict(Front=lerp(5200, 3300, s, 1.9), Height=24000), focus=lambda s: V(1690 - 200 * s, -500, 150))
shot(5, "town", {HE: ("run", .1, [(0, te, .9), (1, al, 1), (2, te, 1)], lambda t, P: P.headyaw(ease(t, (.5, 0), (.8, 50), (1.2, 50), (1.5, 0))), path(2350, -492, 500)), SHE: ("run", .55, [(0, te, 1), (2, te, 1)], None, path(2390, -404, 500))},
     lambda s: V(2350 - 500 * s - 235 + 12 * s, -452, 150) + shake(s, 1.6), lambda s: V(2350 - 500 * s, -454, 163), 23, 4, lambda s: dict(Front=2350 - 500 * s + lerp(3300, 650, s, 1.8), Height=24000, Warm=lerp(0, .95, s - .4, 1.2)), focus=lambda s: V(2350 - 500 * s, -480, 168))
shot(6, "town", {SHE: ("quick", 0, [(0, al, 1), (.45, te, 1), (.75, sh, 1), (1.3, sh, 1), (2, "shut", 1)], e6w, path(1500, -440, 207)), HE: ("quick", .7, [(0, te, 1), (1, al, 1), (2, "shut", 1)], e6h, path(1585, -520, 207), dict(rate=.85))},
     lambda s: V(1500 - 207 * s - 190 + 20 * s, -492, 138) + shake(s, 1.3), lambda s: V(1500 - 207 * s, -468, 152), 24, 4, lambda s: dict(Front=1500 - 207 * s + ease(s, (0, 900), (1.0, 120), (1.85, -900)), Dens=.0035, Height=24000, Warm=lerp(.95, 1, s, 1), Depth=2200), focus=lambda s: V(1500 - 207 * s, -440, 150))
shot(7, "town", {HE: ("idle", 5, [(0, "cough", 1), (1.3, "squint", 1), (2, "cough", .8)], e7h, path(900, -464, 0)), SHE: ("idle", 9, [(0, "squint", 1), (2, "shut", 1)], e7w, path(1010, -392, 0))},
     lambda s: V(756 + 8 * s, -440, 157) + shake(s, .4), lambda s: V(900, -444, 160), 23, 5.6, lambda s: dict(Front=-2300, Dens=.0046, Depth=2300, Height=24000, Gloom=.55), focus=lambda s: V(895, -470, 160))
shot(8, "town", {HE: ("idle", 12, [(0, "squint", .7), (.9, "squint", 1), (1.3, "stare", 1), (2.2, "stare", .9)], e8h, path(900, -470, 0))},
     lambda s: V(873 - 3 * s, -352, 163), lambda s: V(873 - 3 * s, -470, 161), 20, 5.6, lambda s: dict(Front=-2300, Dens=.0068, Depth=2300, Height=24000, Gloom=.6, HandX=862, HandK=ease(s, (.5, 3), (1.3, 26))), focus=lambda s: V(893, -462, 168))
D0 = dict(Haze=1, CenY=0, SkyDist=300000, Storm=1, Height=45000, Wild=2.6)
def fl(s, *ts): return sum(max(0, 1 - (s - t) / .28) * (s >= t) * (1 if int((s - t) * 24) % 3 != 1 else .35) for t in ts)
shot(9, "desert", {HE: ("idle", 2, [(0, al, .7), (3, al, .8)], e9h, lambda s: (0, 42, -90)), SHE: ("idle", 6, [(0, al, .7), (3, al, 1)], e9w, lambda s: (6, -44, -90))},
     lambda s: V(-400 + 26 * s, 0, 128), lambda s: V(400, 0, 262 - 4 * s), 24, 8, lambda s: dict(Front=1.2e6, Rad=1000, Flash=fl(s, .45, .62, 1.55)), focus=lambda s: V(0, 0, 150))
shot(10, "desert", {HE: ("idle", 14, [(0, al, .7), (1.5, te, 1), (4, te, 1)], e10h, lambda s: (0, 74, -90)), SHE: ("idle", 17, [(0, al, .7), (1.5, te, 1), (4, te, 1)], e10w, lambda s: (6, -72, -90))},
     lambda s: V(-300 + 10 * s, 0, 142) + shake(max(0, s - 1.5), .7), lambda s: V(400, 0, ease(s, (0, 252), (1.5, 190), (2.4, 200), (3.7, 262))), 24, 8, lambda s: (lambda f: dict(Front=f, Rad=800000 - f, Down=ease(s, (.45, .05), (1.45, 1)), Flash=fl(s, .1), Dens=ease(s, (2.3, .0006), (3.2, .0012), (3.7, .0024)), Height=ease(s, (1.5, 14000), (2.4, 45000)), Wild=ease(s, (1.5, 3), (2.2, 5.5), (3.0, 5), (3.7, 2.4))))(ease(s, (1.4, 795000), (2.3, 330000), (3.7, 9000))), focus=lambda s: V(0, 0, 150))
shot(11, "desert", {HE: ("idle", 20, [(0, te, 1), (.55, "shut", 1), (1.15, "shut", .9), (1.4, "stare", 1), (2.4, "stare", 1)], e11, lambda s: (0, 42, 90)), SHE: ("idle", 23, [(0, sh, .8), (.5, "shut", 1), (1.25, "shut", .9), (1.5, "stare", 1), (2.4, "stare", 1)], e11, lambda s: (8, -42, 90))},
     lambda s: V(-222 + 12 * s, 0, 150) + shake(s, 1.8 * max(0, 1.1 - s)), lambda s: V(0, 0, 160), 23, 5.6, lambda s: dict(Haze=1, Storm=0, Wild=1, CenY=0, Front=ease(s, (0, 900), (.6, -500), (1.0, -1500), (2.2, -2300)), Dens=ease(s, (0, .0035), (.8, .0052), (1.4, .0030)), Depth=2600, Height=24000), focus=lambda s: V(-10, 0, 160))
def run12(dx, lag):
    def f(s):
        s -= lag; a = V(5080 + dx, 1290, 0); b = V(4752, 1500, 0); c = V(4748, 1900, 0); k = s / 1.0
        if k < 1: p = a + (b - a) * k; y = math.degrees(math.atan2(b.y - a.y, b.x - a.x)) - 90
        else: p = b + (c - b) * min(1, (k - 1) / .9); y = 0
        y0 = math.degrees(math.atan2(b.y - a.y, b.x - a.x)) - 90; y = y0 + (0 - y0) * ease(k, (.75, 0), (1.1, 1)); return p.x, p.y, y
    return f
shot(12, "town", {SHE: ("run", 0, [(0, te, 1), (1, sh, 1), (3, te, 1)], e12("r"), run12(-40, 0)), HE: ("run", .5, [(0, "squint", 1), (.6, te, 1), (3, te, 1)], e12("l"), run12(60, .16))},
     lambda s: V(4430 + 22 * s, 1235, 150) + shake(s, 1 + 3 * (1.5 < s < 1.9)), lambda s: V(4790 - 18 * s, 1560, 150), 22, 8, lambda s: dict(CenY=1300, Front=ease(s, (0, 5250), (1.4, 4850), (1.75, 4200), (2.8, 3700)), Dens=ease(s, (0, .0030), (1.5, .0040), (1.95, .0085), (2.7, .0060)), Depth=3200, Height=24000, Warm=.3, Lum=ease(s, (1.3, .22), (1.8, .5))), ev=3.7, door=True, focus=lambda s: V(4790, 1480, 150))
shot(13, "town", {SHE: ("quick", .2, [(0, "squint", 1), (1.1, "shut", 1), (5, "shut", 1)], e13w, lambda s: (1165 - 110 * min(s, 2.75), -832, 90), dict(rate=.53, hold=2.75)), HE: ("quick", .716, [(0, "squint", 1), (1.1, "shut", 1), (2.95, "shut", 1), (3.1, al, 1), (3.55, "stare", .9), (4.0, "squint", .4), (5, "squint", .4)], e13h, lambda s: (1070 - 110 * s if s < 3.02 else ease(s, (3.02, 738), (3.2, 757), (5, 755)), -873, 90), dict(rate=.45, hold=3.02))},
     lambda s: V(545 + 8 * s, -650 - 4 * s, 152) + shake(s, .4), lambda s: V(ease(s, (0, 820), (2.6, 752), (5, 742)), -874, 157), 20, 5.6, lambda s: dict(Front=-2600, Dens=.0016, Depth=4200, Height=24000, Gloom=.85), focus=lambda s: V(ease(s, (0, 1040), (3, 745)), -870, 160))
shot(14, "town", {HE: ("idle", 25, [(0, "shut", .8), (.5, "squint", .6), (1.0, "smile", .8), (2.2, "smile", 1)], e14(1), path(640, -478, 0)), SHE: ("idle", 12, [(0, "shut", 1), (.6, "squint", .5), (1.15, "smile", 1), (2.2, "smile", 1)], e14(-1), path(655, -392, 0))},
     lambda s: V(412 + 8 * s, -436, 158), lambda s: V(640, -438, 170), 23, 5.6, lambda s: dict(Front=-2600, Dens=ease(s, (0, .0022), (1.2, .00030)), Depth=ease(s, (0, 4500), (1.2, 30000)), Height=24000, Gloom=ease(s, (0, .9), (1.3, .35)), Haze=0), focus=lambda s: V(640, -470, 168), rain=.9)
shot(15, "town", {HE: ("idle", 27, [(0, "smile", 1), (.08, "smile", 1), (.2, "shut", .9), (.55, "stare", .9), (1.2, "stare", .9), (1.55, "lookup", 1), (2.4, "lookup", 1)], e15h, path(600, -478, 0)), SHE: ("idle", 14, [(0, "smile", 1), (.4, "smile", .8), (.7, "squint", 1), (2.4, "squint", 1)], e15w, path(700, -392, 0))},
     lambda s: V(418 + 12 * s, -455, 153 + 2 * s), lambda s: V(620, -462, 177 + ease(s, (1.2, 0), (2.1, 9))), 25, 5.6, lambda s: dict(Front=-2600, Dens=.00030, Depth=30000, Height=24000, Gloom=.35, Haze=0), focus=lambda s: V(592, -478, 170), rain=0, mud=True)
shot(16, "town", {HE: ("idle", 3, [(0, sh, .85), (1, sh, .85)], e16h, path(600, -484, 0)), SHE: ("run", .5, [(0, sh, 1), (1, sh, 1)], None, path(830, -392, 0))},
     lambda s: V(478, -470, 158), lambda s: V(600, -468, 181), 25, 8, lambda s: dict(Front=15500, Height=24000, T=6), focus=lambda s: V(595, -484, 176))
X0 = 1300
for n in (1, 7, 8, 14, 15, 16):
    f = F[n]; f["people"] = {w: (*v[:4], (lambda s, p=v[4]: (lambda q: (q[0] + X0, *q[1:]))(p(s))), *v[5:]) for w, v in f["people"].items()}
    for k in ("cam", "look", "focus"): f[k] = lambda s, g=f[k]: g(s) + V(X0, 0, 0)
    f["dust"] = lambda s, g=f["dust"]: (lambda d: {**d, "Front": d["Front"] + X0, **({"HandX": d["HandX"] + X0} if "HandX" in d else {})})(g(s)); f["x"] = X0
# ---------------------------------------------------------------- building it
def keys(ch, ks): [ch.add_key(FN(int(f)), float(v)) for f, v in ks]
def mover(q, a, fn, n, step=1):
    b = q.add_possessable(a); s = b.add_track(unreal.MovieScene3DTransformTrack).add_section(); s.set_range(-60, n + 24); ch = s.get_all_channels(); r = [(f, fn(f / FPS)) for f in range(-32, n + 3, step)]   # from 32 frames before: hair and clothes are already moving
    for i in range(len(r[0][1])): keys(ch[i], [(f, v[i]) for f, v in r])
    return b
def play(q, comp, anim, n): s = q.add_possessable(comp).add_track(unreal.MovieSceneSkeletalAnimationTrack).add_section(); s.set_range(-30, n + 12); pa = s.params; pa.animation = anim; pa.force_custom_mode = True; s.params = pa
def flat(name, rgb, rough):
    p = f"/Game/Street/{name}"
    if not A.does_asset_exist(p):
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, "/Game/Street", unreal.Material, unreal.MaterialFactoryNew()); c = ML.create_material_expression(m, unreal.MaterialExpressionConstant3Vector); c.set_editor_property("constant", unreal.LinearColor(*rgb)); r = ML.create_material_expression(m, unreal.MaterialExpressionConstant); r.set_editor_property("r", rough); ML.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR); ML.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS); ML.recompile_material(m); A.save_loaded_asset(m)
    return unreal.load_asset(p)
def splat():
    """wet mud, thrown on as a decal"""
    p = "/Game/Street/M_MudSplat"
    if A.does_asset_exist(p): return unreal.load_asset(p)
    t = unreal.AssetImportTask(); t.filename = ROOT + "unreal/Saved/import/T_mud.png"; t.destination_path = "/Game/Street/tex"; t.automated = True; t.save = True; t.replace_existing = True; T = unreal.AssetToolsHelpers.get_asset_tools(); T.import_asset_tasks([t]); x = unreal.load_asset("/Game/Street/tex/T_mud"); x.set_editor_property("srgb", False); x.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP); A.save_loaded_asset(x)
    m = T.create_asset("M_MudSplat", "/Game/Street", unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL); m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); s = ML.create_material_expression(m, unreal.MaterialExpressionTextureSample); s.set_editor_property("texture", x); s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    c = ML.create_material_expression(m, unreal.MaterialExpressionCustom); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3); c.set_editor_property("code", "return lerp(float3(.022,.011,.005),float3(.038,.020,.010),X.r);"); i = unreal.CustomInput(); i.set_editor_property("input_name", "X"); c.set_editor_property("inputs", [i]); ML.connect_material_expressions(s, "RGB", c, "X"); n = ML.create_material_expression(m, unreal.MaterialExpressionCustom); n.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3); n.set_editor_property("code", "return normalize(float3((X.gb-.5)*2.2,1));"); i = unreal.CustomInput(); i.set_editor_property("input_name", "X"); n.set_editor_property("inputs", [i]); ML.connect_material_expressions(s, "RGB", n, "X"); r = ML.create_material_expression(m, unreal.MaterialExpressionConstant); r.set_editor_property("r", .22)
    MP = unreal.MaterialProperty; ML.connect_material_property(c, "", MP.MP_BASE_COLOR); ML.connect_material_property(n, "", MP.MP_NORMAL); ML.connect_material_property(r, "", MP.MP_ROUGHNESS); ML.connect_material_property(s, "A", MP.MP_OPACITY); ML.recompile_material(m); A.save_loaded_asset(m); return m
MUD = [("face", "head", (1.0, 9.5, 13.6), 7.4, .06, 0), ("face", "head", (-5.8, 8, 8.0), 3.4, .55, 0), ("face", "head", (6.0, 7.5, 5.5), 3.0, .72, 0), ("face", "head", (-2.5, 10, -.5), 2.4, .90, 0), ("face", "head", (5.5, 8.5, 13.5), 2.2, 1.02, 0), ("body", "spine_05", (-9, 12, 2), 9, .48, 0), ("body", "spine_05", (7, 12, -6), 11, .66, 0), ("body", "spine_05", (1, 12, -14), 8, .84, 0), ("body", "spine_05", (14, 10, 6), 7, .98, 0), ("body", "spine_05", (-15, 9, -9), 8, 1.1, 0), ("body", "spine_05", (3, 12, 5), 5, 1.2, 0)]
def build():
    getattr(town, "load" if SET == "town" else "desert")(); lv = town.st['lvl']; st['p'], st['c'] = {}, {}
    for w in (HE, SHE): st['p'][w] = E.spawn_actor_from_object(unreal.load_asset(f"/Game/Cast/{w}/BP_{w}"), V(1900 if SET == 'town' else 0, -478 if w == HE else -392, 0)); st['c'][w] = wear.dress(st['p'][w], w)
    ball = unreal.load_asset("/Engine/BasicShapes/Sphere"); cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    if SET == "town":
        r = random.Random(4); st['drops'] = []
        for i in range(46): a = E.spawn_actor_from_object(ball, V(0, 0, -4000)); a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); a.static_mesh_component.set_material(0, flat("M_MudDrop", (.10, .055, .028), .18)); k = r.uniform(.009, .019); a.set_actor_scale3d(V(k, k, k * r.uniform(2.2, 4))); st['drops'].append((a, r.uniform(440, 760), r.uniform(-590, -330), r.uniform(0, .45), k))
        for x, y, z, sx, sy, sz in ((4748, 1840, 150, 3.2, .1, 3.2), (4600, 1725, 150, .1, 2.3, 3.2), (4896, 1725, 150, .1, 2.3, 3.2), (4748, 1725, 305, 3.2, 2.4, .1), (4748, 1725, -2, 3.2, 2.4, .08)): b = E.spawn_actor_from_object(cube, V(x, y, z)); b.set_actor_scale3d(V(sx, sy, sz)); b.static_mesh_component.set_material(0, flat("M_Room", (.25, .19, .14), .8))
        pl = E.spawn_actor_from_class(unreal.PointLight, V(4748, 1770, 240)); lc = pl.point_light_component; lc.set_mobility(unreal.ComponentMobility.MOVABLE); lc.set_intensity_units(unreal.LightUnits.CANDELAS); lc.set_intensity(1.0); lc.set_light_color(unreal.LinearColor(1, .72, .42)); lc.set_attenuation_radius(700)
        AR = unreal.AssetRegistryHelpers.get_asset_registry(); hit = [str(a.package_name) for a in AR.get_assets_by_path("/Game/Downtown_West", True) if str(a.asset_name) == "SM_build_b_door_wood_single"]; m = unreal.load_asset(hit[0]); bb = m.get_bounding_box(); mh.log("door leaf", [round(v) for v in (bb.min.x, bb.min.y, bb.min.z, bb.max.x, bb.max.y, bb.max.z)]); st['door'] = []
        for k in (0, 1): a = E.spawn_actor_from_object(m, V(0, 0, -4000)); a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); st['door'].append(a)
        st['bb'] = bb; st['old'] = next(x for x in E.get_all_level_actors() if x.get_actor_label() == "build_b_door_wood_double4"); st['mud'] = []; dm = splat()
        import pose as ps
        for part, bone, off, size, t, _ in MUD:
            c = {x.get_name(): x for x in st['p'][HE].get_components_by_class(unreal.SkeletalMeshComponent)}["Face" if part == "face" else "Body"]; sm = unreal.SkeletonModifier(); sm.set_skeletal_mesh(unreal.load_asset(BODY[HE])); g = sm.get_bone_transform(bone, True); q = g.rotation; q = (q.x, q.y, q.z, q.w); tr_ = g.translation; loc = ps.rot(ps.qi(q), off); rq = ps.qm(ps.qi(q), ps.basis((0, -1, 0), (1, 0, 0), (0, 0, 1)) if 0 else ps.basis((0, -1, 0), (-1, 0, 0), (0, 0, -1)))
            a = E.spawn_actor_from_class(unreal.DecalActor, V(0, 0, -4000)); d = a.decal; d.set_decal_material(dm); d.set_editor_property("decal_size", V(5, size, size)); T = unreal.AttachmentRule.SNAP_TO_TARGET; a.attach_to_component(c, bone, T, T, T, False); uq = unreal.Quat(*rq); a.set_actor_relative_location(V(*loc), False, False); a.set_actor_relative_rotation(uq.rotator(), False, False); st['mud'].append((a, t, V(*loc), uq.rotator()))
def go():
    want = [int(x) for x in os.environ.get("SHOTS", ",".join(str(n) for n in F)).split(",")]; jobs = []; C = {w: {x.get_name(): x for x in a.get_components_by_class(unreal.SkeletalMeshComponent)} for w, a in st['p'].items()}
    for n in want:
        f = F[n]
        if f["set"] != SET: continue
        N = TL[n]; q = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"DW_{n:02}_{int(time.time())}", "/Game/Tmp", unreal.LevelSequence, unreal.LevelSequenceFactoryNew()); q.set_display_rate(unreal.FrameRate(FPS, 1)); q.set_playback_start(0); q.set_playback_end(N)
        for w in (HE, SHE):
            if w not in f["people"]: mover(q, st['p'][w], lambda s: (0, 0, -3000, 0, 0, 0), N, 30); continue
            mv, ph, beats, ed, pa, *xt = f["people"][w]; src, own = MV[mv](w); anim = unreal.load_asset(src); own = unreal.load_asset(BODY[w]); face = unreal.load_asset(f"/Game/Cast/{w}/Face/SKM_{w}_FaceMesh"); k = {**dict(phase=ph, rate=1.0, edit=ed, own=own), **(xt[0] if xt else {})}
            b, fa = moves.bake(f"dw{n:02}_{w}", anim, own, face, N / FPS + .8, beats, **k); mover(q, st['p'][w], lambda s, pa=pa: (lambda r: (r[0], r[1], GZ if SET == "town" else 3, 0, 0, r[2]))(pa(s)), N); play(q, C[w]["Body"], b, N); play(q, C[w]["Face"], fa, N); wear.follow(q, w, st['c'][w], f"dw{n:02}_{w}", anim, N / FPS + .8, N, **k)
        ca = town.camera(V(0, 0, 200), R(), f["focal"], f["stop"], f.get("ev", EV), 200); k = ca.get_cine_camera_component(); pp = k.post_process_settings; pp.set_editor_property("motion_blur_amount", .5); k.post_process_settings = pp; dustfx.put(k); cam, look, foc = f["cam"], f["look"], f["focus"] or f["look"]
        def cp(s): a, b = cam(s), look(s); r = unreal.MathLibrary.find_look_at_rotation(a, b); return a.x, a.y, a.z, r.roll, r.pitch, r.yaw
        cb = mover(q, ca, cp, N); cut = q.add_track(unreal.MovieSceneCameraCutTrack).add_section(); cut.set_range(-30, N); cut.set_camera_binding_id(q.get_binding_id(cb)); ft = q.add_possessable(k).add_track(unreal.MovieSceneFloatTrack); ft.set_property_name_and_path("ManualFocusDistance", "FocusSettings.ManualFocusDistance"); fs = ft.add_section(); fs.set_range(-60, N + 24); keys(fs.get_all_channels()[0], [(i, (foc(max(0, i) / FPS) - cam(max(0, i) / FPS)).length() - f["near"]) for i in range(-1, N + 2)])
        off = {3: 4, 9: 0, 10: 2.4}.get(n, n * 2.0); dustfx.track(q, [(i, {**dustfx.S, **(D0 if SET == "desert" else L0), 'T': off + i / FPS, **f["dust"](max(0, i) / FPS)}) for i in range(-1, N + 2)], N)
        if SET == "town":
            if f.get("door"):
                bb = st['bb']; W = bb.max.x - bb.min.x; vis = q.add_possessable(st['old']).add_track(unreal.MovieSceneVisibilityTrack); vis.set_property_name_and_path("bHidden", "bHidden"); vs = vis.add_section(); vs.set_range(-60, N + 24); vs.get_all_channels()[0].add_key(FN(-60), False)
                for a, sd in zip(st['door'], (-1, 1)):
                    hx = 4747 + sd * 127; 
                    def leaf(s, sd=sd, hx=hx): g = ease(s, (.55, 0), (.92, 82), (1.38, 82), (1.60, 0)); yaw = (90 + g) if sd < 0 else (90 - g); c_, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); ox, oy = -(bb.min.x + bb.max.x) / 2, (-bb.max.y if sd < 0 else -bb.min.y); return hx + ox * c_ - oy * s_, 1598 + ox * s_ + oy * c_, 0, 0, 0, yaw
                    mover(q, a, leaf, N)
            t0 = f.get("rain")
            if t0 is not None: [mover(q, a, lambda s, x=x + f.get('x', 0), y=y, d=d: (x, y, (430 - 900 * ((s - t0 - d) % .5)) if s > t0 + d else -4000, 0, 0, 0, k_, k_, k_ * 3), N) for a, x, y, d, k_ in st['drops'][: (12 if t0 else 46)]]
            for a, t, lo, ro in st['mud']: b_ = mover(q, a, lambda s, t=t, lo=lo, ro=ro: (lo.x, lo.y, lo.z, ro.roll, ro.pitch, ro.yaw) + ((lambda z: (z, z, z))(ease(s, (t, .001), (t + .06, 1.12), (t + .16, 1)) if f.get("mud") else .001)), N)
        A.save_loaded_asset(q); jobs.append((n, q)); mh.log("time shot", n, round(time.time() - T0, 1), "s")
    LV.save_current_level(); sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem); Q = sub.get_queue(); [Q.delete_job(j) for j in Q.get_jobs()]; dirs = []; W_, H_ = [int(x) for x in os.environ.get("RES", "1080x1920").split("x")]; TS = int(os.environ.get("TS", "8")); RG = os.environ.get("RANGE"); jobs = [(n, q, W_, H_, TS, "", {'r.HairStrands.Simulation': 0} if n in (7, 14, 15, 16) else {}) for n, q in jobs]   # calm shots: her hair keeps its shape
    if os.environ.get("BENCH"): jobs = [(n, q, int(a), int(a) * 16 // 9, int(b), f"_{i}", dict(x.split("=") for x in c.split("+") if x)) for n, q, *_ in jobs for i, (a, b, c) in enumerate(z.split(":") for z in os.environ["BENCH"].split(","))]
    for n, q, rw, rh, ts, tag, cvx in jobs:
        d = ROOT + (f"videos/dust_wall/frames_unreal/shot{n:02}" if STEP == 1 and not RG and not os.environ.get("CHECK") else f"renders/metahuman/town/check/shot{n:02}{tag}"); os.makedirs(d, exist_ok=True); [os.remove(f"{d}/{x}") for x in os.listdir(d) if x.endswith(".png")]; dirs.append((f'{n}{tag} {rw} {ts} {cvx}', d)); j = Q.allocate_new_job(unreal.MoviePipelineExecutorJob); j.sequence = unreal.SoftObjectPath(q.get_path_name()); j.map = unreal.SoftObjectPath(town.st['lvl']); c = j.get_configuration(); c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase); c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
        o = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting); o.output_directory = unreal.DirectoryPath(d); o.file_name_format = "f_{frame_number}"; o.output_resolution = unreal.IntPoint(rw, rh)
        if RG: o.use_custom_playback_range = True; o.custom_start_frame, o.custom_end_frame = [int(x) for x in RG.split("-")]
        if STEP > 1: o.output_frame_step = STEP
        aa = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting); aa.spatial_sample_count = 1; aa.temporal_sample_count = ts; aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE; aa.use_camera_cut_for_warm_up = True; aa.engine_warm_up_count = 0; aa.render_warm_up_count = 32; v = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting); [v.add_or_update_console_variable(a, b) for a, b in {"r.HairStrands.Strands": 1, "r.SSS.HalfRes": 0, "r.Streaming.PoolSize": 3000, "r.ForceLOD": 0, "r.SkeletalMeshLODBias": -10, **{a: float(b) for a, b in cvx.items()}}.items()]
    t1 = time.time(); st['x'] = x = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    def done(ex, ok):
        for n, d in dirs: t = sorted(os.path.getmtime(f"{d}/{y}") for y in os.listdir(d)); mh.log("speed shot", n, "start", round(t[0] - t1, 1) if t else 0, len(t), "frames", round((t[-1] - t[0]) / max(1, len(t) - 1), 2) if t else 0, "s each")
        mh.log("time render", round(time.time() - t1, 1), "s, all", round(time.time() - T0, 1), "s", ok); unreal.SystemLibrary.quit_editor()
    x.on_executor_finished_delegate.add_callable_unique(done); x.on_executor_errored_delegate.add_callable_unique(lambda ex, pl, fatal, txt: mh.log("render error", fatal, txt))
town.run(build, go)
