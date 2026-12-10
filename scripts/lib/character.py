"""Build MPFB (MakeHuman) characters from a small spec dict (run inside Blender with MPFB enabled)."""
import bpy

from bl_ext.user_default.mpfb.services import HumanService, ObjectService, AssetService  # noqa: F401
from bl_ext.user_default.mpfb.services import AnimationService

# Reusable cast. Keep each character distinctive by clothes and hair colour, not facial detail.
CAST = {
    "woman": {
        "name": "Woman",
        "phenotype": {"gender": 0.0, "age": 0.5, "muscle": 0.5, "weight": 0.45, "height": 0.45,
                      "proportions": 0.6, "cupsize": 0.5, "firmness": 0.5,
                      "race": {"asian": 0.1, "caucasian": 0.8, "african": 0.1}},
        "skin": "young_caucasian_female.mhmat",
        "hair": "ponytail01.mhclo",
        "eyebrows": "eyebrow001.mhclo",
        "eyelashes": "eyelashes01.mhclo",
        "eyes_material": "brown",
        "clothes": ["female_casualsuit01.mhclo", "shoes01.mhclo"],
        # Our own logo-free coral tee (tools/make_woman_tee.py), swapped in after MPFB loads the outfit.
        "texture_swaps": {"female_casualsuit01_diffuse": "characters/woman/woman_outfit_diffuse.png"},
    },
    "older_man": {
        "name": "OlderMan",
        "phenotype": {"gender": 1.0, "age": 0.85, "muscle": 0.45, "weight": 0.6, "height": 0.5,
                      "proportions": 0.5, "cupsize": 0.5, "firmness": 0.5,
                      "race": {"asian": 0.1, "caucasian": 0.8, "african": 0.1}},
        "skin": "old_caucasian_male.mhmat",
        "hair": "short02.mhclo",
        "eyebrows": "eyebrow009.mhclo",
        "eyelashes": "eyelashes02.mhclo",
        "eyes_material": "grey",
        "clothes": ["male_casualsuit03.mhclo", "shoes02.mhclo"],
    },
    # Phase 4 (2026-12-10). MPFB age: 0 = 1 yr, 0.1875 = 11 yrs, 0.5 = 25 yrs, 1 = 90 yrs.
    "man": {
        "name": "Man",
        "phenotype": {"gender": 1.0, "age": 0.56, "muscle": 0.55, "weight": 0.5, "height": 0.55,
                      "proportions": 0.6, "cupsize": 0.5, "firmness": 0.5,
                      "race": {"asian": 0.25, "caucasian": 0.6, "african": 0.15}},
        "skin": "young_caucasian_male.mhmat",
        "hair": "short04.mhclo",
        "eyebrows": "eyebrow010.mhclo",
        "eyelashes": "eyelashes02.mhclo",
        "eyes_material": "brown",
        "clothes": ["male_casualsuit06.mhclo", "shoes03.mhclo"],
        # Our own plain forest-green tee (tools/make_outfit.py man): MakeHuman logo painted out.
        "texture_swaps": {"male_casualsuit06_diffuse": "characters/man/man_outfit_diffuse.png"},
    },
    "child": {
        "name": "Child",
        "phenotype": {"gender": 0.7, "age": 0.15, "muscle": 0.5, "weight": 0.5, "height": 0.5,
                      "proportions": 0.5, "cupsize": 0.5, "firmness": 0.5,
                      "race": {"asian": 0.3, "caucasian": 0.5, "african": 0.2}},
        "skin": "young_caucasian_male.mhmat",
        "hair": "short02.mhclo",
        "eyebrows": "eyebrow001.mhclo",
        "eyelashes": "eyelashes01.mhclo",
        "eyes_material": "brown",
        "clothes": ["male_casualsuit04.mhclo", "shoes01.mhclo"],
        # Our own plain purple tee (tools/make_outfit.py child): MakeHuman logo painted out.
        "texture_swaps": {"male_casualsuit04_diffuse": "characters/child/child_outfit_diffuse.png"},
    },
}


def build_character(key, location=(0, 0, 0), rig="default", subdiv_levels=1):
    """Create the character, return (basemesh, armature or None)."""
    spec = CAST[key]
    info = HumanService._create_default_human_info_dict()
    info["name"] = spec["name"]
    info["phenotype"] = spec["phenotype"]
    info["rig"] = rig or ""
    info["eyes"] = "high-poly.mhclo"
    info["eyebrows"] = spec["eyebrows"]
    info["eyelashes"] = spec["eyelashes"]
    info["teeth"] = "teeth_base.mhclo"
    info["tongue"] = ""
    info["hair"] = spec["hair"]
    info["clothes"] = list(spec["clothes"])
    info["skin_mhmat"] = spec["skin"]
    info["skin_material_type"] = "ENHANCED_SSS"
    info["eyes_material_type"] = "MAKESKIN"     # texture-based eyes (procedural eyes are not 5.2-clean)
    info["eyes_material_settings"] = {}
    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = subdiv_levels
    basemesh = HumanService.deserialize_from_dict(info, settings)
    rig_obj = ObjectService.find_object_of_type_amongst_nearest_relatives(basemesh, "Skeleton")
    swap_textures(spec.get("texture_swaps", {}))
    root = rig_obj or basemesh
    root.location = location
    return basemesh, rig_obj


def swap_textures(swaps):
    """Replace images whose file name contains a key with our own texture (path relative to assets/)."""
    from lib.common import asset
    for img in bpy.data.images:
        for needle, rel in swaps.items():
            if needle in (img.filepath or img.name):
                img.filepath = asset(*rel.split("/"))
                img.reload()


def relax_arms(rig_obj, degrees=62.0):
    """Bring the arms down from MPFB's A-pose to hang naturally at the sides.
    The rotation axis is found numerically: whichever local axis lowers the hand the most."""
    import math
    from mathutils import Euler
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        bone = rig_obj.pose.bones["upperarm01." + side]
        hand = rig_obj.pose.bones["lowerarm02." + side]
        best = None
        for axis in range(3):
            for sign in (1, -1):
                e = [0.0, 0.0, 0.0]
                e[axis] = sign * math.radians(degrees)
                bone.rotation_mode = "XYZ"
                bone.rotation_euler = Euler(e)
                bpy.context.view_layer.update()
                z = (rig_obj.matrix_world @ hand.tail).z
                if best is None or z < best[0]:
                    best = (z, axis, sign)
        e = [0.0, 0.0, 0.0]
        e[best[1]] = best[2] * math.radians(degrees)
        bone.rotation_euler = Euler(e)
    bpy.context.view_layer.update()


def apply_pose(rig_obj, pose_name):
    """Apply one of the installed BVH poses (e.g. 'callharvey3d_sittingnatural') to a default rig."""
    path = AssetService.find_asset_absolute_path(pose_name + ".bvh", "poses")
    if path is None:
        raise FileNotFoundError(pose_name)
    bpy.context.view_layer.objects.active = rig_obj
    AnimationService.import_bvh_file_as_pose(rig_obj, path)


def set_expression(basemesh, units):
    """units: {"mouthSmileLeft": 0.6, ...} ARKit face-unit shape keys if loaded on the mesh."""
    keys = basemesh.data.shape_keys.key_blocks if basemesh.data.shape_keys else {}
    for name, value in units.items():
        if name in keys:
            keys[name].value = value


def load_face_units(basemesh):
    """Load the 52 ARKit face units (eyeBlinkLeft, mouthSmileLeft, browDownLeft, ...) as shape keys and
    pass them on to eyebrows and eyelashes so those follow the face."""
    from bl_ext.user_default.mpfb.services.faceservice import FaceService
    FaceService.load_targets(basemesh, load_microsoft_visemes=False, load_arkit_faceunits=True)
    FaceService.interpolate_targets(basemesh)


def face_keys(basemesh, frames_units):
    """Keyframe face units on the body and on every child mesh that has the same shape key.
    frames_units: [(frame, {"eyeBlinkLeft": 0.9, ...}), ...]"""
    rig = basemesh.parent
    meshes = [basemesh] + ([o for o in rig.children if o.type == "MESH" and o is not basemesh] if rig else [])
    for frame, units in frames_units:
        for m in meshes:
            if not m.data.shape_keys:
                continue
            kb = m.data.shape_keys.key_blocks
            for name, value in units.items():
                if name in kb:
                    kb[name].value = value
                    kb[name].keyframe_insert("value", frame=frame)


def arm_ik(rig, side, location, name=None, pole=None, pole_angle=90.0):
    """Make the hand follow an empty: IK on the forearm through the whole arm (4 bones). Returns the empty.
    pole: world point the elbow should point towards (without one, crossed arms put the elbows inside the chest)."""
    tgt = bpy.data.objects.new(name or f"{rig.name}.hand_target.{side}", None)
    bpy.context.scene.collection.objects.link(tgt)
    tgt.empty_display_size = 0.05
    tgt.location = location
    con = rig.pose.bones[f"lowerarm02.{side}"].constraints.new("IK")
    con.target = tgt
    con.chain_count = 4
    if pole is not None:
        import math
        pt = bpy.data.objects.new(f"{tgt.name}.pole", None)
        bpy.context.scene.collection.objects.link(pt)
        pt.location = pole
        con.pole_target = pt
        con.pole_angle = math.radians(pole_angle)
    return tgt


def curl_fingers(rig, side, degrees, fingers=(2, 3, 4, 5), axis=0, frame=None):
    """Bend fingers (2 index .. 5 little) at all three joints around a local axis; keyframe if frame given."""
    import math
    for f in fingers:
        for seg in (1, 2, 3):
            b = rig.pose.bones[f"finger{f}-{seg}.{side}"]
            b.rotation_mode = "XYZ"
            e = list(b.rotation_euler)
            e[axis] = math.radians(degrees)
            b.rotation_euler = e
            if frame is not None:
                b.keyframe_insert("rotation_euler", frame=frame)


def arms_down(rig, degrees=7.0, forward=0.03, iterations=3):
    """Hang the arms at `degrees` from vertical, hands slightly forward (`forward` m per m of arm).
    Rotates each upper arm so the shoulder->wrist line points that way (relax_arms only lowers along the
    best single axis and stops near 25 degrees on the MPFB A-pose)."""
    import math
    from mathutils import Vector
    bpy.context.view_layer.update()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bone = rig.pose.bones["upperarm01." + side]
        bone.rotation_mode = "QUATERNION"
        for _ in range(iterations):
            bpy.context.view_layer.update()
            sh = rig.matrix_world @ bone.head
            wrist = rig.matrix_world @ rig.pose.bones["lowerarm02." + side].tail
            out = 1.0 if (wrist.x - sh.x) * sx >= 0 else -1.0       # keep the hand on its own side
            a = math.radians(degrees)
            want = Vector((sx * out * math.sin(a), -forward, -math.cos(a))).normalized()
            q_world = (wrist - sh).normalized().rotation_difference(want)
            m = (rig.matrix_world @ bone.matrix).to_quaternion()
            q_local = m.inverted() @ q_world @ m
            bone.rotation_quaternion = q_local @ bone.rotation_quaternion
    bpy.context.view_layer.update()
