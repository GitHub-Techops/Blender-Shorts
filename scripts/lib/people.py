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
        """Pose bone whose name ends with `short` (+ optional _NN index), e.g. 'head', 'upperarm_l', 'Head'."""
        import re
        pat = re.compile(rf"(^|_){re.escape(short)}(_\d+)?$")
        for b in self.rig.pose.bones:
            if pat.search(b.name):
                return b
        raise KeyError(f"{self.key}: no bone '{short}'")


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
