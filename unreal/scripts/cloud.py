"""Epic's servers: full face rig (joints + blendshapes) and high-res skin for the people in env MH_PEOPLE; saves them. Needs an Epic sign-in (a browser page opens the first time)."""
import sys, os, time; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, mh
for n in (os.environ.get("MH_PEOPLE") or "hero,heroine").split(","):
    c = unreal.load_asset(f"{mh.ROOT}/{n}"); mh.edit(c)
    try:
        t = time.time(); r = unreal.MetaHumanCharacterAutoRiggingRequestParams(); r.blocking = True; r.report_progress = False; r.rig_type = unreal.MetaHumanRigType.JOINTS_AND_BLEND_SHAPES
        mh.S.request_auto_rigging(c, r); mh.log(n, "rig", round(time.time() - t), "s, blendshapes", c.get_editor_property("has_face_dna_blendshapes"))
        t = time.time(); q = unreal.MetaHumanCharacterTextureRequestParams(); q.blocking = True; q.report_progress = False
        mh.S.request_texture_sources(c, q); mh.log(n, "skin", round(time.time() - t), "s, high-res", c.get_editor_property("has_high_resolution_textures"), "can build", mh.S.can_build_meta_human(c, True))
    finally: mh.S.remove_object_to_edit(c)
    unreal.EditorAssetLibrary.save_loaded_asset(c)
