"""Real hand skeleton (Sketchfab 'Hand Skeleton&Skin' by Novaky, CC BY 4.0) and things built from it:
the x-ray hand (bones + fitted glass skin shell) and single real bones for joint close-ups."""
import bmesh
import bpy
from mathutils import Vector

from . import common

HAND_LENGTH_M = 0.19
# Middle-finger knuckle bones, identified by their centre (x, z) in millimetres in the centred, real-size
# skeleton (fingers point -Z, thumb on +X). Measured in live step 210.
MIDDLE_METACARPAL_MM = (-14, 30)
MIDDLE_PROXIMAL_MM = (-8, -26)


def _bounds(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def load_bones():
    """Import the model, keep only the skeleton (drop its skin hand and debris), centre it, real size."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "hand_skeleton_skin", "scene.gltf"))
    meshes = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in [o for o in bpy.data.objects if o not in before and o.type != "MESH"]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    keep = []
    for o in [o for o in bpy.data.objects if o not in before and o.type == "MESH"]:
        cx = sum(v.co.x for v in o.data.vertices) / len(o.data.vertices)
        if cx < -3.0 or len(o.data.vertices) < 10:      # skin-hand pieces sit at x < -3; tiny debris
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    bpy.ops.object.join()
    bones = bpy.context.view_layer.objects.active
    bones.name = "Hand.bones"
    lo, hi = _bounds(bones)
    length = (hi - lo).z
    bones.location -= (lo + hi) / 2
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # centre first ...
    bones.scale = [HAND_LENGTH_M / length] * 3
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # ... then scale
    return bones


def skin_shell(bones, skin_thickness=0.042, voxel=0.010):
    """Fitted skin around the bones: scatter points, points -> volume -> mesh, smooth (Geometry Nodes)."""
    skin = bones.copy()
    skin.data = bones.data.copy()
    skin.name = "Hand.skin"
    bpy.context.scene.collection.objects.link(skin)
    tree = bpy.data.node_groups.new("SkinShell", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = tree.nodes
    gin, gout = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    scatter = n.new("GeometryNodeDistributePointsOnFaces")
    scatter.inputs["Density"].default_value = 4.0e6
    to_vol = n.new("GeometryNodePointsToVolume")
    to_vol.inputs["Radius"].default_value = HAND_LENGTH_M * skin_thickness
    to_vol.inputs["Voxel Size"].default_value = HAND_LENGTH_M * voxel * 0.3
    to_mesh = n.new("GeometryNodeVolumeToMesh")
    tree.links.new(gin.outputs[0], scatter.inputs["Mesh"])
    tree.links.new(scatter.outputs["Points"], to_vol.inputs["Points"])
    tree.links.new(to_vol.outputs["Volume"], to_mesh.inputs["Volume"])
    tree.links.new(to_mesh.outputs["Mesh"], gout.inputs[0])
    skin.modifiers.new("Shell", "NODES").node_group = tree
    smooth = skin.modifiers.new("Smooth", "CORRECTIVE_SMOOTH")
    smooth.iterations = 30
    smooth.use_only_smooth = True
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = skin
    skin.select_set(True)
    for m in list(skin.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.shade_smooth()
    return skin


def xray_hand():
    """Bones + skin shell under one 'Hand' empty at the origin (fingers point -Z)."""
    bones = load_bones()
    skin = skin_shell(bones)
    pivot = bpy.data.objects.new("Hand", None)
    bpy.context.scene.collection.objects.link(pivot)
    skin.parent = pivot
    bones.parent = pivot
    return pivot, skin, bones


def _components(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    seen, comps = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x.index)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        comps.append(comp)
    co = [v.co.copy() for v in bm.verts]
    bm.free()
    return comps, co


def middle_knuckle(bones):
    """Middle-finger MCP joint centre (local coordinates of `bones`, metres): the midpoint between the
    closest points of the metacarpal and the proximal phalanx."""
    comps, co = _components(bones)

    def pick(target_mm):
        def dist(c):
            cx = sum(co[i].x for i in c) / len(c) * 1000
            cz = (max(co[i].z for i in c) + min(co[i].z for i in c)) / 2 * 1000
            return (cx - target_mm[0]) ** 2 + (cz - target_mm[1]) ** 2 if len(c) > 60 else 1e12
        return min(comps, key=dist)

    meta, prox = pick(MIDDLE_METACARPAL_MM), pick(MIDDLE_PROXIMAL_MM)
    meta_low = min((co[i] for i in meta), key=lambda p: p.z)        # metacarpal end nearest the fingers
    prox_high = max((co[i] for i in prox), key=lambda p: p.z)       # phalanx end nearest the palm
    return (meta_low + prox_high) / 2, meta, prox, co


def middle_knuckle_bones(scale=100.0):
    """Separate objects for the real middle-finger metacarpal and proximal phalanx, joint at the origin,
    phalanx pointing +Z, scaled up (default x100: the joint is about 12 units tall)."""
    bones = load_bones()
    centre, meta, prox, co = middle_knuckle(bones)
    out = []
    for name, idx in (("Bone.lower", meta), ("Bone.upper", prox)):
        bm = bmesh.new()
        index_map = {}
        for i in idx:
            index_map[i] = bm.verts.new((co[i] - centre) * scale)
        src = bones.data
        idx_set = set(idx)
        for poly in src.polygons:
            if poly.vertices[0] in idx_set:
                try:
                    bm.faces.new([index_map[v] for v in poly.vertices])
                except ValueError:
                    pass
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.rotation_euler = (3.14159265, 0, 0)       # flip: fingers now point +Z (phalanx on top)
        sub = obj.modifiers.new("Smooth", "SUBSURF")
        sub.levels = 2
        sub.render_levels = 2
        for p in mesh.polygons:
            p.use_smooth = True
        out.append(obj)
    bpy.data.objects.remove(bones, do_unlink=True)
    return out
