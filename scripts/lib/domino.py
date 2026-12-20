"""Real dominoes (rounded, carved pips), their materials, soft dust/cloud puffs and plain-position cameras
(2026-12-20, domino_chain). Object origin = middle of the base; scale = height in metres; big faces point along +-X."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector, noise

from lib import camera, outdoor
from shots import power_line as pl
from shots import saw_stop as st

V, rad = Vector, math.radians
TH = 0.1                                   # thickness / height
MAGENTA = (1.0, 0.035, 0.5)
PIPS = {0: [], 1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
        5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}


# ================================================================ materials
def node(nt, kind, op=None, **inputs):
    n = nt.nodes.new(kind)
    if op:
        n.operation = op
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def maths(nt, op, a, b=None, clamp=False):
    """Math node; a and b are sockets or numbers."""
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def haze(m, dist):
    """Aerial haze: far surfaces fade toward the sky colour."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    src = out.inputs["Surface"].links[0].from_socket
    cd = nt.nodes.new("ShaderNodeCameraData")
    keep_ = maths(nt, "EXPONENT", maths(nt, "DIVIDE", cd.outputs["View Distance"], -dist))
    sky = node(nt, "ShaderNodeEmission", Color=(0.5, 0.68, 0.95, 1), Strength=1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(keep_, mix.inputs["Fac"])
    nt.links.new(sky.outputs[0], mix.inputs[1])
    nt.links.new(src, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def ivory():
    """Old bone: warm, slightly mottled, fine scratches, soft gloss."""
    m = st.principled("Ivory", (0.8, 0.7, 0.52), rough=0.34, coat=0.25)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = node(nt, "ShaderNodeTexNoise", Scale=5.0, Detail=8.0, Roughness=0.65)
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    e = cr.color_ramp.elements
    e[0].position, e[1].position = 0.3, 0.72
    e[0].color, e[1].color = (0.62, 0.48, 0.3, 1), (0.88, 0.8, 0.64, 1)
    nt.links.new(n.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    fine = node(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=6.0)
    nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])
    bp = node(nt, "ShaderNodeBump", Strength=0.12, Distance=0.02)
    nt.links.new(fine.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def photo_mat(name, tid, per_unit, tint=(0.5, 1, 1), rough=0.85, bump=0.4, far=0.0, charge=False, rot=(0, 0, 0)):
    """Photo texture box-projected in the domino's own space (1 unit = its height), so no face is stretched.
    per_unit = texture repeats per domino height. charge=True adds the magenta energy fill and returns (mat, level socket)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (per_unit,) * 3
    mp.inputs["Rotation"].default_value = rot
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(outdoor._tex(tid, "diff"), check_existing=True)
    im.projection, im.projection_blend = "BOX", 0.15
    nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
    hs = node(nt, "ShaderNodeHueSaturation", Hue=tint[0], Saturation=tint[1], Value=tint[2])
    nt.links.new(im.outputs["Color"], hs.inputs["Color"])
    n = node(nt, "ShaderNodeTexNoise", Scale=2.2, Detail=6.0)                # large weathering, so it never looks tiled
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    mr = node(nt, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.7, "To Min": 0.72, "To Max": 1.12})
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    nt.links.new(hs.outputs["Color"], mul.inputs[0])
    nt.links.new(mr.outputs["Result"], mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], b.inputs["Base Color"])
    bp = node(nt, "ShaderNodeBump", Strength=bump, Distance=0.01)
    nt.links.new(im.outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    level = None
    if charge:
        sx = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sx.inputs[0])
        lv = nt.nodes.new("ShaderNodeValue")
        level = lv.outputs[0]
        level.default_value = -0.1
        cr = nt.nodes.new("ShaderNodeValToRGB")                              # dark above, bright rim at the level, glow below
        e = cr.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0, 0, 0, 1)
        e[1].position, e[1].color = 1.0, (0.42, 0.42, 0.42, 1)
        for p, c in ((0.012, 1.0), (0.05, 0.9), (0.14, 0.5)):
            e.new(p).color = (c, c, c, 1)
        nt.links.new(maths(nt, "SUBTRACT", level, sx.outputs["Z"]), cr.inputs["Fac"])
        b.inputs["Emission Color"].default_value = (*MAGENTA, 1)
        nt.links.new(maths(nt, "MULTIPLY", cr.outputs["Color"], 3.2), b.inputs["Emission Strength"])
    if far:
        haze(m, far)
    return (m, level) if charge else m


def puff_mat(name, color, density=0.9, scale=2.2):
    """Soft see-through puff: dense in the middle, gone at the rim, torn by noise; object colour alpha = how much is left."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = node(nt, "ShaderNodeLayerWeight", Blend=0.5)
    core = maths(nt, "POWER", maths(nt, "SUBTRACT", 1.0, lw.outputs["Facing"]), 2.4)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions = "4D"
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, 7.0, 0.62
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(maths(nt, "MULTIPLY", oi.outputs["Random"], 40.0), n.inputs["W"])
    mr = node(nt, "ShaderNodeMapRange", **{"From Min": 0.36, "From Max": 0.66})
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    a = maths(nt, "MULTIPLY", maths(nt, "MULTIPLY", core, mr.outputs["Result"]), oi.outputs["Alpha"])
    a = maths(nt, "MULTIPLY", a, density, clamp=True)
    df = node(nt, "ShaderNodeBsdfDiffuse", Color=(*color, 1))
    tl = node(nt, "ShaderNodeBsdfTranslucent", Color=(*color, 1))
    ad = node(nt, "ShaderNodeMixShader", Fac=0.45)
    nt.links.new(df.outputs[0], ad.inputs[1])
    nt.links.new(tl.outputs[0], ad.inputs[2])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a, mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(ad.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


# ================================================================ dominoes
def domino_mesh(top, low):
    """Unit domino (height 1, width 0.5, thickness TH): rounded edges, pips and centre groove really carved in."""
    key = f"Domino_{top}_{low}"
    if key in bpy.data.meshes:
        return bpy.data.meshes[key]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * TH, v.co.y * 0.5, v.co.z + 0.5))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.014, segments=4, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new("tmpbody")
    bm.to_mesh(me)
    bm.free()
    bm = bmesh.new()
    r = 0.05
    for side in (-1, 1):
        for n, zc in ((top, 0.75), (low, 0.25)):
            for px, pz in PIPS[n]:
                at = Matrix.Translation((side * (TH / 2 + r * 0.55), px * 0.135, zc + pz * 0.135))
                bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=r, matrix=at @ Matrix.Rotation(rad(90), 4, "Y"))
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            v.co = V((v.co.x * 0.02 + side * TH / 2, v.co.y * 0.4, v.co.z * 0.012 + 0.5))
    cm = bpy.data.meshes.new("tmpcut")
    bm.to_mesh(cm)
    bm.free()
    me.materials.append(bpy.data.materials.new("tmpA"))
    cm.materials.append(bpy.data.materials.new("tmpB"))
    body, cut = bpy.data.objects.new("tmpbody", me), bpy.data.objects.new("tmpcut", cm)
    for o in (body, cut):
        bpy.context.scene.collection.objects.link(o)
    md = body.modifiers.new("Pips", "BOOLEAN")
    md.operation, md.solver, md.object, md.material_mode = "DIFFERENCE", "EXACT", cut, "TRANSFER"
    bpy.context.view_layer.update()
    out = bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out.name = key
    if (top or low) and not any(p.material_index == 1 for p in out.polygons):
        raise RuntimeError(f"domino {top}-{low}: the pips were not carved")
    bpy.data.objects.remove(body)
    bpy.data.objects.remove(cut)
    out.materials.clear()
    for p in out.polygons:                                   # flat big faces, smooth rounded edges and pips
        p.use_smooth = p.area < 0.01
    return out


def make(name, h, pips, mat, ink):
    me = domino_mesh(*pips).copy()
    me.materials.append(mat)
    me.materials.append(ink)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.scale = (h, h, h)
    o.rotation_mode = "QUATERNION"
    return o


def stand(o, f, base, deg=0.0, toward=1):
    """Key a domino standing at `base`, leaning deg degrees over its bottom edge toward +X (toward=1) or -X (-1)."""
    t = TH * o.scale.x / 2 * toward
    q = Quaternion((0, 1, 0), rad(deg) * toward)
    o.location, o.rotation_quaternion = V(base) + V((t, 0, 0)) + q @ V((-t, 0, 0)), q
    o.keyframe_insert("location", frame=f)
    o.keyframe_insert("rotation_quaternion", frame=f)


def chain(n, h0, step=1.5, gap=0.6):
    """Pieces for rigid.simulate(): n dominoes, each `step` times the last, gaps of `gap` heights."""
    out, x, h = [], 0.0, h0
    for _ in range(n):
        out.append({"size": (TH * h, 0.5 * h, h), "x": x})
        x += TH * h / 2 + gap * h + TH * h * step / 2
        h *= step
    return out


def warp(points):
    """Time map from [(frame, sim seconds), ...] (straight between, held outside): slow motion is a flatter stretch."""
    def t(f):
        if f <= points[0][0]:
            return points[0][1]
        for (f0, t0), (f1, t1) in zip(points, points[1:]):
            if f <= f1:
                return t0 + (t1 - t0) * (f - f0) / max(1, f1 - f0)
        return points[-1][1]
    return t


def dust(name, at, f0, rx, ry, size, n, mat, life=34, seed=1, rise=0.5, gone=None):
    """Ring of puffs thrown out from under a slab that lands at frame f0 (rx, ry = its half size on the ground)."""
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + rnd.random() * 0.8) / n
        d = V((math.cos(a), math.sin(a), 0))
        k = 1 / max(abs(d.x) / rx, abs(d.y) / ry)                             # on the slab's outline
        p0 = V(at) + d * k * 0.96 + V((0, 0, size * 0.15))
        go = size * rnd.uniform(1.2, 3.0)
        o = st.ball(f"{name}{i}", 1.0, p0, mat, seg=32)
        for v in o.data.vertices:
            v.co *= 1 + 0.35 * noise.noise(v.co * 1.4 + V((i * 3.1, 0, seed)))
        s1 = size * rnd.uniform(0.7, 1.25)
        o.visible_shadow = False
        for u, left in ((0.0, 0.0), (0.07, 1.0), (0.3, 0.8), (0.65, 0.34), (1.0, 0.0)):
            f = f0 + round(life * u * rnd.uniform(0.92, 1.08))
            e = 1 - (1 - u) ** 2.6
            o.location = p0 + d * go * e + V((0, 0, size * rise * e * rnd.uniform(0.7, 1.2)))
            s = s1 * (0.22 + 0.9 * e)
            o.scale = (s * 1.15, s * 1.15, s * 0.8)
            o.rotation_euler = (0, 0, a + u * 0.6)
            o.color = (1, 1, 1, left)
            for p in ("location", "scale", "rotation_euler", "color"):
                o.keyframe_insert(p, frame=f)
        pl.hide_keys([o], [(1, True), (f0, False), (gone or f0 + round(life * 1.1), True)])
        out.append(o)
    return out


# ================================================================ cameras as plain positions
def set_view(w, n, views):
    """Cameras of shot n: views = [(word or None, target name, camera point, aim point or fn(frame), options)].
    Turned into world_cam's target/dir/size, so glides, cuts and checks in lib/world.py stay the same."""
    spec = w.shots[n - 1]["world_cam"]
    lens0, parts = spec.get("lens", 50), []
    for i, (word, target, cam, aim, opt) in enumerate(views):
        lens = opt.get("lens", lens0)
        f = w.shot_frames(n)[0] if word is None else w.word(word, opt.get("occ", 1), shot=n)
        d = V(cam) - (V(aim(f)) if callable(aim) else V(aim))
        key = f"{target}_{n}{i}"
        w.anchor(key, aim if callable(aim) else tuple(aim), d.length * math.tan(min(camera.half_fov(lens))))
        p = {"target": key, "size": 1.0, "end_size": opt.get("end", 1.07), "dir": tuple(d.normalized()), "lens": lens}
        p.update({k: opt[k] for k in ("in", "in_frames", "move") if k in opt})
        if word:
            p["word"], p["occurrence"] = word, opt.get("occ", 1)
            p.setdefault("in", "glide")
            p.setdefault("in_frames", 8)
        parts.append(p)
    spec.clear()
    spec.update(parts[0])
    if parts[1:]:
        spec["reframe"] = parts[1:]
