import sys; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts"); import unreal, mh
for p in ("/Game/Street/M_MudSplat",): unreal.EditorAssetLibrary.does_asset_exist(p) and unreal.EditorAssetLibrary.delete_asset(p)
for w in ("hero", "heroine"): mh.finish(w)
