"""Jeans and shoes (City Sample Crowds) for our people. prepare(who) once: a body without the legs that the jeans hide + an invisible material for the shorts. dress(actor, who): puts them on; they follow the body bone by bone."""
import unreal
A = unreal.EditorAssetLibrary; ML = unreal.MaterialEditingLibrary; G = unreal; C = "/Game/CitySampleCrowd/Character/"
SET = dict(hero=("Male/NormalWeight/Meshes/m_tal_nrw_", "jeans", 99.0), heroine=("Female/NormalWeight/Meshes/f_tal_nrw_", "jeans", 95.0))
CUT = "/Game/Cast/{0}/Body/SKM_{0}_BodyNoLegs"
def invisible():
    p = "/Game/Cast/Common/M_Invisible"
    if not A.does_asset_exist(p):
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Invisible", "/Game/Cast/Common", unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED); c = ML.create_material_expression(m, unreal.MaterialExpressionConstant); c.set_editor_property("r", 0.0)
        ML.connect_material_property(c, "", unreal.MaterialProperty.MP_OPACITY_MASK); m.set_editor_property("used_with_skeletal_mesh", True); ML.recompile_material(m); A.save_loaded_asset(m)
    return unreal.load_asset(p)
def prepare(who):
    """delete body triangles below the waistband (not the hands, which hang at the same height)"""
    top = SET[who][2]; src = f"/Game/Cast/{who}/Body/SKM_{who}_BodyMesh"; dst = CUT.format(who)
    if A.does_asset_exist(dst): A.delete_asset(dst)
    s = A.duplicate_asset(src, dst); dm = unreal.DynamicMesh(); L = unreal.GeometryScriptMeshReadLOD(); L.lod_type = unreal.GeometryScriptLODType.SOURCE_MODEL; AU = unreal.GeometryScript_AssetUtils
    r = AU.copy_mesh_from_skeletal_mesh(s, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), L); n = dm.get_triangle_count()
    box = unreal.Box(min=unreal.Vector(-30, -60, -20), max=unreal.Vector(30, 60, top)); sel = unreal.GeometryScript_MeshSelection.select_mesh_elements_in_box(dm, box, unreal.GeometryScriptMeshSelectionType.TRIANGLES, False, 3)
    sel = [x for x in (sel if isinstance(sel, tuple) else (sel,)) if isinstance(x, unreal.GeometryScriptMeshSelection)][0]; unreal.GeometryScript_MeshEdits.delete_selected_triangles_from_mesh(dm, sel)
    W = unreal.GeometryScriptMeshWriteLOD(); W.lod_index = 0; o = unreal.GeometryScriptCopyMeshToAssetOptions(); o.enable_recompute_normals = False; o.enable_recompute_tangents = False; r = AU.copy_mesh_to_skeletal_mesh(dm, s, o, W); A.save_loaded_asset(s); unreal.log_warning(f">> WEAR {who} body triangles {n} -> {dm.get_triangle_count()} {r[-1] if isinstance(r, tuple) else r}")
def dress(actor, who):
    base, legs, _ = SET[who]; comp = {c.get_name(): c for c in actor.get_components_by_class(unreal.SkeletalMeshComponent)}; body = comp["Body"]; out = comp["SkeletalMesh"]
    for i, n in enumerate(out.get_material_slot_names()):
        if "short" in str(n).lower() and "shirt" not in str(n).lower(): out.set_material(i, invisible())
    body.set_skinned_asset_and_update(unreal.load_asset(CUT.format(who)))
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); new = []
    for part in (legs, "oxfords"):
        h = sub.k2_gather_subobject_data_for_instance(actor)[0]; p = unreal.AddNewSubobjectParams(); p.parent_handle = h; p.new_class = unreal.SkeletalMeshComponent; hh, why = sub.add_new_subobject(p); c = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sub.k2_find_subobject_data_from_handle(hh))
        c.attach_to_component(body, "", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, False); c.set_skinned_asset_and_update(unreal.load_asset(C + base + part)); c.set_leader_pose_component(body, True); new.append(c)
        for i, n in enumerate(c.get_material_slot_names()):
            if str(n) == 'M_Body': c.set_material(i, body.get_material(0))   # bare ankles: our own skin
    return new
