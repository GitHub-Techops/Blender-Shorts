"""Stylised finger-joint cutaway: two bone ends (organic metaball shapes), the joint capsule around them,
synovial fluid in the gap, a gas bubble and yellow arrows. Built standing up (bones along Z) so it fits a
vertical Short. Units are arbitrary (the joint is about 8 units tall)."""
import bpy

from . import config, xray

MAGENTA = config.color("joint_magenta")
FLUID_BLUE = config.color("fluid_blue")
YELLOW = config.color("arrow_yellow")


def _meta_to_mesh(name, elements, resolution=0.08):
    """Build a smooth organic mesh from metaball capsules/balls, then convert it to a normal mesh."""
    mb = bpy.data.metaballs.new(name + ".meta")
    mb.resolution = resolution
    mb.render_resolution = resolution
    obj = bpy.data.objects.new(name + ".meta", mb)
    bpy.context.scene.collection.objects.link(obj)
    for kind, co, radius, size_z in elements:
        e = mb.elements.new()
        e.type = kind
        e.co = co
        e.radius = radius
        if kind == "CAPSULE":
            e.size_x = size_z            # capsule half-length along its local X
            e.rotation = (0.7071068, 0.0, -0.7071068, 0.0)   # turn capsule axis from X to Z
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.metaballs.remove(mb)
    out = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(out)
    for p in mesh.polygons:
        p.use_smooth = True
    return out


def _sphere(name, radius=1.0, location=(0, 0, 0), scale=(1, 1, 1), segments=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=segments // 2, radius=radius,
                                         location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    return obj


def arrow(name, length=1.6, location=(0, 0, 0), rotation=(0, 0, 0)):
    """Flat-shaded glowing yellow arrow pointing +Z (shaft + head), origin at the tail."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.09, depth=length * 0.65,
                                        location=(0, 0, length * 0.325))
    shaft = bpy.context.active_object
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.24, radius2=0, depth=length * 0.35,
                                    location=(0, 0, length * 0.65 + length * 0.175))
    head = bpy.context.active_object
    bpy.ops.object.select_all(action="DESELECT")
    shaft.select_set(True)
    head.select_set(True)
    bpy.context.view_layer.objects.active = shaft
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    obj.location = location
    obj.rotation_euler = rotation
    xray.assign(obj, xray.glow(name + ".mat", YELLOW, strength=4.0, alpha=1.0))
    return obj


def build_joint():
    """Real middle-finger knuckle (metacarpal below, proximal phalanx above, joint at the origin) with a
    procedural capsule, fluid and bubble. All parts are parented to one 'Joint' empty."""
    from . import hand
    root = bpy.data.objects.new("Joint", None)
    bpy.context.scene.collection.objects.link(root)
    lower, upper = hand.middle_knuckle_bones(scale=100.0)
    bone_mat = xray.bone("JointBone", color=(0.86, 0.79, 0.66), glow=0.03)
    for b in (lower, upper):
        xray.assign(b, bone_mat)
        b.parent = root
    capsule = _sphere("Capsule", 1.0, scale=(1.05, 1.05, 1.55))
    xray.assign(capsule, xray.xray_skin("CapsuleMat", tint=MAGENTA, edge_glow=2.2, opacity=0.15, blend=0.18))
    fluid = _sphere("Fluid", 1.0, scale=(0.78, 0.78, 0.32))
    xray.assign(fluid, xray.glow("FluidMat", FLUID_BLUE, strength=2.0, alpha=0.35))
    bubble = _sphere("Bubble", 1.0, scale=(0.001, 0.001, 0.001))
    xray.assign(bubble, xray.xray_skin("BubbleMat", tint=(1.0, 1.0, 1.0), edge_glow=4.0, blend=0.25))
    for o in (capsule, fluid, bubble):
        o.parent = root
    return {"root": root, "lower": lower, "upper": upper, "capsule": capsule, "fluid": fluid, "bubble": bubble}


def emission_socket(obj):
    """The Emission node strength input of the object's material (to animate glow)."""
    for n in obj.data.materials[0].node_tree.nodes:
        if n.type == "EMISSION":
            return n.inputs["Strength"]
    return None
