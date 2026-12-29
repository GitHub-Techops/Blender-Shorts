"""Changes a recorded move: bend, twist, reach with a hand, make a fist. Directions in the person's own space: x = their left, y = forward, z = up (cm).
edit(t, P) is called for every frame: P.turn('spine_03', (1,0,0), 20), P.reach('r', (x, y, z), fingers=(0,0,1), palm=(0,-1,0), w=1), P.curl('r', 50), P.at('head', (0, 11, 3)) = a point that moves with a bone."""
import math
def qm(a, b): ax, ay, az, aw = a; bx, by, bz, bw = b; return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
def qi(a): return (-a[0], -a[1], -a[2], a[3])
def rot(q, v): r = qm(qm(q, (*v, 0.0)), qi(q)); return r[:3]
def axis(v, deg): n = math.sqrt(sum(c * c for c in v)) or 1; s = math.sin(math.radians(deg) / 2) / n; return (v[0] * s, v[1] * s, v[2] * s, math.cos(math.radians(deg) / 2))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a): n = math.sqrt(dot(a, a)) or 1; return mul(a, 1 / n)
def between(a, b):
    a, b = unit(a), unit(b); c = cross(a, b); w = 1 + dot(a, b)
    if w < 1e-5: return axis(cross(a, (1, 0, 0)) if abs(a[0]) < .9 else cross(a, (0, 1, 0)), 180)
    n = math.sqrt(dot(c, c) + w * w); return (c[0] / n, c[1] / n, c[2] / n, w / n)
def slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0: b = tuple(-x for x in b); d = -d
    if d > .9995: r = tuple(x + (y - x) * t for x, y in zip(a, b))
    else: th = math.acos(d); r = tuple((math.sin((1 - t) * th) * x + math.sin(t * th) * y) / math.sin(th) for x, y in zip(a, b))
    n = math.sqrt(sum(x * x for x in r)); return tuple(x / n for x in r)
def basis(X, Y, Z):   # columns -> quaternion
    m = [[X[0], Y[0], Z[0]], [X[1], Y[1], Z[1]], [X[2], Y[2], Z[2]]]; t = m[0][0] + m[1][1] + m[2][2]
    if t > 0: s = math.sqrt(t + 1) * 2; return ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
    i = max(range(3), key=lambda k: m[k][k]); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(max(1e-9, m[i][i] - m[j][j] - m[k][k] + 1)) * 2; q = [0, 0, 0, 0]; q[i] = s / 4; q[j] = (m[j][i] + m[i][j]) / s; q[k] = (m[k][i] + m[i][k]) / s; q[3] = (m[k][j] - m[j][k]) / s; return tuple(q)
def ease(t, *ks):
    """value over time: ease(t, (0, 0), (.5, 1), (2, 1))"""
    a = [k for k in ks if k[0] <= t]; a = a[-1] if a else ks[0]; z = next((k for k in ks if k[0] > t), a)
    if z is a or z[0] == a[0]: return a[1]
    k = max(0, (t - a[0]) / (z[0] - a[0])); k = k * k * (3 - 2 * k); return a[1] + (z[1] - a[1]) * k
CHAIN = {"pelvis": "root", "spine_01": "pelvis", "spine_02": "spine_01", "spine_03": "spine_02", "spine_04": "spine_03", "spine_05": "spine_04", "neck_01": "spine_05", "neck_02": "neck_01", "head": "neck_02"}
for s_ in "lr": CHAIN.update({f"clavicle_{s_}": "spine_05", f"upperarm_{s_}": f"clavicle_{s_}", f"lowerarm_{s_}": f"upperarm_{s_}", f"hand_{s_}": f"lowerarm_{s_}", f"thigh_{s_}": "pelvis", f"calf_{s_}": f"thigh_{s_}", f"foot_{s_}": f"calf_{s_}"})
class Pose:
    def __init__(P, loc, rots): P.loc, P.rot = loc, rots   # local, per bone; changed in place
    def g(P, b):
        if b not in CHAIN or b not in P.rot: return ((0, 0, 0), P.rot.get(b, (0, 0, 0, 1))) if b == "root" else P.g(CHAIN.get(b, "root"))
        p, q = P.g(CHAIN[b]); return add(p, rot(q, P.loc[b])), qm(q, P.rot[b])
    def setg(P, b, q): P.rot[b] = qm(qi(P.g(CHAIN[b])[1]), q)
    def turn(P, b, ax, deg): P.setg(b, qm(axis(ax, deg), P.g(b)[1]))
    def bend(P, deg):
        """whole back forward"""
        for b, k in (("spine_01", .2), ("spine_02", .25), ("spine_03", .25), ("spine_04", .15), ("spine_05", .15)): P.turn(b, (1, 0, 0), -deg * k)
    def nod(P, deg):
        """+ = chin down"""
        for b, k in (("neck_01", .3), ("neck_02", .25), ("head", .45)): P.turn(b, (1, 0, 0), -deg * k)
    def twist(P, deg):
        """+ = towards their left"""
        for b in ("spine_02", "spine_03", "spine_04", "spine_05"): P.turn(b, (0, 0, 1), -deg / 4)
    def headyaw(P, deg):
        for b, k in (("neck_01", .3), ("neck_02", .25), ("head", .45)): P.turn(b, (0, 0, 1), -deg * k)
    def tilt(P, deg):
        for b, k in (("neck_01", .4), ("head", .6)): P.turn(b, (0, 1, 0), deg * k)
    def at(P, b, off): """off in the person's directions, turned with how far the bone has moved from upright"""; p, q = P.g(b); r = qm(q, qi(P.REF[b])); return add(p, rot(r, off))
    def reach(P, s, T, fingers=None, palm=None, w=1.0, elbow=(0, -.5, -1)):
        if w <= 0: return
        up, lo, ha = f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"; old = {b: P.rot[b] for b in (up, lo, ha)}; S, _ = P.g(up); a = math.sqrt(dot(P.loc[lo], P.loc[lo])); b = math.sqrt(dot(P.loc[ha], P.loc[ha])); v = sub(T, S); d = min(math.sqrt(dot(v, v)), (a + b) * .985); d = max(d, abs(a - b) + 1); v = unit(v)
        side = 1 if s == "l" else -1; pole = (elbow[0] + side * .55, elbow[1], elbow[2]); n = unit(sub(pole, mul(v, dot(pole, v)))); ca = (a * a + d * d - b * b) / (2 * a * d); E = add(S, add(mul(v, a * ca), mul(n, a * math.sqrt(max(0, 1 - ca * ca))))); W = add(S, mul(v, d))
        E0, _ = P.g(lo); P.setg(up, qm(between(sub(E0, S), sub(E, S)), P.g(up)[1])); E1, _ = P.g(lo); W1, _ = P.g(ha); P.setg(lo, qm(between(sub(W1, E1), sub(W, E1)), P.g(lo)[1]))
        if fingers and palm:
            F = unit(fingers); N = unit(sub(palm, mul(F, dot(palm, F)))); X, Y = (F, mul(N, -1)) if s == "l" else (mul(F, -1), N); P.setg(ha, basis(X, Y, cross(X, Y)))
            q = P.g(lo)[1]; h = qm(qi(q), P.g(ha)[1]); tw = 2 * math.degrees(math.atan2(h[0], h[3])); tw = (tw + 180) % 360 - 180; P.rot[lo] = qm(P.rot[lo], axis((1, 0, 0), tw * .5)); P.rot[ha] = qm(axis((1, 0, 0), -tw * .5), P.rot[ha])   # the forearm shares the twist
        for b in old: P.rot[b] = slerp(old[b], P.rot[b], min(1, w))
    def curl(P, s, deg, thumb=0):
        for f in ("index", "middle", "ring", "pinky"):
            for j in ("01", "02", "03"):
                b = f"{f}_{j}_{s}"
                if b in P.rot: P.rot[b] = qm(P.rot[b], axis((0, 0, 1), -deg))
