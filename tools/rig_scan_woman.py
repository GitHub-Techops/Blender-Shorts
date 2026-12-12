"""Rig the posed, unrigged default female scan (assets/characters/woman_turquoise) and straighten it.

  blender -b --python tools/rig_scan_woman.py  ->  assets/characters/woman_turquoise/rigged.blend

The source is one fused AI-generated mesh frozen with crossed legs and a raised right hand. Steps:
join + merge verts, scale to 1.68 m; skeleton placed on joints picked from front/side views (bone names follow
the MPFB default rig so lib/limb.py arms work); weights from distance to bone capsules, limited by texture colour
(top -> torso, leggings -> legs, hair -> head); faces that fuse unrelated parts are cut; the pose is straightened
and applied as the new rest pose; the raised left shoe is replaced by a mirror of the flat right one.
"""
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(ROOT, "assets", "characters", "woman_turquoise")
HEIGHT = 1.68


def load_scan():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(FOLDER, "scene.gltf"))
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in ms:
        w = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = w
    bpy.ops.object.select_all(action="DESELECT")
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = "WomanScan"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for e in [x for x in bpy.data.objects if x != o]:
        bpy.data.objects.remove(e)
    P = [v.co for v in o.data.vertices]
    lo, hi = Vector(map(min, zip(*P))), Vector(map(max, zip(*P)))
    k, c = HEIGHT / (hi.z - lo.z), (lo + hi) / 2
    for v in o.data.vertices:
        v.co = Vector(((v.co.x - c.x) * k, (v.co.y - c.y) * k, (v.co.z - lo.z) * k))
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.00015)
    bm.to_mesh(o.data)
    bm.free()
    return o


def P(px, py, y):
    """A joint: pixel on the 900x1800 front view (1 px = 1 mm) + depth y in metres (front is -Y)."""
    return Vector(((px - 450) / 1000.0, y, 1.74 - py / 1000.0))


J = {
    "pelvis": P(468, 850, -0.035), "waist": P(490, 720, -0.055), "ribs": P(498, 600, -0.040),
    "chest": P(495, 500, -0.020), "upper": P(485, 420, -0.010), "neck": P(468, 350, -0.020),
    "skull": P(466, 270, -0.040), "crown": P(455, 80, -0.040),
    "sh.R": P(368, 405, -0.005), "el.R": P(343, 655, -0.120), "wr.R": P(265, 450, -0.125), "hd.R": P(215, 358, -0.100),
    "sh.L": P(610, 395, 0.010), "el.L": P(672, 635, -0.022), "wr.L": P(645, 870, -0.115), "hd.L": P(595, 990, -0.140),
    "hip.R": P(385, 875, -0.030), "kn.R": P(412, 1240, -0.035), "an.R": P(455, 1575, -0.015), "to.R": P(510, 1710, -0.185),
    "hip.L": P(545, 875, -0.030), "kn.L": P(645, 1245, -0.085), "an.L": P(390, 1520, 0.110), "to.L": P(355, 1700, 0.130),
}

# bone: (head, tail, parent, capsule radius, part)
BONES = [("root", "pelvis", "waist", None, 0.135, "torso"),
         ("spine05", "waist", "ribs", "root", 0.115, "torso"),
         ("spine03", "ribs", "chest", "spine05", 0.125, "torso"),
         ("spine02", "chest", "upper", "spine03", 0.135, "torso"),
         ("spine01", "upper", "neck", "spine02", 0.090, "torso"),
         ("neck01", "neck", "skull", "spine01", 0.050, "head"),
         ("head", "skull", "crown", "neck01", 0.110, "head")]
for s in "LR":
    BONES += [(f"upperarm01.{s}", f"sh.{s}", f"mid_u.{s}", "spine01", 0.043, f"arm.{s}"),
              (f"upperarm02.{s}", f"mid_u.{s}", f"el.{s}", f"upperarm01.{s}", 0.040, f"arm.{s}"),
              (f"lowerarm01.{s}", f"el.{s}", f"mid_l.{s}", f"upperarm02.{s}", 0.036, f"fore.{s}"),
              (f"lowerarm02.{s}", f"mid_l.{s}", f"wr.{s}", f"lowerarm01.{s}", 0.030, f"fore.{s}"),
              (f"wrist.{s}", f"wr.{s}", f"hd.{s}", f"lowerarm02.{s}", 0.033, f"hand.{s}"),
              (f"upperleg01.{s}", f"hip.{s}", f"kn.{s}", "root", 0.085, f"thigh.{s}"),
              (f"lowerleg01.{s}", f"kn.{s}", f"an.{s}", f"upperleg01.{s}", 0.055, f"shin.{s}"),
              (f"foot.{s}", f"an.{s}", f"to.{s}", f"lowerleg01.{s}", 0.060, f"foot.{s}")]
    J[f"mid_u.{s}"] = J[f"sh.{s}"].lerp(J[f"el.{s}"], 0.5)
    J[f"mid_l.{s}"] = J[f"el.{s}"].lerp(J[f"wr.{s}"], 0.5)

ADJ = {("head", "torso")}
for s in "LR":
    ADJ |= {("torso", f"arm.{s}"), (f"arm.{s}", f"fore.{s}"), (f"fore.{s}", f"hand.{s}"), ("torso", f"thigh.{s}"),
            (f"thigh.{s}", f"shin.{s}"), (f"shin.{s}", f"foot.{s}")}
ADJ.add(("thigh.L", "thigh.R"))


def make_rig():
    arm = bpy.data.armatures.new("WomanRig")
    rig = bpy.data.objects.new("WomanRig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, h, t, parent, _r, _p in BONES:
        b = arm.edit_bones.new(name)
        b.head, b.tail = J[h], J[t]
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def vertex_colors(o):
    me = o.data
    tree = me.materials[0].node_tree
    img = next(n.image for n in tree.nodes if n.type == "TEX_IMAGE" and "baseColor" in n.image.name)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    uv = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) % 1.0
    li = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", li)
    col = np.zeros((len(me.vertices), 3), dtype=np.float32)
    col[li] = px[(uv[:, 1] * (h - 1)).astype(int), (uv[:, 0] * (w - 1)).astype(int), :3]
    return col                                                    # sRGB values as stored


def weights(o):
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    c = vertex_colors(o)
    r, g, b = c[:, 0], c[:, 1], c[:, 2]
    z = co[:, 2]
    top = (b > 0.40) & (r < 0.30) & (z > 0.95) & (z < 1.45)
    skin = (r > 0.50) & (r > g) & (g > b)
    black = (c.max(axis=1) < 0.16) & (z < 1.06)
    hair = (z > 1.27) & ~skin & ~top & (r < 0.55) & (co[:, 0] > -0.175)
    parts = [bn[5] for bn in BONES]

    score = np.empty((n, len(BONES)), dtype=np.float32)
    for i, (_name, h, t, _pa, rad, part) in enumerate(BONES):
        a, d = np.array(J[h], dtype=np.float32), np.array(J[t] - J[h], dtype=np.float32)
        u = np.clip((co - a) @ d / float(d @ d), 0, 1)
        score[:, i] = np.linalg.norm(co - (a + u[:, None] * d), axis=1) / rad

    def allow(mask, ok):
        bad = np.array([not ok(p) for p in parts])
        score[np.ix_(mask, bad)] = 1e9

    allow(top, lambda p: p == "torso")
    allow(black, lambda p: p.startswith(("thigh", "shin", "foot")) or p == "torso")
    allow(hair, lambda p: p in ("head", "torso"))
    allow(z < 0.25, lambda p: p.startswith(("shin", "foot")))
    allow(skin & (z > 0.95) & (z < 1.28) & (np.abs(co[:, 0] - 0.04) < 0.09) & (co[:, 1] > -0.19),
          lambda p: p == "torso" or p in ("fore.R", "arm.R"))                     # bare midriff
    x = co[:, 0]
    allow(skin & (z > 0.55) & (z < 0.98), lambda p: p.startswith(("fore", "hand", "arm")))   # hands on the thighs
    limb_r = ~hair & ~top & ~black & (x < -0.19) & (z > 0.95) & (z < 1.43)          # the raised hand + bracelet
    allow(limb_r, lambda p: p in ("arm.R", "fore.R", "hand.R"))
    allow(skin & (x > 0.19) & (z > 0.85) & (z < 1.25), lambda p: p in ("arm.L", "fore.L", "hand.L"))
    best = score.argmin(axis=1)
    # hair follows the head; the lowest strands ride the upper spine so they do not tear off the shoulders
    hb = parts.index("head")
    best[hair & (z > 1.36)] = hb
    W = np.zeros((n, len(BONES)), dtype=np.float32)
    W[np.arange(n), best] = 1.0
    low = hair & (z <= 1.44)
    k = np.clip((z - 1.27) / 0.17, 0, 1)
    spine = [bn[0] for bn in BONES].index("spine02")
    W[low] = 0
    W[low, hb] = k[low]
    W[low, spine] = 1 - k[low]
    return W, best, parts, co, top, hair


def cut_fused(o, best, parts, co, hair):
    """Delete faces that join parts which are not neighbours (hand on thigh, elbow on waist, crossed shins)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    dead = []
    for f in bm.faces:
        ids = [v.index for v in f.verts]
        ps = {parts[best[i]] for i in ids}
        if len(ps) < 2 or any(hair[i] for i in ids):
            continue
        ps = sorted(ps)
        for i, a in enumerate(ps):
            for b in ps[i + 1:]:
                if (a, b) not in ADJ and (b, a) not in ADJ:
                    dead.append(f)
                elif {a, b} & {"arm.L", "arm.R"} and "torso" in (a, b) and co[ids[0], 2] < 1.22:
                    dead.append(f)
    dead = list(set(dead))
    bmesh.ops.delete(bm, geom=dead, context="FACES_ONLY")
    bm.to_mesh(o.data)
    bm.free()
    print("cut faces", len(dead))


def smooth_and_assign(o, rig, W, top, iterations=10):
    me = o.data
    e = np.empty(len(me.edges) * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    live = np.zeros(len(me.edges), dtype=bool)                     # edges that still have a face
    for p in me.polygons:
        for li in p.loop_indices:
            live[me.loops[li].edge_index] = True
    e = e[live]
    deg = np.bincount(e.ravel(), minlength=len(me.vertices)).astype(np.float32)
    for _ in range(iterations):
        acc = np.zeros_like(W)
        np.add.at(acc, e[:, 0], W[e[:, 1]])
        np.add.at(acc, e[:, 1], W[e[:, 0]])
        W = np.where(deg[:, None] > 0, 0.4 * W + 0.6 * acc / np.maximum(deg, 1)[:, None], W)
    W /= np.maximum(W.sum(axis=1), 1e-6)[:, None]
    for i, bn in enumerate(BONES):
        vg = o.vertex_groups.new(name=bn[0])
        q = np.round(W[:, i] * 64) / 64
        for val in np.unique(q[q > 0]):
            vg.add(np.nonzero(q == val)[0].tolist(), float(val), "REPLACE")
    o.parent = rig
    o.modifiers.new("Armature", "ARMATURE").object = rig


def aim(rig, bone, direction):
    """Turn a pose bone about its head so it points along `direction` (world)."""
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    q = (pb.tail - pb.head).normalized().rotation_difference(Vector(direction).normalized())
    M = Matrix.Translation(pb.head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-pb.head)
    pb.matrix = M @ pb.matrix


def straighten(o, rig):
    bpy.context.view_layer.update()
    keep_rot = {b: rig.pose.bones[b].matrix.to_3x3() for b in ("head", "foot.L", "foot.R")}
    aim(rig, "root", (0, 0, 1))
    for b, d in (("spine05", (0, 0.04, 1)), ("spine03", (0, 0.06, 1)), ("spine02", (0, 0.02, 1)),
                 ("spine01", (0, -0.04, 1)), ("neck01", (0, -0.16, 1))):
        aim(rig, b, d)
    for s, sx in (("L", 1), ("R", -1)):
        for b in (f"upperarm01.{s}", f"upperarm02.{s}"):
            aim(rig, b, (sx * 0.22, 0.02, -1))
        for b in (f"lowerarm01.{s}", f"lowerarm02.{s}"):
            aim(rig, b, (sx * 0.14, -0.14, -1))
        aim(rig, f"wrist.{s}", (sx * 0.06, -0.14, -1))
        aim(rig, f"upperleg01.{s}", (sx * 0.015, 0.0, -1))
        aim(rig, f"lowerleg01.{s}", (sx * 0.0, 0.015, -1))
    for b, rot in keep_rot.items():
        bpy.context.view_layer.update()
        pb = rig.pose.bones[b]
        M = rot.to_4x4()
        M.translation = pb.matrix.translation
        pb.matrix = M
    bpy.context.view_layer.update()
    # bake the straightened shape into the mesh and make it the rest pose
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="Armature")
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.modifiers.new("Armature", "ARMATURE").object = rig


def mirror_lower(o, rig):
    """Hips and legs: the left side was crossed behind the right and touched by the hand, so it is replaced by
    a mirror image of the clean right side. Then stand both shoes on z = 0."""
    names = [g.name for g in o.vertex_groups]
    arms = {i for i, n in enumerate(names) if n.startswith(("upperarm", "lowerarm", "wrist"))}
    legR = {i for i, n in enumerate(names) if n.endswith(".R") and i not in arms}
    hipR, hipL = rig.data.bones["upperleg01.R"].head_local, rig.data.bones["upperleg01.L"].head_local
    mid, top = (hipR.x + hipL.x) / 2, hipR.z + 0.085
    segs = [(rig.data.bones[n].head_local, rig.data.bones[n].tail_local)
            for n in ("upperleg01.R", "lowerleg01.R", "foot.R")]

    def near_leg(co):
        best = 9.0
        for a, b in segs:
            d = b - a
            u = max(0.0, min(1.0, (co - a).dot(d) / d.length_squared))
            best = min(best, (co - a - d * u).length)
        return best

    bm = bmesh.new()
    bm.from_mesh(o.data)
    d = bm.verts.layers.deform.verify()

    def dom(v):
        return max(v[d].items(), key=lambda kv: kv[1])[0] if v[d] else -1

    dead = [v for v in bm.verts if v.co.z < top and dom(v) not in arms
            and (v.co.x > mid or (v.co.z < hipR.z - 0.12 and near_leg(v.co) > 0.125))]
    bmesh.ops.delete(bm, geom=dead, context="VERTS")
    src = [f for f in bm.faces if all(v.co.z < top + 0.01 and dom(v) not in arms and v.co.x <= mid + 0.004
                                      for v in f.verts)]
    dup = bmesh.ops.duplicate(bm, geom=src)["geom"]
    verts = [g for g in dup if isinstance(g, bmesh.types.BMVert)]
    faces = [g for g in dup if isinstance(g, bmesh.types.BMFace)]
    swap = {i: names.index(n[:-1] + "L") for i, n in enumerate(names) if i in legR}
    for v in verts:
        v.co.x = 2 * mid - v.co.x
        items = v[d].items()
        v[d].clear()
        for i, w in items:
            v[d][swap.get(i, i)] = w
    bmesh.ops.reverse_faces(bm, faces=faces)
    bm.to_mesh(o.data)
    bm.free()
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for b in rig.data.edit_bones:                                  # left leg bones mirror the right ones
        if b.name.endswith(".L") and b.name.startswith(("upperleg", "lowerleg", "foot")):
            r = rig.data.edit_bones[b.name[:-1] + "R"]
            b.head = Vector((2 * mid - r.head.x, r.head.y, r.head.z))
            b.tail = Vector((2 * mid - r.tail.x, r.tail.y, r.tail.z))
    low = min(v.co.z for v in o.data.vertices)
    for b in rig.data.edit_bones:
        b.head.z -= low
        b.tail.z -= low
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data.transform(Matrix.Translation((0, 0, -low)))


def torso_filler(o, rig):
    """A plain inner torso just under the surface, so a raised arm never shows a hole in the flank (the source
    mesh has no skin where the arms rested against the body)."""
    names = [g.name for g in o.vertex_groups]
    torso = {i for i, n in enumerate(names) if n.startswith(("spine", "root"))}
    col = vertex_colors(o)
    vs = o.data.vertices
    pts = []
    for v in vs:
        if v.groups and names[max(v.groups, key=lambda g: g.weight).group].startswith(("spine", "root")):
            pts.append((v.co.x, v.co.y, v.co.z, v.index))
    A = np.array([p[:3] for p in pts], dtype=np.float32)
    C = col[[p[3] for p in pts]]
    z0 = rig.data.bones["root"].head_local.z
    z1 = rig.data.bones["spine01"].head_local.z - 0.05
    rings, n, m = [], 32, 24
    for k in range(m + 1):
        z = z0 + (z1 - z0) * k / m
        sel = abs(A[:, 2] - z) < 0.015
        x0, x1 = np.percentile(A[sel, 0], (3, 97))
        y0, y1 = np.percentile(A[sel, 1], (3, 97))
        front = sel & (A[:, 1] < (y0 + y1) / 2)
        Cf = C[front]
        classes = (Cf.max(axis=1) < 0.16, (Cf[:, 0] > 0.5) & (Cf[:, 0] > Cf[:, 1]),
                   (Cf[:, 2] > 0.4) & (Cf[:, 0] < 0.3))              # leggings, skin, top: one flat colour each
        best = max(classes, key=lambda m_: int(m_.sum()))
        colour = np.median(Cf[best], axis=0)
        rings.append(((x0 + x1) / 2, (y0 + y1) / 2, z, (x1 - x0) / 2 * 0.83, (y1 - y0) / 2 * 0.75, colour))
    me = bpy.data.meshes.new("Filler")
    verts, faces = [], []
    for cx, cy, z, rx, ry, _c in rings:
        verts += [(cx + rx * np.cos(2 * np.pi * i / n), cy + ry * np.sin(2 * np.pi * i / n), z) for i in range(n)]
    for k in range(m):
        faces += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    me.from_pydata(verts, [], faces)
    fo = bpy.data.objects.new("TorsoFiller", me)
    bpy.context.scene.collection.objects.link(fo)
    attr = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    for k, ring in enumerate(rings):
        lin = [float(c) ** 2.2 for c in ring[5]]
        for i in range(n):
            attr.data[k * n + i].color = (*lin, 1.0)
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("FillerMat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.6
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_name = "col"
    nt.links.new(att.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(mat)
    spine = [("root", rig.data.bones["root"]), ("spine05", None), ("spine03", None), ("spine02", None)]
    heads = [(nm, rig.data.bones[nm].head_local.z, rig.data.bones[nm].tail_local.z) for nm, _b in spine]
    groups = {nm: fo.vertex_groups.new(name=nm) for nm, _b in spine}
    for v in me.vertices:
        nm = min(heads, key=lambda h: abs(v.co.z - (h[1] + h[2]) / 2))[0]
        groups[nm].add([v.index], 1.0, "REPLACE")
    fo.parent = rig
    fo.modifiers.new("Armature", "ARMATURE").object = rig


def main():
    o = load_scan()
    rig = make_rig()
    W, best, parts, co, top, hair = weights(o)
    cut_fused(o, best, parts, co, hair)
    smooth_and_assign(o, rig, W, top)
    straighten(o, rig)
    mirror_lower(o, rig)
    torso_filler(o, rig)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(FOLDER, "rigged.blend"))
    print("RIGGED")


if __name__ == "__main__":
    main()
