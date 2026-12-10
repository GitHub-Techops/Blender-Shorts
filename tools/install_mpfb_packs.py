"""Install MakeHuman asset packs into MPFB (headless).

Usage: blender.exe -b --python tools/install_mpfb_packs.py -- <pack.zip> [<pack.zip> ...]
"""
import sys
import bpy

packs = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for zip_path in packs:
    result = bpy.ops.mpfb.load_pack(filepath=zip_path)
    print("PACK", zip_path, result)

from bl_ext.user_default.mpfb.services import LocationService, AssetService  # noqa: E402

print("USER_DATA", LocationService.get_user_data())
for kind in ("skins", "clothes", "hair", "eyes", "poses", "proxymeshes", "eyebrows", "eyelashes", "teeth"):
    try:
        print("ASSETS", kind, len(AssetService.get_asset_list(kind)))
    except Exception as exc:  # asset kinds differ between MPFB versions
        print("ASSETS", kind, "n/a", exc)
