"""World-space arm/leg placement on an already posed roster person (2026-12-20, domino_chain).

power_line.Actor.arm() solves an arm on the rest pose, so a bent spine or hip moves the hand off its target. These work on
whatever pose the body has at frame f: pose spine/hips/head first, then place the hands and feet, then key.

    limb.reach(actor, f, "r", wrist_point, pole=(0, 0, -1))          # two-joint arm, elbow toward pole
    limb.touch(actor, f, "r", tip_point, finger_dir, palm, pole)     # fingertip exactly on a point, hand turned
    limb.plant(actor, f, "l", ankle_point, pole=(0, -1, 0))          # leg, knee toward pole
    limb.hold(actor, f)                                              # key everything as it stands at f
"""
import math

import bpy
from mathutils import Matrix, Vector


def _up():
    bpy.context.view_layer.update()


def _go(a, f):
    if bpy.context.scene.frame_current != f:
        bpy.context.scene.frame_set(f)
    _up()


def _w(a, short):
    return a.rig.matrix_world @ a.p.bone(short).head


def _turn(a, short, quat):
    """Turn a bone about its own head by a world quaternion (rotation channels only)."""
    b = a.p.bone(short)
    mw = a.rig.matrix_world
    m = mw @ b.matrix
    h = m.translation.copy()
    loc, sca = b.location.copy(), b.scale.copy()
    new = Matrix.Translation(h) @ quat.to_matrix().to_4x4() @ Matrix.Translation(-h) @ m
    b.matrix = mw.inverted() @ new
    b.location, b.scale = loc, sca
    _up()
    return b


def _key(a, short, f):
    b = a.p.bone(short)
    q = b.rotation_quaternion.copy()
    last = a.P.lastq.get(b.name)
    if last is not None and last.dot(q) < 0:
        q.negate()
        b.rotation_quaternion = q
    a.P.lastq[b.name] = q
    b.keyframe_insert("rotation_quaternion", frame=f)
    a.__dict__.setdefault("touched", set()).add(short)


def _two(a, s0, s1, s2, target, pole):
    S, E, H = _w(a, s0), _w(a, s1), _w(a, s2)
    l1, l2 = (E - S).length, (H - E).length
    v = Vector(target) - S
    d = max(abs(l1 - l2) + 0.01, min((l1 + l2) * 0.997, v.length))
    n = v.normalized()
    x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    po = Vector(pole)
    po = po - n * po.dot(n)
    po = po.normalized() if po.length > 1e-5 else n.orthogonal().normalized()
    e = S + n * x + po * math.sqrt(max(0.0, l1 * l1 - x * x))
    _turn(a, s0, (E - S).rotation_difference(e - S))
    E, H = _w(a, s1), _w(a, s2)
    _turn(a, s1, (H - E).rotation_difference(S + n * d - E))
    return (Vector(target) - _w(a, s2)).length


def reach(a, f, side, wrist, pole=(0, 0, -1)):
    """Wrist to a world point. Returns how far short it ends (0 = reached)."""
    _go(a, f)
    miss = _two(a, f"upperarm_{side}", f"lowerarm_{side}", f"hand_{side}", wrist, pole)
    _key(a, f"upperarm_{side}", f)
    _key(a, f"lowerarm_{side}", f)
    return miss


def plant(a, f, side, ankle, pole=(0, -1, 0)):
    _go(a, f)
    miss = _two(a, f"upperleg_{side}", f"lowerleg_{side}", f"foot_{side}", ankle, pole)
    _key(a, f"upperleg_{side}", f)
    _key(a, f"lowerleg_{side}", f)
    return miss


def _frame(d, n):
    d = Vector(d).normalized()
    n = Vector(n)
    n = (n - d * n.dot(d)).normalized()
    return Matrix((d, n, d.cross(n))).transposed()


def turn_hand(a, f, side, finger_dir, palm):
    """Hand turned so the fingers point along finger_dir and the palm faces `palm` (world vectors)."""
    _go(a, f)
    h, mid = _w(a, f"hand_{side}"), _w(a, f"middle_01_{side}")
    across = _w(a, f"index_01_{side}") - _w(a, f"pinky_01_{side}")
    d0 = mid - h
    n0 = d0.cross(across) * (1 if side == "l" else -1)          # palm side: down at rest (T-pose, palms down)
    q = (_frame(finger_dir, palm) @ _frame(d0, n0).transposed()).to_quaternion()
    _turn(a, f"hand_{side}", q)
    _key(a, f"hand_{side}", f)


def tip_w(a, side, tip="index_end"):
    return _w(a, f"{tip}_{side}")


def touch(a, f, side, point, finger_dir, palm, pole=(0, 0, -1), tip="index_end"):
    """Fingertip on a world point with the hand turned as asked. Returns the remaining miss in metres."""
    _go(a, f)
    point = Vector(point)
    wrist = point - Vector(finger_dir).normalized() * 0.17
    err = Vector((1, 0, 0))
    for _ in range(6):
        reach(a, f, side, wrist, pole)
        turn_hand(a, f, side, finger_dir, palm)
        err = point - tip_w(a, side, tip)
        wrist = wrist + err
        if err.length < 0.0003:
            break
    return err.length


def hold(a, f):
    """Key every bone used so far, and the root, exactly as they are at frame f (freezes the pose before a cut)."""
    _go(a, f)
    for short in set(a.P.cur) | a.__dict__.get("touched", set()):
        _key(a, short, f)
    for p in ("location", "rotation_euler"):
        a.p.root.keyframe_insert(p, frame=f)
