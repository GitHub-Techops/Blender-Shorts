"""Shared paths and render setup for Blender-Shorts scripts (run inside Blender)."""
import os
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "assets")


# Every asset folder a shot loads (e.g. "anatomy/hand_skeleton_skin"). render_shots.py saves it per shot,
# and tools/credits.py turns it into the licence credits, so credits always match what is on screen.
USED_ASSETS = globals().get("USED_ASSETS", set())   # survives importlib.reload


def asset(*parts):
    rel = "/".join(parts).replace("\\", "/").split("/")
    if len(rel) >= 2:
        USED_ASSETS.add("/".join(rel[:2]))
    return os.path.join(ASSETS, *parts)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def use_gpu():
    """Cycles on the RTX card through OptiX (a preference, not saved in .blend files: set again after loading one)."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "OPTIX"
    bpy.context.scene.cycles.device = "GPU"


def setup_render(engine="CYCLES", width=None, height=None, samples=128, fps=None):
    """Size, fps and colour management default to config/style_profile.json (1080x1920, 24 fps,
    Khronos PBR Neutral: highlight-safe and keeps saturated blues blue; AgX greys them out)."""
    from . import config
    out, cm = config.output(), config.style()["color_management"]
    scene = bpy.context.scene
    scene.render.resolution_x = width or out["width"]
    scene.render.resolution_y = height or out["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = fps or out["fps"]
    scene.view_settings.view_transform = cm["view_transform"]
    scene.view_settings.look = cm["look"]
    if engine == "CYCLES":
        scene.render.engine = "CYCLES"
        use_gpu()
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPTIX"
    else:
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = samples
        scene.eevee.use_raytracing = True
    return scene


def world_hdri(path, strength=1.0, rotation_z=0.0, background_color=None):
    """HDRI lighting. With background_color the camera sees a flat colour instead of the HDRI."""
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(path, check_existing=True)
    mapping = nt.nodes.new("ShaderNodeMapping")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping.inputs["Rotation"].default_value[2] = rotation_z
    nt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    if background_color is None:
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        return world
    flat = nt.nodes.new("ShaderNodeBackground")
    flat.inputs["Color"].default_value = (*background_color, 1.0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg.outputs["Background"], mix.inputs[1])
    nt.links.new(flat.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return world


def add_camera(location, target, lens=50.0, name="Camera"):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    tgt = bpy.data.objects.new(name + ".target", None)
    bpy.context.scene.collection.objects.link(tgt)
    tgt.location = target
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam, tgt


def add_area_light(location, target, power=500.0, size=2.0, color=(1, 1, 1), name="Light"):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    con = obj.constraints.new("TRACK_TO")
    tgt = bpy.data.objects.new(name + ".target", None)
    bpy.context.scene.collection.objects.link(tgt)
    tgt.location = target
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    return obj


def render_still(path):
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)
