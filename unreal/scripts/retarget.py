"""Epic's mannequin movements -> our people: /Game/Moves/<name>_<person>. No picture needed."""
import sys; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, mh
A = unreal.EditorAssetLibrary; MN = "/MoverExamples/Characters/Mannequins"; MOVES = dict(run="MM_Run_Fwd", idle="MM_Idle")
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([MN], True)
pk = A.list_assets(MN, True); mh.log("anims", [a.split(".")[-1] for a in pk if "/Animations/" in a]); src = next(o for o in (unreal.load_asset(a) for a in pk if "/Meshes/" in a) if isinstance(o, unreal.SkeletalMesh)); mh.log("source", src.get_path_name())
p = "/Game/Moves/RTG_Mannequin_People"; OLD = A.does_asset_exist(p); rt = unreal.load_asset(p) if OLD else unreal.AssetToolsHelpers.get_asset_tools().create_asset("RTG_Mannequin_People", "/Game/Moves", unreal.IKRetargeter, unreal.IKRetargetFactory()); c = unreal.IKRetargeterController.get_controller(rt); T = unreal.RetargetSourceOrTarget
rig = unreal.load_asset(MN + "/Rigs/IK_Mannequin"); mrig = unreal.load_asset("/MetaHumanCharacter/Animation/Retargeting/IK_MH_IKRig"); c.set_ik_rig(T.SOURCE, rig); c.set_ik_rig(T.TARGET, mrig); c.set_preview_mesh(T.SOURCE, src); c.set_preview_mesh(T.TARGET, unreal.load_asset("/Game/Cast/hero/Body/SKM_hero_BodyMesh"))
for f in ("add_default_ops", "assign_ik_rig_to_all_ops"): mh.log(f, hasattr(c, f))
if not OLD and hasattr(c, "add_default_ops"): c.add_default_ops()
if hasattr(c, "assign_ik_rig_to_all_ops"): c.assign_ik_rig_to_all_ops(T.SOURCE, rig); c.assign_ik_rig_to_all_ops(T.TARGET, mrig)
c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True); c.auto_align_all_bones(T.TARGET)
mh.log("chains", {str(x.chain_name): str(c.get_source_chain(x.chain_name)) for x in unreal.IKRigController.get_controller(mrig).get_retarget_chains()}); A.save_loaded_asset(rt)
for who in ("hero", "heroine"):
    tgt = unreal.load_asset(f"/Game/Cast/{who}/Body/SKM_{who}_BodyMesh")
    for name, a in MOVES.items():
        out = unreal.IKRetargetBatchOperation.duplicate_and_retarget([A.find_asset_data(f"{MN}/Animations/Manny/{a}")], src, tgt, rt, "", "", "", f"_{who}"); mh.log("out", [str(o.package_name) for o in out])
        for o in out:
            new = f"/Game/Moves/{name}_{who}"; A.does_asset_exist(new) and A.delete_asset(new); ok = A.rename_asset(str(o.package_name), new); A.save_asset(new); q = unreal.load_asset(new); L = unreal.AnimationLibrary
            mh.log(new, ok, q.get_play_length(), "pelvis", [(round(L.get_bone_pose_for_time(q, "pelvis", t, False).translation.z), round(L.get_bone_pose_for_time(q, "root", t, False).translation.y)) for t in (0, .5, 1, 1.9)])
