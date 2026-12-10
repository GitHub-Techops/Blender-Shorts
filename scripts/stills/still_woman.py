"""Still 1: the woman, waist-up, on the light-blue stage (character review)."""
import importlib, os, time
import bpy
from lib import common, stage, character
for m in (common, stage, character):
    importlib.reload(m)


def main(engine="CYCLES", out_name="01_woman_cycles.png", samples=96):
    # Start clean: delete everything from earlier steps.
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    body, rig = character.build_character("woman")
    character.relax_arms(rig, degrees=48)          # arms down from the A-pose

    stage.cyclorama()
    stage.studio_lights(target=(0, 0, 1.3))
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.2)

    # Waist-up framing, like a reaction shot in the genre: camera at eye height, slight 3/4 angle.
    common.add_camera(location=(0.55, -2.3, 1.42), target=(0, 0, 1.18), lens=50)
    common.setup_render(engine, samples=samples)

    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces[0].region_3d.view_perspective = "CAMERA"
            area.spaces[0].shading.type = "MATERIAL"

    t = time.time()
    common.render_still(os.path.join(common.ROOT, "renders", "stills", out_name))
    print(engine, "seconds:", round(time.time() - t, 1))
