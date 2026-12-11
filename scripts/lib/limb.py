"""Natural arm and hand motion for MPFB rigs (2026-12-11, the sneeze review: "hand and arm movement must look
natural").

What was wrong before: hands slid on straight eased lines, the elbow swung out stiffly, flat splayed fingers,
no wrist motion, moves started and stopped dead, the free arm hung frozen and straight.

What this module does instead:
- Arm(rig, side): an always-on IK arm. At rest the hand hangs a little in front of the hip with the elbow
  bent ~15 degrees (never a straight pole arm).
- arm.go(f0, f1, point): the hand travels on an ARC (a raised mid key, not a straight line), arrives with a
  small overshoot and settles; the shoulder (shoulder01) leads by lifting a few degrees, the wrist trails
  (keys 3 frames late) and the hand shape changes on the way.
- arm.hold(f0, f1): stays, with a slow living drift (never frozen).
- hand_shape(rig, side, shape, frame): real hand shapes per finger and joint: relaxed, pinch, cup, grip,
  loose_fist, open_soft, point. Joints curl progressively (base < middle < tip, little finger more).
- place_hand(arm, frame, point, ...): find the wrist rotation and IK target so a chosen hand point (a
  fingertip, the pinch point, the palm centre) lands on a world point, e.g. thumb+index on the earlobe.
- breathe(rig, f0, f1): chest rise on spine bones so a standing or seated person is never a statue.

Bones (MPFB default rig): shoulder01, upperarm01/02, lowerarm01/02 (IK tip, its tail = wrist), wrist,
finger1-1..3 (thumb) .. finger5-1..3 (little). Fingers curl about their local X (positive = towards the palm,
see tests in docs/CAMERA_AND_ANIMATION.md "Hands").
"""
import math

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from . import anim

FINGERS = (2, 3, 4, 5)

# degrees per joint (base, middle, tip) and side spread (Z) per finger; thumb = ((base euler, LEFT hand), middle,
# tip). The pinch thumb (30, -45, -60) was found by search: thumb tip 3 mm from the index tip (tests/hand_shapes.py).
SHAPES = {
    "relaxed":    {"curl": {2: (14, 22, 12), 3: (18, 26, 14), 4: (22, 30, 16), 5: (26, 34, 18)},
                   "spread": {2: 3, 3: 0, 4: -3, 5: -6}, "thumb": ((5, -10, -12), 8, 6)},
    "open_soft":  {"curl": {2: (5, 8, 5), 3: (6, 9, 6), 4: (8, 11, 7), 5: (10, 13, 8)},
                   "spread": {2: 5, 3: 0, 4: -5, 5: -10}, "thumb": ((0, 0, 5), 4, 4)},
    "cup":        {"curl": {2: (22, 22, 14), 3: (24, 24, 15), 4: (26, 26, 16), 5: (28, 28, 18)},
                   "spread": {2: -2, 3: 0, 4: 2, 5: 3}, "thumb": ((10, -18, -22), 8, 5)},
    "pinch":      {"curl": {2: (38, 42, 22), 3: (60, 75, 45), 4: (65, 80, 50), 5: (70, 85, 55)},
                   "spread": {2: 0, 3: -2, 4: -4, 5: -6}, "thumb": ((30, -45, -60), 20, 14)},
    "grip":       {"curl": {2: (55, 65, 40), 3: (60, 70, 45), 4: (62, 72, 46), 5: (64, 74, 48)},
                   "spread": {2: 0, 3: 0, 4: -1, 5: -2}, "thumb": ((22, -32, -45), 22, 16)},
    "loose_fist": {"curl": {2: (60, 80, 55), 3: (65, 85, 60), 4: (68, 88, 60), 5: (70, 90, 62)},
                   "spread": {2: 0, 3: 0, 4: -1, 5: -2}, "thumb": ((25, -35, -50), 28, 20)},
    "point":      {"curl": {2: (4, 6, 4), 3: (60, 80, 50), 4: (65, 85, 55), 5: (70, 90, 60)},
                   "spread": {2: 0, 3: 0, 4: -2, 5: -4}, "thumb": ((25, -35, -50), 25, 18)},
}
# finger and thumb local axes (measured on the MPFB default rig, see tests/hand_shapes.py)
CURL_AXIS, SPREAD_AXIS = 0, 2
THUMB_CURL_AXIS, THUMB_SPREAD_AXIS = 0, 2
THUMB_SIGN = 1.0
CURL_SIGN = 1.0


def _vw(rig, bone, tail=False):
    b = rig.pose.bones[bone]
    return rig.matrix_world @ (b.tail if tail else b.head)


def _euler_key(pb, e, frame):
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = e
    pb.keyframe_insert("rotation_euler", frame=frame)


def hand_shape(rig, side, shape, frame, amount=1.0):
    """Key one hand shape at `frame` (amount 0..1 blends from flat)."""
    s = SHAPES[shape] if isinstance(shape, str) else shape
    for f in FINGERS:
        curls = s["curl"][f]
        for seg in (1, 2, 3):
            e = [0.0, 0.0, 0.0]
            e[CURL_AXIS] = CURL_SIGN * math.radians(curls[seg - 1] * amount)
            if seg == 1:
                e[SPREAD_AXIS] = math.radians(s["spread"][f] * amount) * (1 if side == "L" else -1)
            _euler_key(rig.pose.bones[f"finger{f}-{seg}.{side}"], e, frame)
    t1, tm, tt = s["thumb"]                      # thumb base: full euler for the LEFT hand (mirrored for R)
    m = 1 if side == "L" else -1
    e1 = (math.radians(t1[0] * amount), math.radians(m * t1[1] * amount), math.radians(m * t1[2] * amount))
    _euler_key(rig.pose.bones[f"finger1-1.{side}"], e1, frame)
    for seg, deg in ((2, tm), (3, tt)):
        e = [0.0, 0.0, 0.0]
        e[THUMB_CURL_AXIS] = THUMB_SIGN * math.radians(deg * amount)
        _euler_key(rig.pose.bones[f"finger1-{seg}.{side}"], e, frame)


def shape_change(rig, side, keys):
    """keys = [(frame, shape), ...]: hand shapes over time (Bezier keys blend them naturally)."""
    for f, sh in keys:
        hand_shape(rig, side, sh, f)


def bend(rig, bone, axis, keys):
    """Key a bone as extra turns about a WORLD axis on top of its rest pose. keys = [(frame, degrees)]."""
    b = rig.pose.bones[bone]
    if b.rotation_mode != "QUATERNION":
        q0 = b.rotation_euler.to_quaternion()
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = q0
    q0 = b.rotation_quaternion.copy()
    bpy.context.view_layer.update()
    m = (rig.matrix_world @ b.matrix).to_quaternion()
    for f, deg in keys:
        qw = Matrix.Rotation(math.radians(deg), 4, Vector(axis)).to_quaternion()
        b.rotation_quaternion = (m.inverted() @ qw @ m) @ q0
        b.keyframe_insert("rotation_quaternion", frame=f)
    b.rotation_quaternion = q0


def breathe(rig, f0, f1, period=96, degrees=1.2, bones=("spine02", "spine01"), axis=None, phase=0.0):
    """Slow chest rise: small back-and-forth turns of the upper spine (axis = the person's left-right axis)."""
    if axis is None:
        axis = (rig.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    ks = []
    for f in range(f0, f1 + 1, max(4, period // 8)):
        ks.append((f, degrees * math.sin(2 * math.pi * (f - f0) / period + phase)))
    for b in bones:
        if b in rig.pose.bones:
            bend(rig, b, axis, ks)


class Arm:
    """Always-on IK arm with arcs, overshoot/settle, shoulder lead and wrist trail."""

    def __init__(self, rig, side, frame=1, rest_bend=0.92, forward=0.07, out=0.04, pole=None):
        self.rig, self.side = rig, side
        self.sx = 1.0 if side == "L" else -1.0
        sc = bpy.context.scene
        sc.frame_set(frame)
        bpy.context.view_layer.update()
        mw = rig.matrix_world.to_3x3()
        self.fwd = (mw @ Vector((0, -1, 0))).normalized()         # MPFB characters face -Y in rig space
        self.left = (mw @ Vector((1, 0, 0))).normalized()        # the character's own left
        self.out_dir = self.left * self.sx
        sh = _vw(rig, f"upperarm01.{side}")
        wr = _vw(rig, f"lowerarm02.{side}", tail=True)
        el = _vw(rig, f"lowerarm01.{side}")
        self.length = (el - sh).length + (wr - el).length
        self.rest_offset = (Vector((0, 0, -1)) * self.length * rest_bend + self.fwd * forward
                            + self.out_dir * out)
        self.target = bpy.data.objects.new(f"{rig.name}.hand.{side}", None)
        sc.collection.objects.link(self.target)
        self.target.empty_display_size = 0.04
        self.pole = bpy.data.objects.new(f"{rig.name}.elbow.{side}", None)
        sc.collection.objects.link(self.pole)
        # elbow points back and a little out: the natural hang
        self.pole_offset = pole if pole is not None else (-self.fwd * 0.45 + self.out_dir * 0.25 + Vector((0, 0, -0.25)))
        con = rig.pose.bones[f"lowerarm02.{side}"].constraints.new("IK")
        con.target = self.target
        con.pole_target = self.pole
        con.pole_angle = math.radians(90)
        con.chain_count = 4
        self.con = con
        self.calibrate_pole()
        self.last = None                                         # (frame, point) of the last key
        self.wrist = rig.pose.bones[f"wrist.{side}"]
        self.wrist.rotation_mode = "XYZ"
        self.shoulder = rig.pose.bones.get(f"shoulder01.{side}")

    # ------------------------------------------------------------------ helpers
    def calibrate_pole(self):
        """Find the IK pole_angle for which the elbow really points at the pole (MPFB bone rolls differ per rig;
        a wrong angle sends the elbow backwards and the hand comes from behind the head)."""
        rig, side = self.rig, self.side
        sh = _vw(rig, f"upperarm01.{side}")
        tests = [(sh + self.fwd * 0.3 + Vector((0, 0, 0.15)), sh + self.out_dir * 0.5 + Vector((0, 0, -0.2))),
                 (sh + self.fwd * 0.25 + Vector((0, 0, -0.3)), sh - self.fwd * 0.4 + Vector((0, 0, -0.3)))]
        best = None
        with bones_only():
            for deg in range(-180, 180, 15):
                self.con.pole_angle = math.radians(deg)
                score = 0.0
                for hand, pole in tests:
                    self.target.location = hand
                    self.pole.location = pole
                    bpy.context.view_layer.update()
                    el = _vw(rig, f"lowerarm01.{side}")
                    mid = (sh + hand) / 2
                    want = (pole - mid)
                    axis = (hand - sh).normalized()
                    want = (want - axis * want.dot(axis)).normalized()
                    got = (el - mid)
                    got = (got - axis * got.dot(axis))
                    score += got.normalized().dot(want) if got.length > 1e-4 else -1
                if best is None or score > best[0]:
                    best = (score, deg)
        self.con.pole_angle = math.radians(best[1])
        print(f"[limb] {rig.name} {side}: pole_angle {best[1]} (score {best[0]:.2f})", flush=True)

    def shoulder_point(self, frame):
        bpy.context.scene.frame_set(frame)
        return _vw(self.rig, f"upperarm01.{self.side}")

    def rest_point(self, frame):
        return self.shoulder_point(frame) + self.rest_offset

    def _key_target(self, f, p):
        self.target.location = p
        self.target.keyframe_insert("location", frame=f)

    def _key_pole(self, f, p=None):
        self.pole.location = p if p is not None else self.shoulder_point(f) + self.pole_offset
        self.pole.keyframe_insert("location", frame=f)

    def rest(self, frame):
        """Start (or return to) the relaxed hang at `frame`."""
        p = self.rest_point(frame)
        self._key_target(frame, p)
        self._key_pole(frame)
        self.last = (frame, p)
        return p

    def wrist_keys(self, keys):
        """keys = [(frame, (x, y, z) degrees)]: wrist rotation (local)."""
        for f, deg in keys:
            _euler_key(self.wrist, Euler([math.radians(a) for a in deg]), f)

    # ------------------------------------------------------------------ moves
    def go(self, f0, f1, point, arc=0.18, overshoot=0.035, settle=5, lead_deg=6.0, pole=None, arc_dir=None,
           wrist_from=None, wrist_to=None, shape_from=None, shape_to=None):
        """Travel from the last key (held until f0) to `point` arriving at f1.
        arc: mid key lifted by arc * distance (up + outwards: a hand never slides on a straight line).
        overshoot: passes the point by this share of the distance at f1, settles back by f1 + settle.
        lead_deg: the shoulder lifts this much, peaking before the hand's mid point (the shoulder leads).
        wrist_from/to: wrist rotations; the wrist trails 3 frames behind the hand (overlap)."""
        point = Vector(point)
        if self.last is None:
            self.rest(1)
        lf, lp = self.last
        if f0 > lf:
            self._key_target(f0, lp)                              # hold until the move starts
            self._key_pole(f0, pole_prev if (pole_prev := getattr(self, "_pole_last", None)) else None)
        d = point - lp
        dist = d.length
        if arc_dir is None:
            side = d.cross(Vector((0, 0, 1)))
            if side.length < 1e-4:
                side = self.out_dir.copy()
            if side.dot(self.out_dir) < 0:
                side = -side
            arc_dir = (side.normalized() * 0.6 + Vector((0, 0, 1)) * 0.4).normalized()
        fm = round(f0 + (f1 - f0) * 0.5)
        mid = lp.lerp(point, 0.55) + Vector(arc_dir).normalized() * arc * dist
        self._key_target(fm, mid)
        if overshoot and dist > 0.02:
            self._key_target(f1, point + d.normalized() * overshoot * dist)
            self._key_target(f1 + settle, point)
            self.last = (f1 + settle, point)
        else:
            self._key_target(f1, point)
            self.last = (f1, point)
        pp = pole if pole is not None else getattr(self, "_pole_last", None)   # keep the elbow where it was
        self._key_pole(f1, pp)
        self._pole_last = pp
        if self.shoulder is not None and lead_deg:
            ax = self.fwd                                        # lift: turn about the forward axis
            s = self.sx
            bend(self.rig, f"shoulder01.{self.side}", ax,
                 [(f0 - 2, 0.0), (fm - 3, -s * lead_deg), (f1, -s * lead_deg * 0.4), (f1 + settle + 2, 0.0)])
        if wrist_from is not None:
            self.wrist_keys([(f0 + 3, wrist_from)])
        if wrist_to is not None:
            self.wrist_keys([(f1 + 3, wrist_to)])
        if shape_from is not None:
            hand_shape(self.rig, self.side, shape_from, f0 + 1)
        if shape_to is not None:
            hand_shape(self.rig, self.side, shape_to, f1 - 2)
        return self.last[0]

    def go_rest(self, f0, f1, **kw):
        kw.setdefault("arc", 0.08)
        kw.setdefault("overshoot", 0.02)
        kw.setdefault("lead_deg", 3.0)
        kw.setdefault("pole", self.shoulder_point(f1) + self.pole_offset)   # the elbow drops back to the hang
        end = self.go(f0, f1, self.rest_point(f1), **kw)
        self._pole_last = None
        self._key_pole(end)
        return end

    def hold(self, f0, f1, drift=0.006, period=60, seed=0):
        """Stay near the last point with a slow living drift (a hand is never perfectly still)."""
        lf, lp = self.last
        f = max(f0, lf)
        while f <= f1:
            ph = (f - f0) / period * 2 * math.pi + seed
            self._key_target(f, lp + Vector((math.sin(ph), math.cos(ph * 0.7), math.sin(ph * 1.3) * 0.6)) * drift)
            f += max(6, period // 4)
        self._key_target(f1, lp)
        self.last = (f1, lp)

    def idle(self, f0, f1, drift=0.008, period=72, seed=0.0):
        """Relaxed hang that follows the shoulder (breathing, body sway) with a small drift."""
        f = f0
        while f <= f1:
            ph = (f - f0) / period * 2 * math.pi + seed
            p = self.rest_point(f) + Vector((math.sin(ph) * 0.6, math.cos(ph * 0.8) * 0.6, math.sin(ph * 1.1))) * drift
            self._key_target(f, p)
            self._key_pole(f)
            f += max(6, period // 6)
        self.last = (f1, self.rest_point(f1))
        self._key_target(f1, self.last[1])


class bones_only:
    """Context manager: switch every mesh (and curve) out of the depsgraph so pose searches and frame steps only
    evaluate armatures (a full MPFB character + room re-evaluates in ~0.3 s; bones alone in ~1 ms)."""

    def __enter__(self):
        self.off = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE", "FONT") and not o.hide_viewport]
        for o in self.off:
            o.hide_viewport = True
        return self

    def __exit__(self, *exc):
        for o in self.off:
            o.hide_viewport = False
        bpy.context.view_layer.update()


def place_hand(arm, frame, point, hand_point="pinch", wrist_hint=(0, 0, 0), normal=None, iters=2, pole=None,
               wrist_range=35, stiff=0.00025):
    """Find the IK target and wrist rotation so a hand point lands on `point` at `frame`.
    hand_point: "pinch" (midway thumb tip-index tip), "index_tip", "palm" (middle-finger base), "middle_tip".
    normal: optional world direction the palm should face (the palm normal points away from it for "palm":
    a cupped palm over the ear faces the ear). Returns (target point, wrist degrees). Does not key anything."""
    rig, side = arm.rig, arm.side
    sc = bpy.context.scene
    sc.frame_set(frame)

    def hp():
        if hand_point == "pinch":
            return (_vw(rig, f"finger1-3.{side}", True) + _vw(rig, f"finger2-3.{side}", True)) / 2
        if hand_point == "index_tip":
            return _vw(rig, f"finger2-3.{side}", True)
        if hand_point == "middle_tip":
            return _vw(rig, f"finger3-3.{side}", True)
        return (_vw(rig, f"finger3-1.{side}") + _vw(rig, f"finger3-1.{side}", True)) / 2   # palm centre

    def palm_normal():
        a = _vw(rig, f"finger2-1.{side}") - _vw(rig, f"wrist.{side}")
        b = _vw(rig, f"finger5-1.{side}") - _vw(rig, f"wrist.{side}")
        n = a.cross(b) if side == "L" else b.cross(a)
        return n.normalized()

    with bones_only():
        old_pole = arm.pole.location.copy()
        if pole is not None:                          # elbow direction for this pose (a world point)
            arm.pole.location = Vector(pole)
        try:
            return _place(arm, rig, side, point, hp, palm_normal, normal, wrist_hint, iters, wrist_range, stiff)
        finally:
            arm.pole.location = old_pole


def _place(arm, rig, side, point, hp, palm_normal, normal, wrist_hint, iters, wrist_range, stiff):
    """Wrist limited to +-wrist_range degrees around the hint, and a straight wrist is preferred (stiff per
    degree): the arm reaches, the wrist only finishes the pose (an unlimited search bent wrists back 60+)."""
    bpy.context.view_layer.update()
    tgt = Vector(point) - (hp() - _vw(rig, f"lowerarm02.{side}", True))
    wb = arm.wrist
    best = None
    old_loc = arm.target.location.copy()
    old_rot = wb.rotation_euler.copy()
    for _ in range(iters):
        arm.target.location = tgt
        bpy.context.view_layer.update()
        hx, hy, hz = wrist_hint

        def cost(e):
            wb.rotation_euler = Euler([math.radians(v) for v in e])
            bpy.context.view_layer.update()
            c = (hp() - Vector(point)).length
            if normal is not None:
                c += 0.03 * (1 - palm_normal().dot(-Vector(normal).normalized()))
            c += stiff * (abs(e[0]) + abs(e[1]) + abs(e[2]))
            return c
        best = None
        R = wrist_range
        grid = (-R, -R / 2, 0, R / 2, R)
        for ax in grid:                               # coarse: 5 x 5 x 5
            for az in grid:
                for ay in grid:
                    e = (hx + ax, hy + ay, hz + az)
                    c = cost(e)
                    if best is None or c < best[0]:
                        best = (c, e)
        for step in (10, 4):                          # refine around the best
            cx, cy, cz = best[1]
            for dx in (-step, 0, step):
                for dz in (-step, 0, step):
                    for dy in (-step, 0, step):
                        e = (cx + dx, cy + dy, cz + dz)
                        if max(abs(e[0] - hx), abs(e[1] - hy), abs(e[2] - hz)) > R:
                            continue
                        c = cost(e)
                        if c < best[0]:
                            best = (c, e)
        wb.rotation_euler = Euler([math.radians(v) for v in best[1]])
        bpy.context.view_layer.update()
        tgt = tgt + (Vector(point) - hp())
    arm.target.location = old_loc
    wb.rotation_euler = old_rot
    bpy.context.view_layer.update()
    return tgt, best[1]
