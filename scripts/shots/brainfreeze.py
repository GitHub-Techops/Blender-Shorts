"""Video 5: 'Why You Get Brain Freeze' - one build function per shot (frames from timeline.json).

Improves on video 4 (papercut review + genre study 2 in PLAN.md):
  - faces BIG: low-angle, wide-lens extreme close-ups of the woman; her eyes on the spoon;
  - pain pushed with graphic devices (red forehead flush, our own 3D pain burst) on a realistic face;
  - hero object (frosty ice cream on a spoon) big in the foreground, cold mist;
  - in-scene graphics: glowing chevrons for squeeze / flow, a 3D "?" for the confused brain;
  - x-ray head on the light-blue stage: skull ('Free Pack - Human Skull' by PolyOne Studio, CC BY),
    brain ('Human brain, Cerebrum & Brainstem' by FrankJohansson, CC BY), our own trigeminal nerve;
  - extra key light on skin (the papercut hand looked washed out)."""
import importlib
import math
import random

import bpy
from mathutils import Euler, Vector

from lib import anim, character, common, fx, room, skin, stage, xray
for _m in (anim, common, character, room, xray, stage, skin, fx):
    importlib.reload(_m)
from shots import knuckles as k1
from shots import papercut as pc
importlib.reload(k1)
importlib.reload(pc)

BLUE = pc.BLUE
COLD = (0.55, 0.95, 1.0)
WARM = (1.0, 0.45, 0.1)
NERVE = (1.0, 0.82, 0.15)
VESSEL = (0.55, 0.02, 0.03)
SCOOP = (0.95, 0.40, 0.55)           # strawberry ice cream


# ================================================================ props
def spoon_with_scoop(name="Spoon", scoop=True, mist=True, frames=48):
    """Steel spoon (bowl at the root's origin, handle along -X local) with a frosty scoop on it."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    steel = skin._principled(name + ".steel", (0.82, 0.82, 0.85), rough=0.18)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
    bowl = bpy.context.active_object
    bowl.name = name + ".bowl"
    bowl.scale = (0.026, 0.019, 0.007)
    bpy.ops.object.shade_smooth()
    xray.assign(bowl, steel)
    bowl.parent = root
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0035, depth=0.13, vertices=16)
    h = bpy.context.active_object
    h.name = name + ".handle"
    h.rotation_euler = (0, math.radians(90), 0)
    h.scale = (0.5, 1.4, 1)
    h.location = (-0.09, 0, 0.004)
    bpy.ops.object.shade_smooth()
    xray.assign(h, steel)
    h.parent = root
    if scoop:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=0.021)
        s = bpy.context.active_object
        s.name = name + ".scoop"
        s.location = (0.002, 0, 0.013)
        s.scale = (1.05, 0.95, 0.85)
        tex = bpy.data.textures.new(name + ".lumps", "CLOUDS")
        tex.noise_scale = 0.008
        tex.noise_depth = 2
        d = s.modifiers.new("Lumps", "DISPLACE")
        d.texture = tex
        d.strength = 0.007
        bpy.ops.object.shade_smooth()
        m = skin._principled(name + ".icecream", SCOOP, rough=0.75, sss=0.12, sss_radius=(0.4, 0.2, 0.2))
        b = m.node_tree.nodes["Principled BSDF"]
        nt = m.node_tree
        nz = nt.nodes.new("ShaderNodeTexNoise")                # creamy, slightly gritty surface
        nz.inputs["Scale"].default_value = 70
        nz.inputs["Detail"].default_value = 6
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        seeds = nt.nodes.new("ShaderNodeTexVoronoi")           # strawberry bits
        seeds.inputs["Scale"].default_value = 30
        cut = nt.nodes.new("ShaderNodeMath")
        cut.operation = "LESS_THAN"
        cut.inputs[1].default_value = 0.12
        nt.links.new(seeds.outputs["Distance"], cut.inputs[0])
        mixc = nt.nodes.new("ShaderNodeMix")
        mixc.data_type = "RGBA"
        nt.links.new(cut.outputs[0], mixc.inputs["Factor"])
        mixc.inputs[6].default_value = (*SCOOP, 1)
        mixc.inputs[7].default_value = (0.55, 0.02, 0.08, 1)
        nt.links.new(mixc.outputs[2], b.inputs["Base Color"])
        vor = nt.nodes.new("ShaderNodeTexVoronoi")             # ice-crystal sparkle
        vor.inputs["Scale"].default_value = 900
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = 0.0
        ramp.inputs["From Max"].default_value = 0.08
        ramp.inputs["To Min"].default_value = 0.15
        ramp.inputs["To Max"].default_value = 0.8
        nt.links.new(vor.outputs["Distance"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], b.inputs["Roughness"])
        xray.assign(s, m)
        s.parent = root
        if mist:
            mm = fx.mist(name + ".mist", (0.0, 0, 0.0), n=18, spread=0.018, rise=0.07, size=0.006, frames=frames)
            mm.parent = root
    return root


def key_light_on(point, frm=Vector((0.5, -0.6, 0.35)), power=160, size=0.4):
    """Extra key on the face (papercut review: skin read washed out)."""
    common.add_area_light(tuple(point + frm), tuple(point), power=power, size=size,
                          color=(1.0, 0.95, 0.9), name="FaceKey")


# ================================================================ the woman (room, face close-ups)
def woman():
    body, rig = k1.woman_on_sofa(face=True)
    try:
        bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    bpy.context.scene.view_settings.exposure = -0.6
    bpy.context.view_layer.update()
    eye = (room.bone_world(rig, "eye.L") + room.bone_world(rig, "eye.R")) / 2
    mouth = eye + Vector((0.035, 0, -0.07))        # lip line (the eye bone sits in the eyeball centre)
    forehead = eye + Vector((0.005, 0, 0.06))      # just inside the forehead skin
    return body, rig, eye, mouth, forehead


NEUTRAL = {"browDownLeft": 0, "browDownRight": 0, "eyeSquintLeft": 0, "eyeSquintRight": 0,
           "eyeBlinkLeft": 0, "eyeBlinkRight": 0, "mouthStretchLeft": 0, "mouthStretchRight": 0,
           "noseSneerLeft": 0, "noseSneerRight": 0, "jawOpen": 0, "browInnerUp": 0,
           "mouthSmileLeft": 0, "mouthSmileRight": 0, "eyeLookDownLeft": 0, "eyeLookDownRight": 0,
           "mouthClose": 0, "mouthPressLeft": 0, "mouthPressRight": 0}
WINCE = {"browDownLeft": 0.9, "browDownRight": 0.9, "eyeSquintLeft": 0.9, "eyeSquintRight": 0.9,
         "eyeBlinkLeft": 0.75, "eyeBlinkRight": 0.75, "mouthStretchLeft": 0.65, "mouthStretchRight": 0.65,
         "noseSneerLeft": 0.7, "noseSneerRight": 0.7, "jawOpen": 0.12, "browInnerUp": 0.4,
         "eyeLookDownLeft": 0, "eyeLookDownRight": 0, "mouthSmileLeft": 0, "mouthSmileRight": 0}


def spoon_path(spoon, rig, pts, side="R"):
    """Key the spoon along (frame, location, rotation) and keep the hand on its handle end."""
    anim.keys(spoon, "location", [(f, tuple(p)) for f, p, r in pts])
    anim.keys(spoon, "rotation_euler", [(f, r) for f, p, r in pts])
    tgt = character.arm_ik(rig, side, pts[0][1] + Vector((-0.16, 0, -0.02)),
                           pole=room.bone_world(rig, "neck01") + Vector((-0.2, -0.6, -0.5)), pole_angle=90)
    keys = []
    for f, p, r in pts:
        spoon.location = p
        spoon.rotation_euler = r
        bpy.context.view_layer.update()
        keys.append((f, tuple(spoon.matrix_world @ Vector((-0.15, 0, -0.01)))))
    anim.keys(tgt, "location", keys)
    character.curl_fingers(rig, side, 60)
    return tgt


def shot01(frames):
    """'When you eat something ice cold too fast,': ECU, low angle, wide lens: she shoves a big frosty
    spoonful into her mouth, eyes on the spoon. Moving from frame 1."""
    body, rig, eye, mouth, forehead = woman()
    sp = spoon_with_scoop(frames=frames, mist=False)
    arrive = int(frames * 0.55)
    r = (0, math.radians(-45), math.radians(140))
    spoon_path(sp, rig, [(1, mouth + Vector((0.20, -0.07, -0.16)), r),
                         (int(frames * 0.3), mouth + Vector((0.11, -0.03, -0.06)), r),
                         (arrive, mouth + Vector((0.004, -0.003, -0.006)), (0, math.radians(-40), math.radians(160))),
                         (frames, mouth + Vector((0.0, -0.003, -0.006)), (0, math.radians(-40), math.radians(160)))])
    character.face_keys(body, [
        (1, {**NEUTRAL, "eyeLookDownLeft": 0.7, "eyeLookDownRight": 0.7, "browInnerUp": 0.3}),
        (int(frames * 0.35), {"jawOpen": 0.45, "eyeLookDownLeft": 0.8, "eyeLookDownRight": 0.8, "browInnerUp": 0.5}),
        (arrive, {"jawOpen": 0.32}),
        (arrive + 6, {"jawOpen": 0.12, "eyeLookDownLeft": 0.5, "eyeLookDownRight": 0.5}),
        (frames, {"jawOpen": 0.1, "eyeLookDownLeft": 0.2, "eyeLookDownRight": 0.2, "browInnerUp": 0.2}),
    ])
    look = eye + Vector((0.03, 0, -0.045))
    key_light_on(look)
    pc.cam_line(frames, look + Vector((0.22, 0.04, -0.11)), look + Vector((0.17, 0.03, -0.085)), look + Vector((0, 0, -0.03)),
                look_end=look + Vector((0, 0, -0.035)), lens=24, clip=0.005)


def face_pain(frames, hit=6, flush_peak=14, beats=(), close=0.21, out=0.0):
    """Wince ECU: palm pressed to the forehead, forehead flushes red, our pain burst pops beside her head."""
    body, rig, eye, mouth, forehead = woman()
    neck = room.bone_world(rig, "neck01")
    rest = neck + Vector((0.30, 0.10, -0.40))
    press = forehead + Vector((0.05, 0.10, -0.02))
    tl = character.arm_ik(rig, "L", rest, pole=forehead + Vector((-0.05, 0.5, 0.05)), pole_angle=90)
    anim.keys(tl, "location", [(1, tuple(rest + Vector((0, 0, 0.1)))), (hit, tuple(rest + Vector((0.02, 0.08, 0.2)))),
                               (hit + 8, tuple(press)), (frames, tuple(press + Vector((0.006, 0, 0))))])
    character.curl_fingers(rig, "L", 12, frame=1)
    character.curl_fingers(rig, "L", 8, frame=hit + 8)
    bend_wrist_to(rig, "L", hit + 8, frames, forehead + Vector((0.035, -0.04, 0.01)))
    character.face_keys(body, [(1, {**NEUTRAL, "jawOpen": 0.05}), (hit - 1, {**NEUTRAL, "jawOpen": 0.05}),
                               (hit + 4, WINCE),
                               (frames, {**WINCE, "eyeBlinkLeft": 0.85, "eyeBlinkRight": 0.85})])
    fx.skin_flush(body, forehead, 0.09, hit, flush_peak, color=(0.7, 0.0, 0.0), strength=1.0)
    burst = fx.pain_burst("PainBurst", tuple(forehead + Vector((0.07, -0.075, 0.0))), radius=0.026, f0=hit + 2,
                          beats=beats, facing=(1, -0.3, 0.1))
    look = eye + Vector((0.03, -0.02, -0.01))
    key_light_on(look)
    s = look + Vector((close, -0.05, -0.06))
    e = s + (s - look).normalized() * out
    cam, _ = pc.cam_line(frames, s, e, look, lens=24, clip=0.01)
    anim.shake(cam, hit, hit + 8, amount=0.004)
    return body, rig, eye, burst


def bend_wrist_to(rig, side, f_on, f_end, point):
    """Bend the wrist (searching its rotation) so the middle fingertip lies on `point`: palm on the forehead."""
    sc = bpy.context.scene
    sc.frame_set(f_on)
    wb = rig.pose.bones[f"wrist.{side}"]
    wb.rotation_mode = "XYZ"
    best = None
    for ax in range(-90, 91, 15):
        for az in range(-90, 91, 15):
            for ay in (-60, -30, 0, 30, 60):
                wb.rotation_euler = (math.radians(ax), math.radians(ay), math.radians(az))
                bpy.context.view_layer.update()
                tip = room.bone_world(rig, f"finger3-3.{side}", tail=True)
                d = (tip - point).length
                if best is None or d < best[0]:
                    best = (d, wb.rotation_euler.copy())
    print("WRIST", side, round(best[0], 3), tuple(round(math.degrees(a)) for a in best[1]))
    wb.rotation_euler = (0, 0, 0)
    wb.keyframe_insert("rotation_euler", frame=max(1, f_on - 8))
    wb.rotation_euler = best[1]
    wb.keyframe_insert("rotation_euler", frame=f_on)
    wb.keyframe_insert("rotation_euler", frame=f_end)
    sc.frame_set(1)


def shot03(frames):
    """'right behind your forehead.': she freezes, eyes squeeze shut, palm to forehead; red flush + pain burst."""
    face_pain(frames, hit=5, flush_peak=13, beats=(24, 36), close=0.18)


def shot11(frames):
    """'and blames your forehead.': pull out to her ECU: forehead flares red, burst pops, hard wince."""
    face_pain(frames, hit=3, flush_peak=9, beats=(18, 28), close=0.15, out=0.05)


def shot13(frames):
    """'can make the freeze go away faster.': the red fades, she relaxes, smiles and lifts the next
    spoonful; ice cream big in the foreground; eased pull-out."""
    body, rig, eye, mouth, forehead = woman()
    sp = spoon_with_scoop(frames=frames, mist=False)
    r = (0, math.radians(-40), math.radians(150))
    spoon_path(sp, rig, [(1, mouth + Vector((0.12, -0.03, -0.16)), r),
                         (int(frames * 0.6), mouth + Vector((0.11, -0.025, -0.09)), r),
                         (frames, mouth + Vector((0.10, -0.02, -0.07)), r)])
    character.face_keys(body, [
        (1, {**WINCE, "eyeBlinkLeft": 0.5, "eyeBlinkRight": 0.5}),
        (int(frames * 0.35), {**NEUTRAL, "browInnerUp": 0.2}),
        (int(frames * 0.6), {**NEUTRAL, "mouthSmileLeft": 0.75, "mouthSmileRight": 0.75, "eyeSquintLeft": 0.3,
                             "eyeSquintRight": 0.3, "eyeLookDownLeft": 0.5, "eyeLookDownRight": 0.5}),
        (frames, {"mouthSmileLeft": 0.8, "mouthSmileRight": 0.8, "eyeLookDownLeft": 0.6, "eyeLookDownRight": 0.6}),
    ])
    fx.skin_flush(body, forehead, 0.09, 1, 2, f_off=int(frames * 0.45), color=(0.7, 0.0, 0.0), strength=1.0)
    look = eye + Vector((0.04, 0, -0.06))
    key_light_on(look)
    s = look + Vector((0.20, 0.03, -0.07))
    e = look + Vector((0.30, 0.05, -0.09))
    pc.cam_line(frames, s, e, look, look_end=look + Vector((0.02, 0, -0.03)), lens=24, clip=0.01)


# ================================================================ 2: hero macro of the scoop
def shot02(frames):
    """'a sharp pain can suddenly stab you': hero macro on light blue: frosty scoop on the spoon, crystals
    sparkle, cold mist pours off it; slow push in."""
    sp = spoon_with_scoop(frames=frames)
    sp.location = (0, 0, 1.0)
    sp.rotation_euler = (0, math.radians(8), math.radians(-30))
    sp.scale = (4, 4, 4)
    pc.blue_stage(target=(0, 0, 1.0), scale=0.3)
    m2 = fx.mist("Pour", (0.0, 0, 0.98), n=30, spread=0.06, rise=0.3, size=0.016, frames=frames,
                 direction=(0.1, -0.1, -1))
    pc.cam_line(frames, (-0.34, -0.60, 1.16), (-0.26, -0.46, 1.12), (-0.03, 0, 1.04), lens=45, clip=0.01)


# ================================================================ x-ray head on the blue stage
class Head:
    """X-ray head: glassy skin shell, see-through skull, brain, our own trigeminal nerve.
    p(u, v, w): point in skull box coordinates (u lateral -1..1, v 0 front -> 1 back, w 0 chin -> 1 crown)."""

    def __init__(self, nerve=True):
        stage_target = Vector((0, 0, 1.55))
        body, rig = character.build_character("woman")
        character.relax_arms(rig, 70)
        bpy.context.view_layer.update()
        for o in rig.children:
            if o.type == "MESH" and o is not body:
                o.hide_render = True
        for m in body.modifiers:
            if m.type == "MASK":
                m.show_render = False
        xray.assign(body, xray.xray_skin(edge_glow=1.2, opacity=0.0, blend=0.25))
        gi = body.vertex_groups["head"].index
        hv = [body.matrix_world @ v.co for v in body.data.vertices
              if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
        mn = Vector([min(v[i] for v in hv) for i in range(3)])
        mx = Vector([max(v[i] for v in hv) for i in range(3)])
        self.root = bpy.data.objects.new("HeadRoot", None)
        bpy.context.scene.collection.objects.link(self.root)
        # skull
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "skull", "scene.gltf"))
        new = [o for o in bpy.data.objects if o not in before]
        sk = bpy.data.objects[next(o.name for o in new if o.name.startswith("Object_3"))]
        w = sk.matrix_world.copy()
        sk.parent = None
        sk.matrix_world = w
        for o in new:
            if o is not sk:
                bpy.data.objects.remove(o)
        smn, smx = self._bounds(sk)
        s = (mx.z - mn.z) * 0.82 / (smx.z - smn.z)
        sk.scale = sk.scale * s
        smn, smx = self._bounds(sk)
        hc = (mn + mx) / 2
        sk.location += Vector((hc.x - (smn.x + smx.x) / 2, hc.y + 0.012 - (smn.y + smx.y) / 2, mn.z + 0.016 - smn.z))
        self.smn, self.smx = self._bounds(sk)
        xray.assign(sk, self._ghost_bone())
        sk.parent = self.root
        self.skull = sk
        # brain
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "brain", "scene.gltf"))
        br = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
        w = br.matrix_world.copy()
        br.parent = None
        br.matrix_world = w
        # measured on import: stem towards -X, front-back along Y, left-right along Z -> stand it up
        turn = Euler((0, math.radians(-90), math.radians(180))).to_matrix().to_4x4()
        br.matrix_world = turn @ br.matrix_world
        bpy.context.view_layer.update()
        bmn, bmx = self._bounds(br)
        k = (self.smx.x - self.smn.x) * 0.80 / (bmx.x - bmn.x)
        br.scale = br.scale * k
        bmn, bmx = self._bounds(br)
        top = self.p(0, 0.55, 0.965)
        br.location += Vector((top.x - (bmn.x + bmx.x) / 2, top.y - (bmn.y + bmx.y) / 2, top.z - bmx.z))
        br.parent = self.root
        self.brain = br
        self.brain_emit = self._brain_glow(br)
        self.body, self.rig = body, rig
        # mouth parts in head coordinates
        self.palate = self.p(0, 0.20, 0.33)
        self.ganglion = self.p(0.30, 0.42, 0.50)
        self.stem = self.p(0.06, 0.55, 0.50)
        if nerve:
            self.build_nerve()
        # turn everything so she faces +X: profile seen from a camera on -Y, backdrop behind
        rig.rotation_euler = (0, 0, math.radians(90))
        self.root.rotation_euler = (0, 0, math.radians(90))
        bpy.context.view_layer.update()
        self.centre = self.w(hc)
        pc.blue_stage(target=tuple(self.centre), scale=0.35)

    @staticmethod
    def _bounds(o):
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return (Vector([min(p[i] for p in pts) for i in range(3)]),
                Vector([max(p[i] for p in pts) for i in range(3)]))

    @staticmethod
    def _ghost_bone():
        m = xray.bone("GhostBone")
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Strength"].default_value = 0.05
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.45
        mix = nt.nodes.new("ShaderNodeMixShader")
        amt = nt.nodes.new("ShaderNodeMath")
        amt.operation = "MULTIPLY_ADD"
        amt.inputs[1].default_value = 0.85
        amt.inputs[2].default_value = 0.06
        amt.use_clamp = True
        nt.links.new(lw.outputs["Facing"], amt.inputs[0])
        nt.links.new(amt.outputs[0], mix.inputs["Fac"])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(b.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        return m

    @staticmethod
    def _brain_glow(br):
        m = br.data.materials[0]
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Color"].default_value = (1.0, 0.35, 0.55, 1)
        b.inputs["Emission Strength"].default_value = 0.0
        return b.inputs["Emission Strength"]

    def p(self, u, v, w):
        """Skull-box point, in the unturned frame (face towards -Y)."""
        cx = (self.smn.x + self.smx.x) / 2
        hw = (self.smx.x - self.smn.x) / 2
        return Vector((cx + u * hw, self.smn.y + v * (self.smx.y - self.smn.y),
                       self.smn.z + w * (self.smx.z - self.smn.z)))

    def w(self, local):
        """Unturned-frame point -> world point after the 90 degree turn."""
        return self.root.matrix_world @ Vector(local)

    def add(self, obj):
        obj.parent = self.root
        return obj

    # ---------------------------------------------------------------- trigeminal nerve
    def build_nerve(self):
        g = self.ganglion
        self.nerve_mats = {}
        paths = {
            "root": [self.stem, self.stem.lerp(g, 0.5) + Vector((0, 0, 0.004)), g],
            "V1": [g, self.p(0.32, 0.25, 0.60), self.p(0.30, 0.10, 0.66), self.p(0.26, 0.02, 0.78)],
            "V2": [g, self.p(0.34, 0.25, 0.45), self.p(0.40, 0.09, 0.44), self.p(0.30, 0.03, 0.42)],
            "V3": [g, self.p(0.40, 0.30, 0.32), self.p(0.42, 0.22, 0.16), self.p(0.30, 0.06, 0.08)],
            "pal": [self.p(0.30, 0.30, 0.42), self.p(0.12, 0.25, 0.36), self.palate],
        }
        self.paths = {}
        for name, pts in paths.items():
            mat = xray.glow("Nerve." + name, NERVE, strength=1.5, alpha=1.0)
            tube = skin._tube("Nerve." + name, [tuple(p) for p in pts], 0.0032 if name != "pal" else 0.0024, mat)
            self.add(tube)
            self.nerve_mats[name] = mat
            self.paths[name] = pts
        # the far side (mirror) stays dim so the near branches read
        for name in ("V1", "V2", "V3"):
            pts = [Vector((2 * self.p(0, 0, 0).x - q.x, q.y, q.z)) for q in paths[name]]
            mat = xray.glow("NerveFar." + name, NERVE, strength=0.6, alpha=0.6)
            self.add(skin._tube("NerveFar." + name, [tuple(p) for p in pts], 0.0022, mat))

    def nerve_glow(self, name, frames_values):
        e = next(n for n in self.nerve_mats[name].node_tree.nodes if n.type == "EMISSION")
        anim.socket_keys(e.inputs["Strength"], frames_values)

    def pulse(self, pts, f0, f1, name="Pulse", color=NERVE, size=0.008):
        """A bright bead racing along a polyline (in the unturned frame)."""
        bpy.ops.mesh.primitive_uv_sphere_add(radius=size)
        b = bpy.context.active_object
        b.name = name
        xray.assign(b, xray.glow(name + ".mat", color, strength=25.0, alpha=1.0))
        self.add(b)
        seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
        tot = sum(seg)
        keys, acc = [], 0.0
        for i, p in enumerate(pts):
            keys.append((f0 + (f1 - f0) * acc / tot, tuple(p)))
            if i < len(seg):
                acc += seg[i]
        anim.keys(b, "location", [(round(f), p) for f, p in keys])
        anim.keys(b, "scale", [(f0 - 1, (0.01, 0.01, 0.01)), (f0, (1, 1, 1)), (f1, (1, 1, 1)),
                               (f1 + 2, (0.01, 0.01, 0.01))])
        return b

    def palate_disc(self, color, name):
        """Glowing film on the roof of the mouth (cold wave / warm glow)."""
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
        d = bpy.context.active_object
        d.name = name
        d.location = self.palate + Vector((0, 0.005, -0.002))
        d.scale = (0.026, 0.034, 0.007)
        bpy.ops.object.shade_smooth()
        mat = xray.glow(name + ".mat", color, strength=9.0, alpha=0.0)
        xray.assign(d, mat)
        self.add(d)
        return d, next(n for n in mat.node_tree.nodes if n.type == "MIX_SHADER").inputs["Fac"]

    def tongue(self):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
        t = bpy.context.active_object
        t.name = "Tongue"
        t.scale = (0.022, 0.040, 0.011)
        t.location = self.p(0, 0.24, 0.205)
        bpy.ops.object.shade_smooth()
        tm = skin._principled("TongueMat", (0.95, 0.35, 0.42), rough=0.35, sss=0.3)
        tm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.4, 0.5, 1)
        tm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.2
        xray.assign(t, tm)
        self.add(t)
        return t

    def side_cam(self, frames, start_dist, end_dist, look_local, lens=50, up=0.0):
        look = self.w(look_local)
        return pc.cam_line(frames, look + Vector((0, -start_dist, up)), look + Vector((0, -end_dist, up)),
                           look, lens=lens, clip=0.01)


def shot04(frames):
    """'This is because the cold hits the roof of your mouth,': zoom-through into the x-ray head (profile on
    light blue): the frosty scoop slides into the mouth; a blue cold wave spreads across the palate."""
    h = Head(nerve=False)
    sp = spoon_with_scoop(frames=frames, mist=False)
    h.add(sp)
    sp.scale = (0.9, 0.9, 0.9)
    sp.rotation_euler = (0, math.radians(-8), math.radians(90))
    mouth_front = h.p(0, -0.15, 0.27)
    inside = h.p(0, 0.10, 0.27)
    anim.keys(sp, "location", [(1, tuple(mouth_front + Vector((0, -0.10, -0.01)))),
                               (int(frames * 0.3), tuple(inside))])
    d, fac = h.palate_disc(COLD, "ColdWave")
    t0 = int(frames * 0.32)
    anim.keys(d, "scale", [(t0, (0.004, 0.006, 0.004)), (t0 + 30, (0.026, 0.036, 0.007))])
    anim.socket_keys(fac, [(t0 - 1, 0.0), (t0, 0.9), (frames, 0.8)])
    m = fx.mist("Chill", (0, 0, 0), n=16, spread=0.02, rise=0.03, size=0.004, frames=frames, direction=(0, 0, 1))
    h.add(m)
    m.location = h.palate + Vector((0, 0, -0.012))
    h.side_cam(frames, 1.1, 0.42, h.p(0, 0.3, 0.42), lens=50)


def shot08(frames):
    """'and a big nerve nearby senses the sudden change.': x-ray head: the nerve lights up and a pulse
    races from the palate to the brain, which flares."""
    h = Head()
    d, fac = h.palate_disc(COLD, "ColdWave")
    anim.socket_keys(fac, [(1, 0.8)])
    f1 = int(frames * 0.25)
    for name in ("pal", "root", "V1", "V2", "V3"):
        h.nerve_glow(name, [(1, 1.0), (f1, 1.0), (f1 + 8, 8.0)])
    path = list(reversed(h.paths["pal"])) + list(reversed(h.paths["root"]))[1:]
    h.pulse(path, f1, f1 + 18)
    anim.socket_keys(h.brain_emit, [(f1 + 16, 0.0), (f1 + 20, 1.6), (frames, 0.8)])
    h.side_cam(frames, 0.60, 0.48, h.p(0, 0.4, 0.5), lens=50)


def shot09(frames):
    """'But that nerve also carries feelings from your face,': front three-quarter: the three branches
    light up one after another: forehead, cheek, jaw."""
    h = Head()
    for name in ("root", "pal"):
        h.nerve_glow(name, [(1, 3.0)])
    beats = [int(frames * x) for x in (0.12, 0.38, 0.64)]
    for name, f in zip(("V1", "V2", "V3"), beats):
        h.nerve_glow(name, [(1, 0.8), (f, 0.8), (f + 4, 14.0), (f + 14, 6.0)])
        h.pulse(h.paths[name], f - 6, f + 2, name="Pulse" + name)
    look = h.w(h.p(0.1, 0.3, 0.5))
    pc.cam_line(frames, look + Vector((0.42, -0.36, 0.04)), look + Vector((0.34, -0.29, 0.03)), look, lens=50)


def shot10(frames):
    """'so your brain gets confused': the brain glows; pulses from the palate and from the forehead arrive
    together and flicker; a big 3D question mark pops above the head."""
    h = Head()
    for name in ("pal", "root", "V1"):
        h.nerve_glow(name, [(1, 6.0)])
    for i, f in enumerate(range(1, frames, 10)):
        h.pulse(list(reversed(h.paths["pal"])) + list(reversed(h.paths["root"]))[1:], f, f + 9, name=f"PA{i}")
        h.pulse(list(reversed(h.paths["V1"])) + list(reversed(h.paths["root"]))[1:], f + 5, f + 14,
                name=f"PB{i}", color=(1.0, 0.3, 0.1))
    anim.socket_keys(h.brain_emit, [(f, v) for k, f in enumerate(range(1, frames + 1, 4))
                                    for v in [1.8 if k % 2 == 0 else 0.6]])
    q = fx.text3d("Huh", "?", tuple(h.w(h.p(0, 0.45, 1.25))), size=0.12, color=fx.YELLOW, strength=4.0,
                  facing=(0, -1, 0))
    anim.keys(q, "scale", [(int(frames * 0.25), (0.01, 0.01, 0.01)), (int(frames * 0.25) + 4, (1.2, 1.2, 1.2)),
                           (int(frames * 0.25) + 7, (1, 1, 1))])
    h.side_cam(frames, 0.80, 0.70, h.p(0, 0.45, 0.75), lens=50)


def shot12(frames):
    """'Which is why pressing your warm tongue against the roof of your mouth': the tongue presses up,
    a warm orange glow spreads and melts the blue frost."""
    h = Head(nerve=False)
    cold, cfac = h.palate_disc(COLD, "ColdWave")
    warm, wfac = h.palate_disc(WARM, "WarmGlow")
    t = h.tongue()
    up = int(frames * 0.25)
    anim.keys(t, "location", [(1, tuple(t.location)), (up, tuple(t.location + Vector((0, -0.004, 0.022))))])
    anim.keys(t, "scale", [(1, tuple(t.scale)), (up, (0.024, 0.040, 0.009))])
    anim.socket_keys(cfac, [(1, 0.85), (up, 0.85), (up + 40, 0.0)])
    anim.socket_keys(wfac, [(up - 2, 0.0), (up + 10, 0.6), (up + 40, 0.9)])
    anim.keys(warm, "scale", [(up, (0.004, 0.006, 0.004)), (up + 30, (0.026, 0.036, 0.007))])
    ch = fx.chevron_row("Press", (0, 0, 0), (0, 0, 1), n=3, size=0.014, gap=0.012, f0=2, frames=frames,
                        facing=(-1, 0, 0))
    h.add(ch)
    ch.location = h.p(0, 0.24, 0.04)
    h.side_cam(frames, 0.55, 0.40, h.p(0, 0.25, 0.30), lens=50)


# ================================================================ 5-6: palate cutaway, vessels
def palate_block(frames, shrink):
    """Block of the roof of the mouth on light blue: frosty mucosa on top, red vessels running along the cut
    face; vessels squeeze thin (shrink=True) or balloon wide and glow (shrink=False); chevrons show it."""
    pc.blue_stage(target=(0, 0, 0), scale=1.0)
    mucosa = skin._principled("Mucosa", (0.85, 0.32, 0.36), rough=0.35, sss=0.35, coat=0.4)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.45))
    b = bpy.context.active_object
    b.name = "PalateBlock"
    b.scale = (3.2, 1.4, 0.9)
    bpy.ops.object.transform_apply(scale=True)
    bev = b.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.05
    bev.segments = 3
    xray.assign(b, mucosa)
    # ridges of the palate on top
    for i in range(7):
        x = -1.35 + i * 0.45
        c = skin._tube(f"Ruga{i}", [(x, -0.65, 0.0), (x + 0.05, 0.0, 0.03), (x, 0.65, 0.0)], 0.06, mucosa)
    # frost on top
    frost = skin._principled("Frost", (0.85, 0.95, 1.0), rough=0.15, transmission=0.6, alpha=1.0)
    random.seed(5)
    cryst = []
    for i in range(140):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.015, 0.045),
                                              location=(random.uniform(-1.5, 1.5), random.uniform(-0.65, 0.65),
                                                        0.04 + random.uniform(0, 0.03)))
        o = bpy.context.active_object
        o.scale.z = 0.5
        xray.assign(o, frost)
        cryst.append(o)
    cold = xray.glow("ColdTop", COLD, strength=2.5, alpha=0.35)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.09))
    film = bpy.context.active_object
    film.scale = (3.1, 1.3, 1)
    xray.assign(film, cold)
    m = fx.mist("ColdMist", (0, 0, 0.6), n=40, spread=1.2, rise=-0.5, size=0.08, frames=frames,
                direction=(0, 0, -1))
    # vessels along the cut face
    vmat = skin._principled("Vessel", VESSEL, rough=0.3, sss=0.4, coat=0.5)
    vb = vmat.node_tree.nodes["Principled BSDF"]
    vb.inputs["Emission Color"].default_value = (1.0, 0.1, 0.05, 1)
    vessels = []
    for i, (z, r) in enumerate(((-0.32, 0.13), (-0.66, 0.10))):
        pts = [(-1.7, -0.7, z), (-0.8, -0.71, z + 0.03), (0.0, -0.7, z - 0.02), (0.8, -0.71, z + 0.02),
               (1.7, -0.7, z)]
        v = skin._tube(f"Vessel{i}", pts, r, vmat, resolution=16)
        vessels.append((v, r))
    if shrink:
        f0, f1 = int(frames * 0.15), int(frames * 0.55)
        for v, r in vessels:
            v.data.bevel_depth = r
            v.data.keyframe_insert("bevel_depth", frame=f0)
            v.data.bevel_depth = r * 0.35
            v.data.keyframe_insert("bevel_depth", frame=f1)
        anim.socket_keys(vb.inputs["Emission Strength"], [(1, 0.0)])
        for k, (v, r) in enumerate(vessels):
            z = v.data.splines[0].bezier_points[2].co.z
            fx.chevron_row(f"In{k}a", (0.0, -0.75, z + 0.28), (0, 0, -1), n=2, size=0.1, gap=0.09, f0=f0,
                           frames=frames, color=COLD)
            fx.chevron_row(f"In{k}b", (0.0, -0.75, z - 0.28), (0, 0, 1), n=2, size=0.1, gap=0.09, f0=f0,
                           frames=frames, color=COLD)
        look = (0, -0.7, -0.45)
        pc.cam_line(frames, (0.45, -3.2, 0.45), (0.3, -2.5, 0.25), look, lens=40, clip=0.05)
    else:
        f0, f1 = 3, 12
        for v, r in vessels:
            v.data.bevel_depth = r * 0.35
            v.data.keyframe_insert("bevel_depth", frame=f0)
            v.data.bevel_depth = r * 1.2
            v.data.keyframe_insert("bevel_depth", frame=f1)
        anim.socket_keys(vb.inputs["Emission Strength"], [(f0, 0.0), (f1, 2.5), (frames, 1.5)])
        anim.socket_keys(next(n for n in cold.node_tree.nodes if n.type == "MIX_SHADER").inputs["Fac"],
                         [(1, 0.35), (f1, 0.1)])
        for k, (v, r) in enumerate(vessels):
            z = v.data.splines[0].bezier_points[2].co.z
            fx.chevron_row(f"Out{k}a", (-0.3, -0.95, z + 0.30), (0, 0, 1), n=2, size=0.1, gap=0.09, f0=f1,
                           frames=frames, color=fx.PAIN_RED)
            fx.chevron_row(f"Out{k}b", (0.3, -0.95, z - 0.30), (0, 0, -1), n=2, size=0.1, gap=0.09, f0=f1,
                           frames=frames, color=fx.PAIN_RED)
        look = (0, -0.7, -0.5)
        cam, _ = pc.cam_line(frames, (0.35, -3.1, 0.35), (0.25, -2.6, 0.2), look, lens=40, clip=0.05)
        anim.shake(cam, f0, f1, amount=0.02)


def shot05(frames):
    palate_block(frames, shrink=True)


def shot06(frames):
    palate_block(frames, shrink=False)


# ================================================================ 7: inside a vessel
def shot07(frames):
    """'rushing warm blood through them,': inside a vessel: warm red cells stream past fast; green chevrons
    point the flow."""
    bpy.ops.mesh.primitive_cylinder_add(radius=1.0, depth=0.4, vertices=64, end_fill_type="NOTHING",
                                        location=(-5, 0, 0), rotation=(0, math.radians(90), 0))
    wall = bpy.context.active_object
    wall.name = "VesselWall"
    arr = wall.modifiers.new("Len", "ARRAY")
    arr.count = 100
    arr.relative_offset_displace = (0, 0, 1)
    arr.use_merge_vertices = True
    tex = bpy.data.textures.new("WallLumps", "CLOUDS")
    tex.noise_scale = 0.6
    sub = wall.modifiers.new("Sub", "SUBSURF")
    sub.levels = sub.render_levels = 2
    d = wall.modifiers.new("Lumps", "DISPLACE")
    d.texture = tex
    d.strength = 0.08
    bpy.ops.object.shade_smooth()
    wm = skin._principled("WallMat", (0.75, 0.10, 0.10), rough=0.4, sss=0.4, coat=0.15)
    wm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.15, 0.08, 1)
    wm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.08
    xray.assign(wall, wm)
    cell = skin._principled("Cell", (0.85, 0.08, 0.05), rough=0.35, sss=0.5, coat=0.4)
    cell.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.3, 0.1, 1)
    cell.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.15
    random.seed(7)
    speed = 0.12
    for i in range(70):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.105, major_segments=32, minor_segments=16)
        c = bpy.context.active_object
        c.name = f"Cell{i}"
        c.scale = (1, 1, 0.55)
        bpy.ops.object.shade_smooth()
        xray.assign(c, cell)
        y, z = random.uniform(-0.65, 0.65), random.uniform(-0.65, 0.65)
        x0 = random.uniform(0.8, 14)
        c.location = (x0, y, z)
        c.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))
        anim.keys(c, "location", [(1, (x0, y, z)), (frames, (x0 + speed * frames, y + random.uniform(-0.1, 0.1), z))])
        anim.keys(c, "rotation_euler", [(1, tuple(c.rotation_euler)),
                                        (frames, tuple(a + random.uniform(-2, 2) for a in c.rotation_euler))])
    fx.chevron_row("Flow", (3.0, 0, -0.55), (1, 0, 0), n=3, size=0.35, gap=0.4, f0=1, frames=frames, period=12, facing=(0, 0, 1))
    common.add_area_light((0, 0, 0.6), (5, 0, 0), power=20, size=0.6, color=(1.0, 0.85, 0.7), name="Lamp")
    bpy.ops.object.light_add(type="POINT", location=(4, 0, 0))
    bpy.context.active_object.data.energy = 35
    bpy.context.active_object.data.color = (1.0, 0.6, 0.4)
    w = bpy.context.scene.world or bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    pc.cam_line(frames, (-0.5, 0.1, 0.15), (0.6, 0.05, 0.1), (8, 0, 0), look_end=(9, 0, 0), lens=24, clip=0.01)


SHOTS = {1: shot01, 2: shot02, 3: shot03, 4: shot04, 5: shot05, 6: shot06, 7: shot07, 8: shot08, 9: shot09,
         10: shot10, 11: shot11, 12: shot12, 13: shot13}


def build(n, frames, quality="final"):
    k1.clear()
    common.setup_render("CYCLES", samples=48)
    vs = bpy.context.scene.view_settings
    vs.look, vs.exposure = "None", -0.3          # papercut review: blue-stage macros read washed out
    SHOTS[n](frames)
    anim.shot_render_settings(frames, quality=quality)
