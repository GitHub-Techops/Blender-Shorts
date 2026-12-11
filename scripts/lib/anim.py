"""Animation helpers: eased keyframes, the genre's straight dolly camera, and render settings for shots."""
import bpy


def key(obj, path, frame, value, index=-1):
    """Set and keyframe a property (Blender's default Bezier keys give a natural ease in and out)."""
    target = obj
    attr = path
    if "." in path:
        *chain, attr = path.split(".")
        for c in chain:
            target = getattr(target, c)
    setattr(target, attr, value)
    target.keyframe_insert(attr, frame=frame, index=index)


def keys(obj, path, frames_values):
    for f, v in frames_values:
        key(obj, path, f, v)


def socket_keys(socket, frames_values):
    """Keyframe a shader node input (e.g. emission strength) over time."""
    for f, v in frames_values:
        socket.default_value = v
        socket.keyframe_insert("default_value", frame=f)


def dolly(cam, target, start, end, f0, f1, target_start=None, target_end=None):
    """Straight push in (or pull out) along one line: the genre's signature camera move."""
    keys(cam, "location", [(f0, start), (f1, end)])
    if target_start is not None:
        keys(target, "location", [(f0, target_start), (f1, target_end if target_end is not None else target_start)])


def fcurves(idblock, data_path=None):
    """F-curves of an ID's action (Blender 5 layered actions, with a fallback for older files)."""
    ad = idblock.animation_data
    if ad is None or ad.action is None:
        return []
    out = []
    try:
        for layer in ad.action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(ad.action_slot)
                if bag:
                    out += list(bag.fcurves)
    except AttributeError:
        out = list(ad.action.fcurves)
    return [fc for fc in out if data_path is None or fc.data_path == data_path]


def set_interpolation(idblock, kind="LINEAR", data_path=None, f0=None, f1=None):
    """Set the interpolation of keys (optionally only one property / frame range)."""
    for fc in fcurves(idblock, data_path):
        for kp in fc.keyframe_points:
            if (f0 is None or kp.co.x >= f0) and (f1 is None or kp.co.x <= f1):
                kp.interpolation = kind


def shake(obj, f0, f1, amount=0.02, seed=1):
    """Quick hand-held jolt (for the 'pop' moments): a Noise modifier on location, limited to a frame range."""
    obj.keyframe_insert("location", frame=f0)
    ad = obj.animation_data
    action = ad.action
    fcurves = []
    try:                                     # Blender 5.x layered actions
        for layer in action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(ad.action_slot)
                fcurves += [fc for fc in bag.fcurves if fc.data_path == "location"]
    except AttributeError:
        fcurves = [fc for fc in action.fcurves if fc.data_path == "location"]
    for i, fc in enumerate(fcurves):
        mod = fc.modifiers.new("NOISE")
        mod.scale = 2.0
        mod.strength = amount
        mod.phase = seed * 10 + i * 3
        mod.use_restricted_range = True
        mod.frame_start = f0
        mod.frame_end = f1
        mod.blend_in = 1
        mod.blend_out = (f1 - f0) * 0.6


# Render quality comes from config/render_profiles.json ("final" = "standard": 100 %, 48 samples, default
# caustics). The faster lean preset (75 %, 32 samples, cut bounces) was rolled back on 2026-12-09: it looked worse.
def shot_render_settings(frames, samples=None, quality="final"):
    from . import config
    q = config.render_profile(quality)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = frames
    scene.render.resolution_percentage = q["pct"]
    if q.get("size"):                       # render size (same 9:16 framing); assembly upscales to the output size
        scene.render.resolution_x, scene.render.resolution_y = q["size"]
    scene.render.use_motion_blur = q["motion_blur"]
    scene.render.motion_blur_shutter = config.style()["camera"]["motion_blur"]["shutter"]
    scene["render_profile"] = q["name"]
    if scene.render.engine == "CYCLES":
        c = scene.cycles
        c.samples = samples or q["samples"]
        c.use_adaptive_sampling = True
        if q["adaptive_threshold"] is not None:
            c.adaptive_threshold = q["adaptive_threshold"]
        c.max_bounces = q["max_bounces"]
        c.transparent_max_bounces = q["transparent_max_bounces"]
        if q.get("adaptive_min_samples"):
            c.adaptive_min_samples = q["adaptive_min_samples"]
        for k in ("diffuse_bounces", "glossy_bounces", "transmission_bounces"):
            if k in q:
                setattr(c, k, q[k])
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 0      # lossless either way; saves CPU time while the GPU waits (user, 2026-12-09)
    if q.get("auto_speed"):
        from . import speed
        speed.optimize(frames)
