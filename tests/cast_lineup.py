"""Full-quality lineup of the rotating cast (lib/character.py ROSTER): one body shot and one face shot each.

Usage: blender.exe -b --python tests/cast_lineup.py -- [keys...]      (default: every roster key)
       python tests/cast_lineup.py --sheet                             (sheet only)
Writes renders/tests/cast/<key>_body.png, <key>_face.png and renders/tests/cast_lineup.png.
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "renders", "tests", "cast")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    keys = only or sorted({f.split("_")[0] for f in os.listdir(OUT) if f.endswith("_body.png")})
    cw, ch = 300, 533
    im = Image.new("RGB", (len(keys) * cw, 2 * ch + 40), "white")
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = None
    for i, k in enumerate(keys):
        for j, kind in enumerate(("body", "face")):
            p = os.path.join(OUT, f"{k}_{kind}.png")
            if os.path.exists(p):
                im.paste(Image.open(p).convert("RGB").resize((cw, ch)), (i * cw, 40 + j * ch))
        d.text((i * cw + 8, 8), k, fill="black", font=font)
    path = os.path.join(ROOT, "renders", "tests", "cast_lineup.png" if not only else "cast_lineup_people.png")
    im.save(path)
    print("sheet", path)


def render(keys):
    import bpy
    from mathutils import Vector
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from lib import character, common, stage
    os.makedirs(OUT, exist_ok=True)
    for key in keys:
        common.reset_scene()
        common.setup_render(width=720, height=1280, samples=256)
        bpy.context.scene.render.film_transparent = False
        stage.cyclorama()
        stage.studio_lights(target=(0, 0, 1.2))
        from lib import people
        if key in people.PEOPLE:
            person = people.load(key)
            meshes = person.meshes
        else:
            body, rig = character.build_character(key)
            if rig:
                character.relax_arms(rig)
            meshes = [body]
        bpy.context.view_layer.update()
        top = max((m.matrix_world @ Vector(c)).z for m in meshes for c in m.bound_box)
        head = Vector((0, 0, top - 0.12))
        for kind, loc, aim, lens in (("body", (0.9, -4.6, 1.0), (0, 0, top * 0.5), 50),
                                     ("face", (0.25, -1.1, head.z + 0.02), tuple(head), 70)):
            for o in [o for o in bpy.data.objects if o.name.startswith("Camera")]:
                bpy.data.objects.remove(o)
            common.add_camera(loc, aim, lens=lens)
            common.render_still(os.path.join(OUT, f"{key}_{kind}.png"))
        print(f"[cast] {key} done", flush=True)


if __name__ == "__main__":
    in_blender = "bpy" in sys.modules
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ([] if in_blender else sys.argv[1:])
    if "--sheet" in args:
        sheet()
    else:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        from lib import character
        render([a for a in args if not a.startswith("-")] or list(character.ROSTER))
