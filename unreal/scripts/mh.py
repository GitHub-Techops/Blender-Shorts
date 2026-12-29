"""Our own people: faces mixed from several of Epic's (never one of them), saved as /Game/People/<name>. Used by the other scripts here."""
import unreal, json
S = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); ROOT = "/Game/People"; W = "/MetaHumanCharacter/Optional/Grooms/Bindings"
def log(*a): unreal.log_warning(">> " + " ".join(map(str, a)))
def preset(n): return unreal.load_asset(f"/MetaHumanCharacter/Optional/Presets/{n}.{n}")
def edit(c):
    if not S.try_add_object_to_edit(c): raise RuntimeError("cannot edit " + c.get_name())
_coef = {}
def coef(n):
    if n not in _coef:
        _coef[n] = json.load(open(r"D:/AI/Blender-Shorts/unreal/scripts/face_values.json"))[n]
    return _coef[n]
def mix(parts, push=1.0, sex=()):
    """weighted face; push > 1 moves it away from the average of `sex` (a list of names), so mixed faces keep character"""
    t = sum(parts.values()); f = [sum(coef(n)[i] * w for n, w in parts.items()) / t for i in range(len(coef(next(iter(parts)))))]
    if push != 1 and sex: m = [sum(coef(n)[i] for n in sex) / len(sex) for i in range(len(f))]; f = [a + (b - a) * push for a, b in zip(m, f)]
    return f
def wear(c, slot, path, **params):
    item = unreal.load_asset(path); key = c.internal_collection.try_add_item_from_wardrobe_item(slot, item)
    c.internal_collection.default_instance.try_add_slot_selection(unreal.MetaHumanPipelineSlotSelection(slot_name=slot, selected_item=key)); return key, params
def tune(c, worn):
    for key, params in worn:
        ps = S.get_preview_collection(c).default_instance.get_instance_parameters(item_path=unreal.MetaHumanPaletteItemPath(item_key=key)); names = [str(p.name) for p in ps]
        log(key.to_asset_name_string(), names)
        for n, v in params.items():
            p = next((p for p in ps if str(p.name).replace(" ", "") == n), None)
            if p is None: log("no parameter", n, "in", names); continue
            p.set_color(value=v) if isinstance(v, unreal.LinearColor) else p.set_float(value=v)
def dress(c, sp):
    """hair and cloth colours; needs ue.sh -r, a few seconds after S.assemble_for_preview (it builds in the background)"""
    tune(c, [(unreal_key(c, slot), pr) for slot, p, pr in sp['wear'] if pr])
def unreal_key(c, slot):
    return next(d.selection.selected_item for d in S.get_preview_collection(c).default_instance.get_slot_selection_data() if str(d.selection.slot_name) == slot)
def body(c, **k):
    b = {str(x.name).lower().replace(" ", "_").replace("/", "_"): x for x in S.get_body_constraints(c)}
    for n, v in k.items():
        if n not in b: log("no body value", n, list(b)); continue
        b[n].is_active = True; b[n].target_measurement = v
    S.set_body_constraints(c, list(b.values())); S.commit_body_state(c)
def make(name, sp):
    path = f"{ROOT}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path): unreal.EditorAssetLibrary.delete_asset(path)
    c = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, ROOT, unreal.MetaHumanCharacter, unreal.new_object(type=unreal.MetaHumanCharacterFactoryNew)); edit(c)
    try:
        body(c, **sp['body']); S.set_face_model_coefficients(c, sp['face']); S.commit_face_state(c)
        s = unreal.MetaHumanCharacterSkinSettings(); k = s.skin; [setattr(k, a, v) for a, v in sp['skin'].items()]; s.skin = k
        if sp.get('freckles'): f = s.freckles; [setattr(f, a, v) for a, v in sp['freckles'].items()]; s.freckles = f
        c.preview_material_type = unreal.MetaHumanCharacterSkinPreviewMaterial.EDITABLE; S.commit_skin_settings(c, s)
        e = c.eyes_settings
        for side in ('eye_left', 'eye_right'):
            q = getattr(e, side); i = q.iris; [setattr(i, a, v) for a, v in sp['iris'].items()]; q.iris = i; setattr(e, side, q)
        S.commit_eyes_settings(c, e); [wear(c, slot, p, **pr) for slot, p, pr in sp['wear']]
    finally: S.remove_object_to_edit(c)
    unreal.EditorAssetLibrary.save_loaded_asset(c); log("made", name); return c
def colour(m, n, who):
    import people
    ML = unreal.MaterialEditingLibrary; sc = [str(x) for x in ML.get_scalar_parameter_names(m)]; ve = [str(x) for x in ML.get_vector_parameter_names(m)]
    spec = {}; [spec.update({pth.split("/WI_")[-1]: (slot, pr)}) for slot, pth, pr in people.SPECS[who]()['wear']]
    for key, (slot, pr) in spec.items():
        if key not in n: continue
        for k, v in pr.items():
            if isinstance(v, unreal.LinearColor): hit = [x for x in ve if x.replace(" ", "").replace("_", "").lower() == k.lower() or (k == "PrimaryColorShirt" and x in ("diffuse_color_1", "diffuse_color_2")) or (k == "SecondaryColorShirt" and x in ("B_diffuse_color_1", "C_color"))] if n.endswith("Shirt") else []; [ML.set_material_instance_vector_parameter_value(m, x, v) for x in hit]
            else: hit = [x for x in sc if x.lower() in (k.lower(), "hair" + k.lower())]; [ML.set_material_instance_scalar_parameter_value(m, x, v) for x in hit]
            log("colour", n, k, hit or [x for x in sc + ve if any(q in x.lower() for q in ("melan", "red", "color", "primary", "second"))])
        if any(k in n for k in ("Eyebrows", "Mustache", "Beard")):   # short hairs go grey from their own shine
            if "Eyebrows" in n: ML.set_material_instance_vector_parameter_value(m, "hairDye", unreal.LinearColor(.012, .007, .005)); [ML.set_material_instance_scalar_parameter_value(m, x, v) for x, v in dict(hairMelanin=1, OpacityNear=2, OpacityFar=1.6, RootFade=.15, WhiteMelaninVariation=0, MelaninVariationFine=.2).items() if x in sc]
            old = {x: round(ML.get_material_instance_scalar_parameter_value(m, x), 3) for x in ("Intensity", "RIntensity", "TRTIntensity", "Roughness", "RoughnessOverall") if x in sc}
            for x, v in dict(RIntensity=0, TRTIntensity=0, Intensity=.03).items(): x in sc and ML.set_material_instance_scalar_parameter_value(m, x, v)
            log("shine", n, old)
        if n.endswith('Short'): [ML.set_material_instance_vector_parameter_value(m, x, unreal.LinearColor(.018, .028, .05)) for x in ('diffuse_color_1', 'diffuse_color_2') if x in ve]
        ML.update_material_instance(m); unreal.EditorAssetLibrary.save_loaded_asset(m)
def finish(who):
    """hair and cloth colours that a build loses; once is enough, they are saved"""
    for a in unreal.EditorAssetLibrary.list_assets(f"/Game/Cast/{who}", True):
        if any(k in a for k in ("Groom", "Hair", "Brow", "Beard", "Mustache", "Outfit", "Cloth", "Shirt")):
            m = unreal.load_asset(a)
            if isinstance(m, unreal.MaterialInstanceConstant): colour(m, a.split("/")[-1].split(".")[0], who)
