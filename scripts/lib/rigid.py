"""Rigid-body falls of box-shaped objects, simulated once in a scratch scene and replayed as plain keyframes
(docs/SIM_AND_REALISM_NOTES.md; first used for domino_chain, 2026-12-20).

  sim = simulate([{"size": (t, w, h), "x": 0.0}, ...], push=(0, 2.0), seconds=3)   # dominoes fall toward +X
  play(obj, sim, i, time_of_frame, f0, f1)      # any time warp: slow motion is just a slower time_of_frame

Lengths are multiplied by SCALE and so is gravity: times stay real, and Bullet's fixed collision margin and sleep limits
stop mattering for millimetre-sized pieces. Object origins are the middle of the base (what a standing piece rests on).
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

SCALE = 20.0
FPS = 240


def simulate(pieces, push=None, seconds=3.0, friction=0.5, bounce=0.8, floor_bounce=0.05, margin=0.0):
    """Returns {"fps", "tf": [[(Vector base point, Quaternion), ...] per piece]}.
    Bullet multiplies the two bounces (0.8 x 0.8 = 0.64 between dominoes); hard dominoes need it: with dead hits a 1.5x
    chain stalls, because each hit hands over only about a tenth of its energy.
    push = (piece index, degrees): that piece starts tilted by so many degrees toward +X (a nudge past its balance)."""
    home = bpy.context.window.scene
    sc = bpy.data.scenes.new("RigidScratch")
    bpy.context.window.scene = sc
    sc.render.fps = FPS
    sc.gravity = (0, 0, -9.81 * SCALE)
    n = int(seconds * FPS)
    sc.frame_start, sc.frame_end = 1, n + 1
    bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    rw.substeps_per_frame, rw.solver_iterations = 12, 60
    rw.point_cache.frame_start, rw.point_cache.frame_end = 1, n + 1
    made = []
    light = min(p["size"][0] * p["size"][1] * p["size"][2] for p in pieces)

    def body(size, loc, kind, tilt=0.0):
        sx, sy, sz = (v * SCALE for v in size)
        me = bpy.data.meshes.new("rb")
        co = [(x * sx / 2, y * sy / 2, z * sz / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        me.from_pydata(co, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o = bpy.data.objects.new("rb", me)
        sc.collection.objects.link(o)
        base = Vector(loc) * SCALE
        if tilt:                                     # about the bottom edge on the +X side
            edge = base + Vector((sx / 2, 0, 0))
            o.matrix_world = (Matrix.Translation(edge) @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Translation(Vector((-sx / 2, 0, sz / 2))))
        else:
            o.location = base + Vector((0, 0, sz / 2))
        bpy.context.view_layer.objects.active = o
        bpy.ops.rigidbody.object_add(type=kind)
        rb = o.rigid_body
        rb.collision_shape, rb.friction, rb.restitution = "BOX", friction, (bounce if kind == "ACTIVE" else floor_bounce)
        rb.use_margin, rb.collision_margin = True, margin
        if kind == "ACTIVE":
            rb.mass = size[0] * size[1] * size[2] / light                # only ratios matter; lightest piece = 1
            rb.linear_damping = rb.angular_damping = 0.01
            rb.use_deactivation = False
        made.append(o)
        return o

    body((400 / SCALE, 400 / SCALE, 1.0), (0, 0, -1.0), "PASSIVE")
    obs = [body(p["size"], (p["x"], p.get("y", 0.0), p.get("z", 0.0)), p.get("kind", "ACTIVE"),
                math.radians(push[1]) if push and push[0] == i else 0.0) for i, p in enumerate(pieces)]
    tf = [[] for _ in obs]
    for f in range(1, n + 2):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for i, o in enumerate(obs):
            m = o.evaluated_get(dg).matrix_world
            q = m.to_quaternion()
            tf[i].append(((m.translation + q @ Vector((0, 0, -pieces[i]["size"][2] * SCALE / 2))) / SCALE, q))
    bpy.context.window.scene = home
    for o in made:
        bpy.data.meshes.remove(o.data)
    bpy.data.scenes.remove(sc)
    return {"fps": FPS, "tf": tf, "pieces": pieces}


def sample(sim, i, t):
    """(base point, quaternion) of piece i at sim time t seconds (interpolated, clamped)."""
    a = sim["tf"][i]
    x = max(0.0, min(len(a) - 1.0, t * sim["fps"]))
    k = min(int(x), len(a) - 2)
    (p0, q0), (p1, q1) = a[k], a[k + 1]
    return p0.lerp(p1, x - k), q0.slerp(q1, x - k)


def tilt(sim, i, t):
    """Degrees piece i leans away from upright."""
    return math.degrees((sample(sim, i, t)[1] @ Vector((0, 0, 1))).angle(Vector((0, 0, 1))))


def time_when(sim, i, deg):
    """First time piece i leans `deg` degrees (None if it never does)."""
    for k in range(len(sim["tf"][i])):
        if tilt(sim, i, k / sim["fps"]) >= deg:
            return k / sim["fps"]
    return None


def play(obj, sim, i, time_of_frame, f0, f1, origin=(0, 0, 0)):
    """Key obj on every frame f0..f1 from the simulation; `origin` is where the sim's (0, 0, 0) sits in the set."""
    obj.rotation_mode = "QUATERNION"
    last = None
    for f in range(f0, f1 + 1):
        p, q = sample(sim, i, time_of_frame(f))
        if last is not None and q.dot(last) < 0:
            q = Quaternion(-Vector(q))               # same turn, short way round
        last = q
        obj.location = Vector(origin) + p
        obj.rotation_quaternion = q
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_quaternion", frame=f)
