"""Import each glTF given after -- into an empty scene and print a summary.
Usage: blender.exe -b --factory-startup --python tools/check_import.py -- a.gltf b.gltf
"""
import sys
import bpy

for path in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    tris = sum(len(o.data.polygons) for o in meshes)
    dims = [max((o.matrix_world @ v.co)[i] for o in meshes for v in o.data.vertices) -
            min((o.matrix_world @ v.co)[i] for o in meshes for v in o.data.vertices) for i in range(3)]
    print(f"OK {path}\n   meshes={len(meshes)} faces={tris} materials={len(bpy.data.materials)} "
          f"size_m=({dims[0]:.2f}, {dims[1]:.2f}, {dims[2]:.2f})\n   names={[o.name for o in meshes][:8]}")
