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
def blue(m):
    """his jeans are greenish in the pack: our own bluer copy"""
    p = "/Game/Cast/Common/MI_jeans_blue"
    if not A.does_asset_exist(p): n = A.duplicate_asset(m.get_path_name().split(".")[0], p); unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(n, "A_CrowdColor_main", unreal.LinearColor(1.15, 1.55, 2.75, 1)); unreal.MaterialEditingLibrary.update_material_instance(n); A.save_loaded_asset(n)
    return unreal.load_asset(p)
def dress(actor, who):
    base, legs, _ = SET[who]; comp = {c.get_name(): c for c in actor.get_components_by_class(unreal.SkeletalMeshComponent)}; body = comp["Body"]; out = comp["SkeletalMesh"]
    for i, n in enumerate(out.get_material_slot_names()):
        if "short" in str(n).lower() and "shirt" not in str(n).lower(): out.set_material(i, invisible())
    body.set_skinned_asset_and_update(unreal.load_asset(CUT.format(who)))
    E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); new = []
    for part in (legs, "oxfords"):   # own actors: parts added to the person's blueprint in the editor are lost at render time
        g = E.spawn_actor_from_class(unreal.SkeletalMeshActor, actor.get_actor_location()); c = g.skeletal_mesh_component; c.set_skinned_asset_and_update(unreal.load_asset(C + base + part)); g.set_actor_label(f"{who}_{part}"); T = unreal.AttachmentRule.SNAP_TO_TARGET; c.set_mobility(unreal.ComponentMobility.MOVABLE); g.attach_to_component(body, "", T, T, T, False)
        for k, n in enumerate(c.get_material_slot_names()):
            if str(n) == 'M_Body': c.set_material(k, body.get_material(0))   # bare ankles: our own skin
            if who == "hero" and "jeans" in part and "jeans" in str(c.get_material(k).get_name()).lower(): c.set_material(k, blue(c.get_material(k)))
        new.append(g)
    return new
def follow(q, who, clothes, name, move, seconds, n, **k):
    """the same movement for the clothes, made for their own skeleton (same bone names). q = sequence, n = frames; k as in moves.bake"""
    import moves
    m = clothes[0].skeletal_mesh_component.get_skeletal_mesh_asset(); a = moves.bake(name + "_wear", move, m, m, seconds, [(0, None, 0), (seconds + 2, None, 0)], only="body", **k)[0]
    for g in clothes: s = q.add_possessable(g.skeletal_mesh_component).add_track(unreal.MovieSceneSkeletalAnimationTrack).add_section(); s.set_range(-30, n + 12); pa = s.params; pa.animation = a; pa.force_custom_mode = True; s.params = pa
