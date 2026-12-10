"""X-ray look: skin turns into a see-through glassy shell with glowing edges, bones stay solid white,
and any part that matters can glow (magenta, red, blue)."""
import bpy

from . import config

XRAY_TINT = config.color("xray_tint")      # pale cyan edge glow
GLOW = {k: config.color("glow_" + k) for k in ("magenta", "red", "blue")}


def _new(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return mat, nt, out


def xray_skin(name="XraySkin", tint=XRAY_TINT, edge_glow=2.0, opacity=0.25, blend=0.35):
    """Fresnel shell: almost clear where the surface faces the camera, glowing at the silhouette.
    `opacity` is animatable (0 = invisible, 1 = solid tint) through mat['opacity_node']."""
    mat, nt, out = _new(name)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = blend
    ramp = nt.nodes.new("ShaderNodeMath")               # edge factor scaled by opacity
    ramp.operation = "MULTIPLY"
    ramp.inputs[1].default_value = 1.0
    ramp.label = "opacity"
    add = nt.nodes.new("ShaderNodeMath")                 # base see-through haze + edges
    add.operation = "ADD"
    add.use_clamp = True
    add.inputs[1].default_value = opacity * 0.3
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*tint, 1)
    emit.inputs["Strength"].default_value = edge_glow
    transparent = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], add.inputs[0])
    nt.links.new(add.outputs[0], mix.inputs["Fac"])
    nt.links.new(transparent.outputs[0], mix.inputs[1])
    nt.links.new(emit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"                # EEVEE transparency; Cycles ignores it
    return mat


def bone(name="Bone", color=(0.93, 0.90, 0.82), glow=0.15):
    """Ivory bone with soft subsurface and a slight self-glow so it reads through the skin."""
    mat, nt, out = _new(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Subsurface Weight"].default_value = 0.3
    bsdf.inputs["Subsurface Radius"].default_value = (0.02, 0.015, 0.01)
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    bsdf.inputs["Emission Strength"].default_value = glow
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return mat


def glow(name="Glow", color="magenta", strength=6.0, alpha=0.85):
    """Glowing highlight for the part the narration is about (joint capsule, vessel, organ)."""
    rgb = GLOW.get(color, color)
    mat, nt, out = _new(name)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*rgb, 1)
    emit.inputs["Strength"].default_value = strength
    transparent = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(transparent.outputs[0], mix.inputs[1])
    nt.links.new(emit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
