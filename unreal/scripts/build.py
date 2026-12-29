"""Finished, animatable people: /Game/Cast/<name> (cinematic quality) from /Game/People/<name>."""
import sys, os, time; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, mh
mh.log("types", [x for x in dir(unreal.MetaHumanDefaultPipelineType) if x.isupper()], [x for x in dir(unreal.MetaHumanQualityLevel) if x.isupper()])
try:
    for n in (os.environ.get("MH_PEOPLE") or "hero,heroine").split(","):
        c = unreal.load_asset(f"{mh.ROOT}/{n}"); mh.edit(c); t = time.time()
        try:
            b = unreal.MetaHumanCharacterEditorBuildParameters(); b.pipeline_type = unreal.MetaHumanDefaultPipelineType.CINEMATIC; b.absolute_build_path = "/Game/Cast"; b.common_folder_path = "/Game/Cast/Common"; b.enable_wardrobe_item_validation = False
            try: mh.S.build_meta_human(character=c, params=b)
            except RuntimeError as e: mh.log(n, 'build message (checked below):', str(e)[:300])
            mh.log(n, "built", round(time.time() - t), "s")
        finally: mh.S.remove_object_to_edit(c)
    unreal.EditorAssetLibrary.save_directory("/Game/Cast", True, True)
    for a in unreal.EditorAssetLibrary.list_assets("/Game/Cast", True): 
        k = unreal.EditorAssetLibrary.find_asset_data(a).asset_class_path.asset_name
        if str(k) in ("Blueprint", "SkeletalMesh", "Skeleton", "AnimBlueprint", "ControlRigBlueprint", "GroomAsset", "PoseAsset", "ChaosOutfitAsset"): mh.log(k, a)
except Exception:
    import traceback; unreal.log_error(traceback.format_exc())
finally: unreal.SystemLibrary.quit_editor()   # never leave Unreal open and idle
