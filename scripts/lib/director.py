"""Build a shot from its manifest entry (script.json shot fields) with the reusable libraries.

    from lib import director
    warnings = director.build_shot(shot_dict, frames, quality="final", script=script_dict)

Steps: reset scene -> load assets (assets/catalog.json; every file goes through common.asset() so credits are
tracked) -> character action/expression -> environment + lighting scaled to the subject -> object motion ->
camera rig, framing and move -> checks (returned) -> render profile. Errors name the field and the known values.
Blender-only code lives here; topic and script writing never touch it.
"""
import json
import math
import os

import bpy
from mathutils import Euler, Vector

from . import anim, camera, common, config, motion, stage, xray

CATALOG_PATH = os.path.join(common.ROOT, "assets", "catalog.json")
EXPRESSIONS = {
    # ARKit face units (MPFB faceunits01). Realistic and fairly subtle; strong emotions get graphic devices (lib/fx).
    "neutral": {},
    "surprised": {"browInnerUp": 0.8, "browOuterUpLeft": 0.7, "browOuterUpRight": 0.7, "eyeWideLeft": 0.6,
                  "eyeWideRight": 0.6, "jawOpen": 0.3},
    "scared": {"browInnerUp": 0.9, "eyeWideLeft": 0.7, "eyeWideRight": 0.7, "mouthStretchLeft": 0.5,
               "mouthStretchRight": 0.5, "jawOpen": 0.15},
    "confused": {"browDownLeft": 0.6, "browOuterUpRight": 0.6, "mouthPressLeft": 0.4, "eyeSquintLeft": 0.3,
                 "mouthLeft": 0.3},
    "happy": {"mouthSmileLeft": 0.75, "mouthSmileRight": 0.75, "cheekSquintLeft": 0.4, "cheekSquintRight": 0.4,
              "eyeSquintLeft": 0.2, "eyeSquintRight": 0.2},
    "pain": {"browDownLeft": 0.9, "browDownRight": 0.9, "eyeSquintLeft": 0.9, "eyeSquintRight": 0.9,
             "eyeBlinkLeft": 0.75, "eyeBlinkRight": 0.75, "mouthStretchLeft": 0.65, "mouthStretchRight": 0.65,
             "noseSneerLeft": 0.7, "noseSneerRight": 0.7, "jawOpen": 0.12, "browInnerUp": 0.4},
}


class ShotError(Exception):
    pass


def _log(msg):
    print(f"[director] {msg}", flush=True)


def catalog():
    with open(CATALOG_PATH, encoding="utf-8") as fh:
        c = json.load(fh)
    return {**c["characters"], **c["props"]}, c["environments"]


class Placed:
    """A loaded asset: root object (moved/animated), meshes (framing, checks), optional rig/basemesh."""

    def __init__(self, name, root, meshes, rig=None, basemesh=None):
        self.name, self.root, self.meshes, self.rig, self.basemesh = name, root, meshes, rig, basemesh


# ================================================================ loaders
def _mesh_children(root):
    """Visible geometry of a model (meshes, plus curves such as flagella or DNA strands)."""
    return [o for o in [root] + list(root.children_recursive)
            if o.type in ("MESH", "CURVE") and not o.hide_render]


def _world_box(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return lo, hi


def load_gltf(name, entry):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset(*entry["path"].split("/")))
    new = [o for o in bpy.data.objects if o not in before]
    keep = entry.get("keep_meshes")                # e.g. a pack with LOD copies: keep only these
    if keep:
        drop = [o for o in new if o.type == "MESH" and not any(o.name.startswith(k) for k in keep)]
        for o in drop:
            bpy.data.objects.remove(o, do_unlink=True)
        new = [o for o in new if o not in drop]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None or o.parent not in new:
            mw = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = mw
    fix = entry.get("rotation_fix", [0, 0, 0])
    root.rotation_euler = Euler([math.radians(a) for a in fix])
    bpy.context.view_layer.update()
    meshes = _mesh_children(root)
    if not meshes:
        raise ShotError(f"asset '{name}': {entry['path']} has no meshes")
    lo, hi = _world_box(meshes)
    k = entry.get("size_m", 1.0) / max(hi - lo)
    root.scale = (k, k, k)
    bpy.context.view_layer.update()
    lo, hi = _world_box(meshes)
    root.location -= Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))     # origin = bottom centre
    bpy.context.view_layer.update()
    return Placed(name, root, meshes)


def load_mpfb(name, entry, spec):
    from . import character
    basemesh, rig = character.build_character(entry["cast"])
    root = rig or basemesh
    root.name = name
    action = spec.get("action", "stand")
    if rig is not None:
        if action == "stand":
            character.arms_down(rig)
        elif action.startswith("pose:"):
            character.apply_pose(rig, action[5:])
        elif action != "sit":
            raise ShotError(f"asset '{name}': unknown action '{action}' (stand | sit | pose:<MPFB pose>)")
    expr = spec.get("expression")
    if expr and expr != "neutral":
        character.load_face_units(basemesh)
        units = EXPRESSIONS[expr]
        have = set(basemesh.data.shape_keys.key_blocks.keys()) if basemesh.data.shape_keys else set()
        missing = sorted(set(units) - have)
        if missing:
            _log(f"WARNING expression '{expr}': face units not on the mesh: {missing}")
        character.face_keys(basemesh, [(1, units)])
    meshes = [o for o in [root] + list(root.children_recursive) if o.type == "MESH" and not o.hide_render]
    return Placed(name, root, meshes, rig=rig, basemesh=basemesh)


def _mat(name, color, **kw):
    from . import skin
    return skin._principled(name, color, **kw)


def _sphere(name, r, loc, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def proc_cell(name, entry, spec):
    s = entry.get("size_m", 1.2) / 2
    cell = _sphere(name, s, (0, 0, s), _mat(name + ".membrane", (0.95, 0.55, 0.6), rough=0.3, sss=0.4, coat=0.5))
    nuc = _sphere(name + ".nucleus", s * 0.42, (s * 0.2, -s * 0.7, s * 1.2), _mat(name + ".nuc", (0.45, 0.2, 0.7)))
    nuc.parent = cell
    nuc.matrix_parent_inverse = cell.matrix_world.inverted()
    return Placed(name, cell, [cell, nuc])


def proc_rbc(name, entry, spec):
    """Biconcave disc from the Evans-Fung thickness profile (thick rim, thin dimpled centre)."""
    d = entry.get("size_m", 0.3)
    R, rings, segs = d / 2, 24, 64
    c0, c1, c2 = 0.207, 2.003, -1.123                  # per unit radius; thickness = R*sqrt(1-p^2)*(c0+c1 p^2+c2 p^4)

    def half_t(p):
        return 0.5 * R * math.sqrt(max(1 - p * p, 0.0)) * (c0 + c1 * p * p + c2 * p ** 4)
    ps = [math.sin(0.5 * math.pi * i / rings) for i in range(rings + 1)]   # denser towards the rim
    verts, faces = [], []
    for side in (1, -1):
        verts.append((0, 0, side * half_t(0)))
        for p in ps[1:-1]:
            for j in range(segs):
                a = 2 * math.pi * j / segs
                verts.append((R * p * math.cos(a), R * p * math.sin(a), side * half_t(p)))
    rim0 = len(verts)
    for j in range(segs):
        a = 2 * math.pi * j / segs
        verts.append((R * math.cos(a), R * math.sin(a), 0.0))
    n = len(ps) - 2                                   # rings per side (without centre and rim)
    for s, side in enumerate((1, -1)):
        base = s * (1 + n * segs)
        ring = lambda k, j: base + 1 + k * segs + j % segs
        for j in range(segs):
            f = (base, ring(0, j), ring(0, j + 1))
            faces.append(f if side > 0 else f[::-1])
            for k in range(n - 1):
                q = (ring(k, j), ring(k + 1, j), ring(k + 1, j + 1), ring(k, j + 1))
                faces.append(q if side > 0 else q[::-1])
            q = (ring(n - 1, j), rim0 + j, rim0 + (j + 1) % segs, ring(n - 1, j + 1))
            faces.append(q if side > 0 else q[::-1])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location.z = half_t(0.75)
    for poly in me.polygons:
        poly.use_smooth = True
    o.data.materials.append(_mat(name + ".mat", config.color("vessel"), rough=0.35, sss=0.3, coat=0.3))
    return Placed(name, o, [o])


def proc_arrow(name, entry, spec):
    from . import joint
    o = joint.arrow(name, length=entry.get("size_m", 0.6) / 0.6 * 1.6)
    k = entry.get("size_m", 0.6) / 1.6
    o.scale = (k, k, k)
    return Placed(name, o, [o])


def proc_text(name, entry, spec):
    from . import fx
    p = spec.get("params", {})
    o = fx.text3d(name, p.get("text", "?"), (0, 0, p.get("size", 0.3) / 2), size=p.get("size", 0.3),
                  color=config.color(p.get("color", "text_yellow")), extrude=p.get("size", 0.3) * 0.04,
                  font=os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf"))
    o.rotation_mode = "XYZ"                        # upright, readable from -Y (text3d's facing=-Y is degenerate)
    o.rotation_euler = (math.pi / 2, 0, 0)
    return Placed(name, o, [o])


def _bio(builder):
    def make(name, entry, spec):
        from . import bio
        kw = dict(spec.get("params", {}))
        size = entry.get("size_m")
        arg = {"bacterium": "length", "virus": "diameter", "dna": "length", "neuron": "size",
               "white_blood_cell": "diameter"}[builder]
        if size and arg not in kw:
            kw[arg] = size
        root = getattr(bio, builder)(name, **kw)
        return Placed(name, root, _mesh_children(root))
    return make


PROCEDURAL = {"bio_cell": proc_cell, "bio_red_blood_cell": proc_rbc, "fx_arrow": proc_arrow, "fx_text": proc_text,
              "bio_bacteria": _bio("bacterium"), "bio_virus": _bio("virus"), "bio_dna": _bio("dna"),
              "bio_neuron": _bio("neuron"), "bio_white_blood_cell": _bio("white_blood_cell"),
              "fx_dial": lambda name, entry, spec: _dial(name, entry, spec)}


def _dial(name, entry, spec):
    from . import fx
    p = spec.get("params", {})
    root, needle = fx.thermostat_dial(name, size=entry.get("size_m", 0.6), value=p.get("value", 37.0))
    return Placed(name, root, _mesh_children(root))


def load_asset(spec, cat):
    aid = spec["id"]
    name = spec.get("name", aid)
    if aid not in cat:
        raise ShotError(f"unknown asset '{aid}' (known: {sorted(cat)})")
    entry = cat[aid]
    if entry.get("status") != "available":
        raise ShotError(f"asset '{aid}' is {entry.get('status')}: {entry.get('note', 'not in the library yet')}")
    loader = entry["loader"]
    if loader == "gltf":
        p = load_gltf(name, entry)
    elif loader == "mpfb":
        if entry.get("license_key"):
            common.asset(*entry["license_key"].split("/"))           # record for credits (CC0 MakeHuman assets)
        p = load_mpfb(name, entry, spec)
    elif loader == "procedural":
        p = PROCEDURAL[aid](name, entry, spec)
    else:
        raise ShotError(f"asset '{aid}': unknown loader '{loader}'")
    r = p.root
    if r.rotation_mode == "QUATERNION":            # keep a builder's facing (e.g. 3D text) when switching
        r.rotation_euler = r.rotation_quaternion.to_euler()
    elif r.rotation_mode == "AXIS_ANGLE":
        raise ShotError(f"asset '{aid}': axis-angle rotation not supported")
    r.rotation_mode = "XYZ"
    if "rotation" in spec:
        r.rotation_euler = (Euler([math.radians(a) for a in spec["rotation"]]).to_matrix()
                            @ r.rotation_euler.to_matrix()).to_euler()
    if "scale" in spec:
        r.scale = Vector(r.scale) * spec["scale"]
    if "location" in spec:
        r.location = Vector(r.location) + Vector(spec["location"])
    mat = spec.get("material") or entry.get("material")
    if mat:
        apply_material(p, mat)
    bpy.context.view_layer.update()
    _log(f"asset {name} ({aid}, {loader})")
    return p


def apply_material(p, preset):
    if preset == "xray":
        m = xray.xray_skin(p.name + ".xray")
    elif preset == "bone":
        m = xray.bone(p.name + ".bone")
    elif preset == "silhouette":                   # flat matte figure for diagrams
        m = _mat(p.name + ".silhouette", (0.10, 0.20, 0.42), rough=0.9)
    elif preset.startswith("glow_"):
        m = xray.glow(p.name + "." + preset, preset[5:])
    else:
        raise ShotError(f"material preset '{preset}' unknown (xray, bone, silhouette, glow_magenta, glow_red, glow_blue)")
    for o in p.meshes:
        o.data.materials.clear()
        o.data.materials.append(m)


# ================================================================ environments
def env_studio(params, centre, radius, lighting, frames):
    color = config.color(params.get("color", "light_blue"))
    stage.cyclorama(color=color)
    scale = max(radius / 0.8, 0.12) * params.get("light_scale", 1.0)
    key, fill, rim = stage.studio_lights(target=tuple(centre), scale=scale, preset=lighting)
    backdrop = bpy.data.objects.get("Backdrop")
    if backdrop is not None:                       # Cycles light linking: rim edges the subject only
        col = bpy.data.collections.new("RimSkips")
        col.objects.link(backdrop)
        rim.light_linking.receiver_collection = col
        col.collection_objects[0].light_linking.link_state = "EXCLUDE"
    strength = config.style()["lighting"][lighting].get("hdri_strength", 0.3)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=strength)


def env_living(params, centre, radius, lighting, frames):
    from . import room
    room.import_room()
    room.daylight()


def _world(fn_name):
    def make(params, centre, radius, lighting, frames):
        from . import worlds
        return getattr(worlds, fn_name)(params, centre, radius, lighting, frames)
    return make


ENVIRONMENTS = {"env_studio_neutral": env_studio, "env_home_living": env_living,
                "env_bloodstream": _world("bloodstream"), "env_cellular": _world("cellular"),
                "env_space": _world("space")}


# ================================================================ people framing
# Shot sizes for a character are body regions measured down from the top of the head:
# (metres from the top, region width). wide/extreme_wide frame the whole body.
REGIONS = {"medium": (0.95, 0.55), "close_up": (0.42, 0.42), "extreme_close_up": (0.26, 0.22)}
REGION_FILL = 0.82          # share of the frame the region fills (width or height, whichever is tighter)


def region_pose(rig, p, size, direction):
    """Camera location and aim for a character at a shot size, from `direction` (subject -> camera)."""
    from . import room
    hw, hh = camera.half_fov(rig.cam.data.lens)
    lo, hi = _world_box(p.meshes)
    if size in REGIONS:
        drop, width = REGIONS[size]
        head = (room.bone_world(p.rig, "head") + room.bone_world(p.rig, "head", tail=True)) / 2
        top = room.bone_world(p.rig, "head", tail=True).z + 0.02
        centre = Vector((head.x, head.y, top - drop / 2))
        h, w = drop, width
    else:
        centre = (lo + hi) / 2
        h = hi.z - lo.z
        w = max(hi.x - lo.x, hi.y - lo.y)
        if size == "extreme_wide":
            h, w = h * 2.2, w * 2.2
    dist = max(h / (2 * math.tan(hh) * REGION_FILL), w / (2 * math.tan(hw) * REGION_FILL))
    return centre + direction * dist, centre


# ================================================================ shot
def subject_of(shot, placed):
    if not placed:
        return None
    name = shot.get("subject") or next(iter(placed))
    if name == "*":                                # the whole group (all assets of the shot)
        return Placed("all assets", None, [o for p in placed.values() for o in p.meshes])
    if name not in placed:
        raise ShotError(f"subject '{name}' is not one of the shot's assets {sorted(placed)}")
    return placed[name]


def _range(m, frames):
    a = 1 + round(m.get("start", 0.0) * (frames - 1))
    b = 1 + round(m.get("end", 1.0) * (frames - 1))
    return a, max(b, a + 1)


def build_shot(shot, frames, quality="final", script=None):
    """Build the shot in a fresh scene. Returns camera/framing warnings (list of strings)."""
    if frames < 2:
        raise ShotError(f"shot needs at least 2 frames (got {frames})")
    cat, envs = catalog()
    common.reset_scene()
    common.setup_render("CYCLES", samples=config.render_profile(quality)["samples"])

    placed = {}
    for spec in shot.get("assets", []):
        p = load_asset(spec, cat)
        if p.name in placed:
            raise ShotError(f"two assets named '{p.name}': give one a 'name'")
        placed[p.name] = p
    env = shot.get("environment")
    if env not in ENVIRONMENTS:
        raise ShotError(f"environment '{env}' not buildable (available: {sorted(ENVIRONMENTS)})")
    lighting = shot.get("lighting", "studio_soft")
    if lighting not in config.style()["lighting"]:
        raise ShotError(f"lighting '{lighting}' unknown")
    if envs[env].get("license_key"):
        common.asset(*envs[env]["license_key"].split("/"))
    if env == "env_home_living":                  # seat first: the subject must be measured where it ends up
        for s in shot.get("assets", []):
            p = placed[s.get("name", s["id"])]
            if p.rig is not None and s.get("action") == "sit":
                from . import room
                room.seat(p.rig)
        bpy.context.view_layer.update()
    sub = subject_of(shot, placed)
    if sub is not None and sub.meshes:
        lo, hi = _world_box(sub.meshes)
        centre, radius = (lo + hi) / 2, (hi - lo).length / 2
    else:
        centre, radius = Vector((0, 0, 1.0)), 0.8
    ENVIRONMENTS[env](shot.get("environment_params", {}), centre, radius, lighting, frames)

    for m in shot.get("motion", []):
        if m["target"] not in placed:
            raise ShotError(f"motion target '{m['target']}' is not an asset of this shot")
        f0, f1 = _range(m, frames)
        motion.animate(placed[m["target"]].root, m["preset"], f0, f1, **m.get("params", {}))

    cam = shot.get("camera", {"move": "static"})
    direction = Vector(cam.get("direction") or envs[env].get("camera_direction", (0, -1, 0.12))).normalized()
    rig = camera.Rig.create(location=tuple(centre + direction * 5), target=tuple(centre), lens=cam.get("lens"))
    start_size, end_size = cam.get("start", "medium"), cam.get("end")
    kw = dict(cam.get("params", {}))
    for k in ("easing", "ramp", "overshoot", "static"):
        if k in cam:
            kw[k] = cam[k]
    if sub is not None and sub.rig is not None:   # people: shot sizes are body regions
        loc, tgt = region_pose(rig, sub, start_size, direction)
        rig.cam.location, rig.target.location = loc, tgt
        if cam["move"] in ("push_in", "pull_back", "dolly") and end_size:
            loc1, tgt1 = region_pose(rig, sub, end_size, direction)
            cam = dict(cam, move="move_to")
            kw.update(loc=loc1, target=tgt1)
    elif sub is not None and sub.meshes:
        camera.frame(rig, sub.meshes, size=start_size, direction=direction, measure="extent")
        if cam["move"] in ("push_in", "pull_back", "dolly") and end_size:
            kw.update(end_size=end_size, subject=sub.meshes, measure="extent")
    if cam.get("dof"):
        rig.dof(fstop=cam["dof"] if not isinstance(cam["dof"], bool) else 2.8)
    if cam["move"] == "top_down" and sub is not None:
        kw.setdefault("subject", sub.meshes)
    if cam["move"] == "follow":
        kw["subject"] = placed[kw.pop("target", sub.name)].root
    camera.move(rig, cam["move"], 1, frames, **kw)

    warnings = []
    if sub is not None and sub.meshes:
        close = cam.get("end") in ("close_up", "extreme_close_up") or cam.get("start") in ("close_up", "extreme_close_up") \
            or cam["move"] == "macro_dive"
        target = sub.meshes
        if sub.rig is not None and close:          # a person's close-up: the eyes must stay in the safe area
            target = [o for o in sub.meshes if "high-poly" in o.name or o.name.lower().endswith("eyes")] or target
        warnings = camera.check(rig, [(sub.name, target)], 1, frames, ignore=("Backdrop",),
                                allow_crop=[sub.name] if close else [],
                                set_edges=env in ("env_studio_neutral", "env_bloodstream"))
    profile = shot.get("render_profile") or (script or {}).get("render_profile") or quality
    anim.shot_render_settings(frames, quality=profile)
    bpy.context.scene.frame_set(1)
    _log(f"built: env={env} lighting={lighting} assets={sorted(placed)} camera={cam['move']} profile={profile}")
    return warnings


def flat_shots(script):
    return [s for b in script["beats"] for s in b["shots"]]


def is_director_shot(shot):
    return not shot.get("custom") and any(k in shot for k in ("environment", "assets", "camera", "motion"))
