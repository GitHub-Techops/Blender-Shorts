"""Downloaded cast (user's picks, 2026-12-15): scanned/rigged people from Sketchfab, all CC BY 4.0.

load(key) imports assets/characters/<key>/<key>.glb through common.asset() (credits tracked), converts it to
metres with the feet on the floor at `location`, drops importer leftovers, and returns a Person:
  .root (empty to move/turn), .rig (armature or None), .meshes, .height
Rest pose by default (the baked walk/dance/idle clips stay available as actions: keep_action=True plays them).
Renderpeople rigs: 89 bones (root, hip, spine_01..03, neck, head, jaw, eye_l/r, eyelid, upperarm/lowerarm/hand_l/r,
fingers, thigh/calf/foot); bone() finds a bone by its short name whatever the model prefix.
Rosalynx is a 2M-triangle static sculpt: decimated on load, no skeleton (posed as downloaded).
"""
import bpy
from mathutils import Vector

from . import common

PEOPLE = {
    "nathan":   {"sex": "male",   "name": "Nathan",   "look": "30s, light-blue tee, jeans (walk clip)"},
    "manuel":   {"sex": "male",   "name": "Manuel",   "look": "20s, grey tee, jeans (dance clip)"},
    "mike":     {"sex": "male",   "name": "Mike",     "look": "30s, hoodie, jeans (Mixamo rig)"},
    "carla":    {"sex": "female", "name": "Carla",    "look": "30s, blazer, grey trousers"},
    "claudia":  {"sex": "female", "name": "Claudia",  "look": "30s, white blouse, light trousers"},
    "sophia":   {"sex": "female", "name": "Sophia",   "look": "20s, white top, jeans (idle clip)"},
    "rosalynx": {"sex": "female", "name": "Rosalynx", "look": "pink hair, cap, crop top, denim shorts; static",
                 "decimate": 0.08},
}


class Person:
    def __init__(self, key, root, rig, meshes):
        self.key, self.root, self.rig, self.meshes = key, root, rig, meshes
        bpy.context.view_layer.update()
        zs = [(m.matrix_world @ Vector(c)).z for m in meshes for c in m.bound_box]
        self.height = max(zs) - min(zs)

    def bone(self, short):
        """Pose bone whose name ends with `short` (+ optional _NN index), e.g. 'head', 'upperarm_l', 'Head'.
        Renderpeople short names also work on Mixamo rigs (Mike): upperarm_l -> mixamorig_LeftArm_011."""
        import re
        for name in (short, MIXAMO.get(short)):
            if not name:
                continue
            pat = re.compile(rf"(^|_){re.escape(name)}(_\d+)?$")
            for b in self.rig.pose.bones:
                if pat.search(b.name):
                    return b
        raise KeyError(f"{self.key}: no bone '{short}'")


MIXAMO = {"hip": "Hips", "spine_01": "Spine", "spine_02": "Spine1", "spine_03": "Spine2", "neck": "Neck", "head": "Head",
          "upperarm_l": "LeftArm", "lowerarm_l": "LeftForeArm", "hand_l": "LeftHand",
          "upperarm_r": "RightArm", "lowerarm_r": "RightForeArm", "hand_r": "RightHand",
          "upperleg_l": "LeftUpLeg", "lowerleg_l": "LeftLeg", "foot_l": "LeftFoot",
          "upperleg_r": "RightUpLeg", "lowerleg_r": "RightLeg", "foot_r": "RightFoot"}
for _s, _side in (("l", "Left"), ("r", "Right")):                       # fingers (Mike, 2026-12-20)
    for _f in ("index", "middle", "ring", "pinky", "thumb"):
        for _k, _n in (("01", 1), ("02", 2), ("03", 3), ("end", 4)):
            MIXAMO[f"{_f}_{_k}_{_s}"] = f"{_side}Hand{_f.capitalize()}{_n}"


def load(key, location=(0, 0, 0), rot_z=0.0, keep_action=False):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("characters", key, f"{key}.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type == "MESH" and o.name.startswith("Icosphere") and o.parent is None]:
        new.remove(o)
        bpy.data.objects.remove(o)
    rig = next((o for o in new if o.type == "ARMATURE"), None)
    meshes = [o for o in new if o.type == "MESH"]
    if rig and not keep_action:
        if rig.animation_data:
            rig.animation_data.action = None
        for pb in rig.pose.bones:
            pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    spec = PEOPLE[key]
    if spec.get("decimate"):
        for m in meshes:
            d = m.modifiers.new("Decimate", "DECIMATE")
            d.ratio = spec["decimate"]
    # one root empty above the import's own top objects
    root = bpy.data.objects.new(f"{spec['name']}Root", None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    zs = [(m.matrix_world @ Vector(c)).z for m in meshes for c in m.bound_box]
    h = max(zs) - min(zs)
    s = 0.01 if h > 10 else 1.0                       # Renderpeople exports are in centimetres
    root.scale = (s, s, s)
    bpy.context.view_layer.update()
    zmin = min((m.matrix_world @ Vector(c)).z for m in meshes for c in m.bound_box)
    root.location = Vector(location) - Vector((0, 0, zmin))
    root.rotation_euler.z = rot_z
    return Person(key, root, rig, meshes)


# ================================================================ posing (world-axis turns on the rest pose)
class Poser:
    """pose(frame, upperarm_l=(rx, ry, rz), ...): degrees about WORLD axes (XYZ order) on top of the rest pose,
    so the same numbers work on every Renderpeople/Mixamo rig. Solvers find arm poses numerically:
    arms_down() hangs the arms from the T/A pose, reach() points an arm's hand at a world point."""

    def __init__(self, person):
        import math  # noqa: F401
        self.p, self.rig = person, person.rig
        bpy.context.view_layer.update()
        self.rest = {}
        for b in self.rig.pose.bones:
            b.rotation_mode = "QUATERNION"
            self.rest[b.name] = (b.rotation_quaternion.copy(), (self.rig.matrix_world @ b.matrix).to_quaternion())
        self.cur = {}

    def _set(self, short, deg):
        from math import radians
        from mathutils import Euler
        b = self.p.bone(short)
        q0, m = self.rest[b.name]
        qw = Euler([radians(v) for v in deg]).to_quaternion()
        b.rotation_quaternion = (m.inverted() @ qw @ m) @ q0
        self.cur[short] = tuple(deg)
        return b

    def pose(self, frame, **bones):
        for short, deg in bones.items():
            self._set(short, deg).keyframe_insert("rotation_quaternion", frame=frame)

    @staticmethod
    def after(parent_deg, world_deg):
        """Child turn (for pose()) that rotates the child by world_deg about world axes AFTER its parent was turned by
        parent_deg: e.g. an elbow bend about world X on an arm that already hangs down."""
        from math import degrees, radians
        from mathutils import Euler
        qp = Euler([radians(v) for v in parent_deg]).to_quaternion()
        q = Euler([radians(v) for v in world_deg]).to_quaternion()
        return tuple(degrees(v) for v in (qp.inverted() @ q @ qp).to_euler())

    def hold(self, frame):
        """Key every bone posed so far at its current value (holds a pose until the next keys)."""
        self.pose(frame, **dict(self.cur))

    def _tip(self, side):
        bpy.context.view_layer.update()
        h = self.p.bone(f"hand_{side}")
        return self.rig.matrix_world @ h.tail

    def solve_down(self, side, deg=None):
        """(rx, ry, rz) that hangs the upper arm nearly straight down (about 8 degrees out from the body)."""
        best = None
        for ry in range(-90, 91, 6):
            self._set(f"upperarm_{side}", (0, ry, 0))
            z = self._tip(side).z
            if best is None or z < best[0]:
                best = (z, ry)
        ry = best[1] - (8 if best[1] > 0 else -8)
        self._set(f"upperarm_{side}", (0, 0, 0))
        return (0, ry, 0)

    def solve_reach(self, side, target, bend=20):
        """Upper-arm turn (and a small elbow bend) that brings the hand tip closest to `target` (world point)."""
        target = Vector(target)
        best = None
        for rx in range(-90, 91, 10):
            for rz in range(-90, 91, 10):
                for ry in (-60, -30, 0, 30, 60):
                    self._set(f"upperarm_{side}", (rx, ry, rz))
                    d = (self._tip(side) - target).length
                    if best is None or d < best[0]:
                        best = (d, (rx, ry, rz))
        self._set(f"upperarm_{side}", (0, 0, 0))
        return best[1]
