"""5-second test on the brick street: shot 1 frightened close-up (2 s), shot 2 both run from the falling front through dust (3 s). One Unreal session. ue.sh -r -> renders/metahuman/film/run/s1, s2"""
import sys, os, time, math, random; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, mh, faces, moves
V, R = unreal.Vector, unreal.Rotator; E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LV = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); ML = unreal.MaterialEditingLibrary; A = unreal.EditorAssetLibrary
D = "/Game/Street"; K = D + "/modular_urban_apartments_facade/modular_urban_apartments_facade_2k/StaticMeshes/"; OUT = "D:/AI/Blender-Shorts/renders/metahuman/film/run"; FPS = 24; SHOTS = os.environ.get("MH_SHOTS", "s1,s2").split(","); st = {}; T0 = time.time(); FN = unreal.FrameNumber; SUN = 300.0; EV = float(os.environ.get("MH_EV", "-5.2"))
def mark(w): mh.log("time", w, round(time.time() - T0, 1), "s")
KIT = {}
def home(n):
    """where the kit file keeps this piece (its place is baked into the imported mesh): taken off again when we place it"""
    if not KIT:
        import json
        g = json.load(open("D:/AI/Blender-Shorts/assets/models/polyhaven/modular_urban_apartments_facade/modular_urban_apartments_facade_2k.gltf")); KIT.update({q["name"]: q.get("translation", [0, 0, 0]) for q in g["nodes"]})
        d = next(q for q in g["nodes"] if q["name"] == "door_centered_large_01"); a = g["accessors"][g["meshes"][d["mesh"]]["primitives"][0]["attributes"]["POSITION"]]; b = unreal.load_asset(K + d["name"]).get_bounding_box(); mh.log("door in file", a["min"], a["max"], d["translation"], "in Unreal", [round(v, 1) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)])
        KIT["_"] = 1 if abs(b.min.x - 100 * (a["min"][0] + d["translation"][0])) < 5 else 0
    t = KIT[n]; k = 100 * KIT["_"]; return t[0] * k, t[2] * k, t[1] * k
def piece(n, x, y, z=0.0, yaw=0.0): hx, hy, hz_ = home(n); c_, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); x, y, z = x - hx * c_ + hy * s_, y - hx * s_ - hy * c_, z - hz_; a = E.spawn_actor_from_object(unreal.load_asset(K + n), V(x, y, z), R(0, 0, yaw)); a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); return a
def facade(cx, cy, cols=5, floors=4, yaw=0.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); door = cols // 2; crowns = []
    def put(n, x, z, y=0.0): return piece(n, cx + x * c - y * s, cy + x * s + y * c, z, yaw)
    for i in range(cols):
        x = -cols * 150 + 300 + i * 300
        for f in range(floors):
            z = f * 300
            if f == 0:
                for n in (("wall_door_centered_large_01", "door_centered_large_01") if i == door else ("wall_window_centered_large_02", "window_centered_large_02", "base_standard_01")): put(n, x, z)
            else:
                k = "03" if f == floors - 1 else "01" if f == 1 else "02"; t = "double" if (i + door % 2) % 2 else "large"; put(f"wall_window_centered_{t}_{k}", x, z); put(f"window_centered_{t}_{k}", x, z); put("cornice_standard_standard_01", x, z - 10)
        crowns.append(put("crown_standard_standard_01", x, floors * 300))
    b = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), V(cx + 385 * s, cy - 385 * c, floors * 150), R(0, 0, yaw)); b.set_actor_scale3d(V(cols * 3, 7, floors * 3)); return crowns
def slab(m, x, y, w, d, top): a = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), V(x, y, top - 10)); a.set_actor_scale3d(V(w / 100, d / 100, .2)); a.static_mesh_component.set_material(0, unreal.load_asset(f"{D}/{m}"))
def kerb(x, y, w, top):
    """plain stone edge: the pavement picture would be stretched on an upright side"""
    p = D + "/M_Kerb"
    if not A.does_asset_exist(p):
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Kerb", D, unreal.Material, unreal.MaterialFactoryNew()); c = ML.create_material_expression(m, unreal.MaterialExpressionConstant3Vector); c.set_editor_property("constant", unreal.LinearColor(.30, .28, .25)); r = ML.create_material_expression(m, unreal.MaterialExpressionConstant); r.set_editor_property("r", .92)
        ML.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR); ML.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS); ML.recompile_material(m); A.save_loaded_asset(m)
    for i in range(int(w // 100)):
        a = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), V(x - w / 2 + 50 + i * 100, y, top - 9.5)); a.set_actor_scale3d(V(.993, .16, .2)); a.static_mesh_component.set_material(0, unreal.load_asset(p))
def sky_material():
    p = D + "/M_Sky"
    if A.does_asset_exist(p): A.delete_asset(p)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Sky", D, unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", True); m.set_editor_property("is_sky", True); tex = unreal.load_asset(D + "/tex/kloofendal_48d_partly_cloudy_puresky_2k")
    cv = ML.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS); mi = ML.create_material_expression(m, unreal.MaterialExpressionMultiply); mi.set_editor_property("const_b", -1.0); s = ML.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameterCube); s.set_editor_property("texture", tex); s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); k = ML.create_material_expression(m, unreal.MaterialExpressionMultiply); k.set_editor_property("const_b", 55.0)
    ML.connect_material_expressions(cv, "", mi, "A"); ML.connect_material_expressions(mi, "", s, "UVs"); ML.connect_material_expressions(s, "RGB", k, "A"); ML.connect_material_property(k, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR); ML.recompile_material(m); A.save_loaded_asset(m); return m, tex
def place():
    st['lvl'] = f"/Game/Tmp/Street{int(time.time())}"; LV.new_level(st['lvl']); st['crowns'] = facade(0, -450); facade(-1540, -480, 5, 3); facade(1540, -470, 5, 5); facade(-900, 4200, 5, 4, 180); facade(700, 4200, 5, 3, 180)
    slab("M_concrete_pavement", 0, -300, 9000, 540, 12); slab("M_asphalt_02", 0, 1900, 9000, 3860, 0); slab("M_concrete_pavement", 0, 4100, 9000, 540, 12)
    E.spawn_actor_from_object(unreal.load_asset(next(a for a in A.list_assets(D + "/street_lamp_02", True) if "StaticMeshes" in a)), V(330, -210, 12))
    for x, y, w in ((-420, 330, 14), (-590, 420, -20)): E.spawn_actor_from_object(unreal.load_asset(next(a for a in A.list_assets(D + "/concrete_road_barrier", True) if "StaticMeshes" in a)), V(x, y, 0), R(0, 0, w))
    kerb(0, -26, 3600, 12); kerb(0, 3826, 3600, 12)
    m, tex = sky_material(); ball = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Sphere"), V()); ball.set_actor_scale3d(V(2000, 2000, 2000)); ball.static_mesh_component.set_material(0, m); ball.static_mesh_component.set_cast_shadow(False)
    d = E.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 900), R(roll=0, pitch=-46, yaw=-118)); l = d.get_component_by_class(unreal.DirectionalLightComponent); l.set_mobility(unreal.ComponentMobility.MOVABLE); [l.set_editor_property(a, b) for a, b in dict(intensity=SUN, use_temperature=True, temperature=5300.0, light_source_angle=1.2).items()]
    k = E.spawn_actor_from_class(unreal.SkyLight, V()).get_component_by_class(unreal.SkyLightComponent); k.set_mobility(unreal.ComponentMobility.MOVABLE); [k.set_editor_property(a, b) for a, b in dict(source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=tex, intensity=42.0, lower_hemisphere_is_black=False).items()]
    f = E.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0)).get_component_by_class(unreal.ExponentialHeightFogComponent); [f.set_editor_property(a, b) for a, b in dict(fog_density=.012, fog_height_falloff=.12, fog_inscattering_luminance=unreal.LinearColor(34, 29, 23), start_distance=300.0).items()]
    st['p'] = {w: E.spawn_actor_from_object(unreal.load_asset(f"/Game/Cast/{w}/BP_{w}"), V(x, 0, 0)) for w, x in (("hero", -48), ("heroine", 62))}
def keys(ch, ks):
    for f, v in ks: ch.add_key(FN(int(f)), float(v))
def mover(q, a, fn, n, step=1):
    """fn(seconds) -> (x, y, z, roll, pitch, yaw)"""
    b = q.add_possessable(a); s = b.add_track(unreal.MovieScene3DTransformTrack).add_section(); s.set_range(-60, n + 24); ch = s.get_all_channels(); r = [(f, fn(max(0, f) / FPS)) for f in range(-2, n + 3, step)]
    for i in range(6): keys(ch[i], [(f, v[i]) for f, v in r])
    return b
def play(q, comp, anim, n): s = q.add_possessable(comp).add_track(unreal.MovieSceneSkeletalAnimationTrack).add_section(); s.set_range(-30, n + 12); pa = s.params; pa.animation = anim; pa.force_custom_mode = True; s.params = pa
def camera(focal, stop):
    c = E.spawn_actor_from_class(unreal.CineCameraActor, V(0, 500, 150)); k = c.get_cine_camera_component(); fb = k.filmback; fb.sensor_width = 18.0; fb.sensor_height = 32.0; k.filmback = fb; k.current_focal_length = focal; k.current_aperture = stop; pp = k.post_process_settings
    for n, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=EV, auto_exposure_apply_physical_camera_exposure=False, vignette_intensity=.25, bloom_intensity=.2, motion_blur_amount=.5).items(): pp.set_editor_property("override_" + n, True); pp.set_editor_property(n, v)
    k.post_process_settings = pp; return c, k
def dust(x, y, w, t0, speed=16, life=6.0, thick=.85, flip=0, z=0.0, bright=60.0):
    i = len(st.setdefault('dust', [])); n = f"MI_Dust{i:02d}"; p = f"/Game/Tmp/{n}"; A.does_asset_exist(p) and A.delete_asset(p); m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(n, "/Game/Tmp", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ML.set_material_instance_parent(m, unreal.load_asset(D + "/M_Dust"))
    for a, b in dict(T0=t0, Speed=speed, Life=life, Thick=thick, Flip=flip, Bright=bright).items(): ML.set_material_instance_scalar_parameter_value(m, a, b)
    ML.update_material_instance(m); A.save_loaded_asset(m); h = w * 9 / 16; a = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Plane"), V(x, y, z + h / 2), R(roll=90, pitch=0, yaw=0)); a.set_actor_scale3d(V(w / 100, h / 100, 1)); a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); c = a.static_mesh_component; c.set_material(0, m); c.set_cast_shadow(False); st['dust'].append(a); return a
def shot(name, n, t_off, cam, look, focal, stop, people, extra=None, near=20):
    """one sequence + one render job. cam(s) and look(s) -> Vector; people = {who: (body anim, face anim, path(s) -> (x, y))}"""
    p = f"Seq_{name}_{int(time.time())}"; q = unreal.AssetToolsHelpers.get_asset_tools().create_asset(p, "/Game/Tmp", unreal.LevelSequence, unreal.LevelSequenceFactoryNew()); q.set_display_rate(unreal.FrameRate(FPS, 1)); q.set_playback_start(0); q.set_playback_end(n)
    for w, (ab, af, path) in people.items():
        a = st['p'][w]; mover(q, a, lambda s, path=path: (*path(s), 0 if path(s)[1] > -160 else 12, 0, 0, 0), n); c = {x.get_name(): x for x in a.get_components_by_class(unreal.SkeletalMeshComponent)}; play(q, c["Body"], ab, n); play(q, c["Face"], af, n)
    ca, k = camera(focal, stop)
    def cp(s): a, b = cam(s), look(s); r = unreal.MathLibrary.find_look_at_rotation(a, b); return a.x, a.y, a.z, r.roll, r.pitch, r.yaw
    cb = mover(q, ca, cp, n); cut = q.add_track(unreal.MovieSceneCameraCutTrack).add_section(); cut.set_range(0, n); cut.set_camera_binding_id(q.get_binding_id(cb)); ft = q.add_possessable(k).add_track(unreal.MovieSceneFloatTrack); ft.set_property_name_and_path("ManualFocusDistance", "FocusSettings.ManualFocusDistance"); fs = ft.add_section(); fs.set_range(-60, n + 24); fo = k.focus_settings; fo.focus_method = unreal.CameraFocusMethod.MANUAL; k.focus_settings = fo
    def dist(s): a, b = cam(s), look(s); return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z)) - near
    keys(fs.get_all_channels()[0], [(f, dist(max(0, f) / FPS)) for f in range(-1, n + 2)])
    mt = q.add_track(unreal.MovieSceneMaterialParameterCollectionTrack); mt.set_editor_property("mpc", unreal.load_asset(D + "/MPC_Clock")); ms = mt.add_section(); ms.set_range(-60, n + 24); [ms.add_scalar_parameter_key("T", FN(int(f * q.get_tick_resolution().numerator / q.get_tick_resolution().denominator / FPS)), t_off + f / FPS) for f in range(-1, n + 2)] if hasattr(ms, "add_scalar_parameter_key") else mh.log("clock api", [x for x in dir(ms) if "key" in x or "param" in x])
    if extra: extra(q, n)
    A.save_loaded_asset(q); st.setdefault('jobs', []).append((name, q))
def fall(c, t0, n_, spin):
    """drops a piece and tips it around its own middle (its origin is far away, see home)"""
    h = c.get_actor_location(); mid = c.static_mesh_component.static_mesh.get_bounding_box(); mid = (mid.min + mid.max) * .5; w = h + mid; fl = 22.0; T = math.sqrt(2 * (w.z - fl) / 981)
    def f(s):
        u = max(0, s - t0); g = min(u, T); k = min(1, g / T); r = R(roll=70 * k * spin, pitch=9 * math.sin(math.pi * k) * spin, yaw=20 * k); o = unreal.MathLibrary.greater_greater_vector_rotator(mid, r)
        return w.x + 40 * k * spin - o.x, w.y + 330 * k - o.y, w.z - 490.5 * g * g - o.z, r.roll, r.pitch, r.yaw
    return f
def go():
    mark("scene loaded"); [mh.finish(w) for w in ("hero", "heroine")] if os.environ.get("MH_FINISH") else None
    C = {w: {x.get_name(): x for x in a.get_components_by_class(unreal.SkeletalMeshComponent)} for w, a in st['p'].items()}; H = {w: c["Face"].get_socket_location("head") for w, c in C.items()}; mh.log("heads", {w: [round(v.x), round(v.y), round(v.z)] for w, v in H.items()}); mesh = lambda w: (C[w]["Body"].get_skeletal_mesh_asset(), C[w]["Face"].get_skeletal_mesh_asset()); mv = lambda m, w: unreal.load_asset(f"/Game/Moves/{m}_{w}")
    X = dict(hero=-32, heroine=36); hz = H["hero"].z + 4
    if "s1" in SHOTS:
        a = moves.bake("s1_hero", mv("idle", "hero"), *mesh("hero"), 2.6, [(0, "alarm", .35), (.35, "alarm", 1), (.75, "alarm", 1), (1.15, "terror", 1), (3, "terror", 1)], look=[(0, 22), (.35, 22), (.62, 0), (3, 0)]); b = moves.bake("s1_heroine", mv("idle", "heroine"), *mesh("heroine"), 2.6, [(0, "alarm", .8), (1, "terror", .9), (3, "terror", 1)], phase=1.0)
        shake = lambda s: V(1.2 * math.sin(s * 41) + .8 * math.sin(s * 67), 0, 1.4 * math.sin(s * 53 + 1)) * min(1, s / .4)
        shot("s1", 48, 0.0, lambda s: V(X["hero"] + 3 + 1.5 * s, 342 - 13 * s, hz - 3) + shake(s), lambda s: V(X["hero"] - 4.5, 200, hz - 6), 70.0, 4.0, dict(hero=(*a, lambda s: (X["hero"], 200)), heroine=(*b, lambda s: (X["heroine"] + 25, 30))))
    if "s2" in SHOTS:
        a = moves.bake("s2_hero", mv("run", "hero"), *mesh("hero"), 3.6, [(0, "terror", 1), (.8, "shout", 1), (1.6, "terror", 1), (2.2, "shout", 1), (4, "terror", 1)], look=[(0, 24), (4, 24)]); b = moves.bake("s2_heroine", mv("run", "heroine"), *mesh("heroine"), 3.6, [(0, "terror", 1), (1.4, "shout", 1), (4, "terror", 1)], phase=.55, look=[(0, 0), (.5, 0), (.85, 55), (1.3, 55), (1.7, 0), (4, 0)])
        y = lambda s: 20 + 515 * s
        shot("s2", 72, 10.0, lambda s: V(8 - 5 * s, y(s) + 430 - 22 * s, 132 + 1.6 * math.sin(s * 17)), lambda s: V(1, y(s), 174), 66.0, 5.6, dict(hero=(*a, lambda s: (X["hero"], y(s))), heroine=(*b, lambda s: (X["heroine"], y(s) - 48))), extra=lambda q, n: [mover(q, st['crowns'][i], fall(st['crowns'][i], t, n, sp), n) for i, t, sp in ((1, .1, 1), (2, .45, -1), (3, .25, .6))], near=30)
    for x, yy, w, t, sp, th, fl in ((-250, -330, 700, .7, 12, .6, 0), (230, -360, 640, 1.1, 12, .55, 1)): dust(x, yy, w, t, sp, 5, th, fl)
    for x, yy, w, t, sp, th, fl in ((-420, -300, 1300, 10.5, 20, .9, 0), (170, -260, 1500, 10.8, 20, .9, 1), (560, -300, 1300, 10.65, 18, .9, 0), (-330, 40, 1000, 11.5, 20, .7, 1), (330, 260, 1050, 11.8, 20, .65, 0), (-300, 640, 800, 12.1, 22, .55, 1), (330, 900, 800, 12.35, 22, .5, 0), (-60, 1330, 800, 12.2, 26, .2, 1)): dust(x, yy, w, t, sp, 5, th, fl)
    mark("dust placed"); LV.save_current_level(); mark("animated"); sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem); Q = sub.get_queue(); [Q.delete_job(j) for j in Q.get_jobs()]
    for name, q in st['jobs']:
        d = f"{OUT}/{name}"; os.makedirs(d, exist_ok=True); [os.remove(f"{d}/{f}") for f in os.listdir(d) if f.endswith(".png")]; j = Q.allocate_new_job(unreal.MoviePipelineExecutorJob); j.sequence = unreal.SoftObjectPath(q.get_path_name()); j.map = unreal.SoftObjectPath(st['lvl']); c = j.get_configuration()
        c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase); c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG); o = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting); o.output_directory = unreal.DirectoryPath(d); o.file_name_format = "{frame_number}"; o.output_resolution = unreal.IntPoint(1080, 1920)
        aa = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting); aa.spatial_sample_count = 1; aa.temporal_sample_count = 8; aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE; aa.engine_warm_up_count = 48; aa.render_warm_up_count = 48
        v = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting); [v.add_or_update_console_variable(a, b) for a, b in {"r.HairStrands.Strands": 1, "r.SSS.HalfRes": 0, "r.Streaming.PoolSize": 3000, "r.ForceLOD": 0, "r.SkeletalMeshLODBias": -10}.items()]
    st['x'] = x = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    def done(ex, ok):
        for name, _ in st['jobs']: t = sorted(os.path.getmtime(f"{OUT}/{name}/{f}") for f in os.listdir(f"{OUT}/{name}")); mh.log("speed", name, len(t), "frames,", round((t[-1] - t[0]) / max(1, len(t) - 1), 3), "s each")
        mark("rendered"); unreal.SystemLibrary.quit_editor()
    x.on_executor_finished_delegate.add_callable_unique(done); x.on_executor_errored_delegate.add_callable_unique(lambda ex, pl, fatal, txt: mh.log("render error", fatal, txt))
def tick(dt):
    if time.time() - T0 < 3: return
    try:
        if 'placed' not in st: place(); st['placed'] = time.time(); mark("street built"); return
        if time.time() - st['placed'] < 5: return
        unreal.unregister_slate_post_tick_callback(H_); go()
    except Exception:
        import traceback; unreal.log_error(traceback.format_exc()); unreal.unregister_slate_post_tick_callback(H_); unreal.SystemLibrary.quit_editor()
H_ = unreal.register_slate_post_tick_callback(tick)
