"""Heavy downloaded props for Three.js (hat, seal): light, joined copies -> three/lite/wear_<id>.glb (made again when missing).
    python tools/three_wear.py          (starts Blender in the background, processor only)
People are never dressed in added clothes (user, 2026-12-23)."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WEAR = {"beanie": 38000, "harbor_seal": 120000}       # triangles to keep


def ensure():
    miss = [k for k in WEAR if not (ROOT / f"three/lite/wear_{k}.glb").exists() and (ROOT / f"assets/models/{k}/scene.gltf").exists()]
    if miss:
        subprocess.run([r"D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe", "-b", "--python", __file__, "--", *miss], check=True, stdout=subprocess.DEVNULL)


def convert(k):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / f"assets/models/{k}/scene.gltf"))
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode="OBJECT")
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > WEAR[k]:
        m = o.modifiers.new("d", "DECIMATE"); m.ratio = WEAR[k] / n; bpy.ops.object.modifier_apply(modifier="d")
    bpy.ops.object.shade_smooth()
    for x in list(bpy.data.objects):
        if x != o:
            bpy.data.objects.remove(x)
    bpy.ops.export_scene.gltf(filepath=str(ROOT / f"three/lite/wear_{k}.glb"), export_format="GLB", export_yup=True, export_image_format="JPEG", export_animations=False)


if __name__ == "__main__":
    if "--" in sys.argv:
        for k in sys.argv[sys.argv.index("--") + 1:]:
            convert(k)
    else:
        ensure()
