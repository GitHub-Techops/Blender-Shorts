"""Film a finished person with the Movie Render Queue (plays real time, unlike the edit window) -> renders/metahuman/film/<shot>/####.png. ue.sh -r; env MH_SHOT, MH_FRAMES (24 fps)."""
import sys, os, time, shutil; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, mh, faces, people
WHO = os.environ.get("MH_PEOPLE", "hero"); N = int(os.environ.get("MH_FRAMES", "72")); EV = float(os.environ.get("MH_EV", "-5")); FPS = 24; OUT = f"D:/AI/Blender-Shorts/renders/metahuman/film/{WHO}"
BENCH = os.environ.get("MH_BENCH"); OUTDOOR = os.environ.get("MH_OUTDOOR")   # bench: "name:temporal:method:height,..." renders the same shot once per setting, in one session
V, R = unreal.Vector, unreal.Rotator; E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LV = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); st = {}
def light(pos, aim, w, h, i, k):
    a = E.spawn_actor_from_class(unreal.RectLight, pos, unreal.MathLibrary.find_look_at_rotation(pos, aim)); l = a.get_component_by_class(unreal.RectLightComponent); l.set_mobility(unreal.ComponentMobility.MOVABLE)
    for n, v in dict(source_width=w, source_height=h, intensity_units=unreal.LightUnits.LUMENS, intensity=i, use_temperature=True, temperature=k, attenuation_radius=1500.0, barn_door_length=0.0).items(): l.set_editor_property(n, v)
def colour(m, n):
    ML = unreal.MaterialEditingLibrary; sc = [str(x) for x in ML.get_scalar_parameter_names(m)]; ve = [str(x) for x in ML.get_vector_parameter_names(m)]
    spec = {}; [spec.update({pth.split("/WI_")[-1]: (slot, pr)}) for slot, pth, pr in people.SPECS[WHO]()['wear']]
    for key, (slot, pr) in spec.items():
        if key not in n: continue
        for k, v in pr.items():
            if isinstance(v, unreal.LinearColor): hit = [x for x in ve if x.replace(" ", "").replace("_", "").lower() == k.lower() or (k == "PrimaryColorShirt" and x in ("diffuse_color_1", "diffuse_color_2")) or (k == "SecondaryColorShirt" and x in ("B_diffuse_color_1", "C_color"))] if n.endswith("Shirt") else []; [ML.set_material_instance_vector_parameter_value(m, x, v) for x in hit]
            else: hit = [x for x in sc if x.lower() in (k.lower(), "hair" + k.lower())]; [ML.set_material_instance_scalar_parameter_value(m, x, v) for x in hit]
            mh.log("colour", n, k, hit or [x for x in sc + ve if any(q in x.lower() for q in ("melan", "red", "color", "primary", "second"))])
        if any(k in n for k in ("Eyebrows", "Mustache", "Beard")):   # short hairs go grey from their own shine
            if "Eyebrows" in n: ML.set_material_instance_vector_parameter_value(m, "hairDye", unreal.LinearColor(.16, .10, .065))
            old = {x: round(ML.get_material_instance_scalar_parameter_value(m, x), 3) for x in ("Intensity", "RIntensity", "TRTIntensity", "Roughness", "RoughnessOverall") if x in sc}
            for x, v in dict(RIntensity=.12, TRTIntensity=.12, Intensity=.12).items(): x in sc and ML.set_material_instance_scalar_parameter_value(m, x, v)
            mh.log("shine", n, old)
        ML.update_material_instance(m); unreal.EditorAssetLibrary.save_loaded_asset(m)
def place():
    global actor, lvl
    lvl = f"/Game/Tmp/Film{int(time.time())}"; LV.new_level(lvl); actor = E.spawn_actor_from_object(unreal.load_asset(f"/Game/Cast/{WHO}/BP_{WHO}"), V())
    if OUTDOOR: E.spawn_actor_from_object(unreal.load_asset("/Game/Cast/heroine/BP_heroine"), V(75, -40, 0))
def outdoors(h):
    d = E.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 500), R(roll=0, pitch=-38, yaw=-125)); l = d.get_component_by_class(unreal.DirectionalLightComponent); l.set_mobility(unreal.ComponentMobility.MOVABLE); l.set_editor_property("intensity", 420.0); l.set_editor_property("atmosphere_sun_light", True)
    E.spawn_actor_from_class(unreal.SkyAtmosphere, V()); k = E.spawn_actor_from_class(unreal.SkyLight, V()).get_component_by_class(unreal.SkyLightComponent); k.set_mobility(unreal.ComponentMobility.MOVABLE); k.set_editor_property("real_time_capture", True)
    f = E.spawn_actor_from_class(unreal.ExponentialHeightFog, V()).get_component_by_class(unreal.ExponentialHeightFogComponent); f.set_editor_property("fog_density", .03); f.set_editor_property("enable_volumetric_fog", True)
    g = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), V(0, 0, -5)); g.set_actor_scale3d(V(200, 200, .1))
    for i in range(14): b = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), V(-900 + i * 140, -700 - (i * 37 % 5) * 60, 200)); b.set_actor_scale3d(V(1.1, 1.1, 3 + i % 4))
def go():
    os.makedirs(OUT, exist_ok=True); [os.remove(f"{OUT}/{f}") for f in os.listdir(OUT) if f.endswith(".png")]
    for a in unreal.EditorAssetLibrary.list_assets(f"/Game/Cast/{WHO}", True):   # colours the build lost
        m = unreal.load_asset(a)
        if isinstance(m, unreal.MaterialInstanceConstant) and any(k in a for k in ("Groom", "Hair", "Brow", "Beard", "Mustache", "Outfit", "Cloth", "Shirt")):
            colour(m, a.split("/")[-1].split(".")[0])
    sk = {c.get_name(): c for c in actor.get_components_by_class(unreal.SkeletalMeshComponent)}; mh.log("parts", list(sk))
    h = V(0, .8, 172.8 if WHO == "hero" else 154); aim = h + V(0, 8, 0)
    if OUTDOOR: outdoors(h)
    else: light(h + V(-110, 150, 70), aim, 110, 110, 1500, 5600); light(h + V(150, 120, 0), aim, 160, 160, 380, 6200); light(h + V(90, -130, 80), aim, 40, 120, 1500, 6500)
    if not OUTDOOR: w = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), h + V(0, -260, 0)); w.set_actor_scale3d(V(14, .1, 14)); light(h + V(-60, -120, -60), h + V(0, -260, 10), 80, 80, 170, 6500)
    cam = E.spawn_actor_from_class(unreal.CineCameraActor, h + V(5, 120, 1)); cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(h + V(5, 120, 1), h + V(0, 0, -1)), False); k = cam.get_cine_camera_component()
    fb = k.filmback; fb.sensor_width = 18.0; fb.sensor_height = 32.0; k.filmback = fb; k.current_focal_length = 85.0; k.current_aperture = 5.6; k.current_focal_length = 28.0 if OUTDOOR else 85.0; fo = k.focus_settings; fo.focus_method = unreal.CameraFocusMethod.MANUAL; fo.manual_focus_distance = 110.0; k.focus_settings = fo; pp = k.post_process_settings
    for n, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=EV, auto_exposure_apply_physical_camera_exposure=False, vignette_intensity=.2, bloom_intensity=.15, motion_blur_amount=.5).items(): pp.set_editor_property("override_" + n, True); pp.set_editor_property(n, v)
    k.post_process_settings = pp
    sec = N / FPS; mesh = sk["Face"].get_skeletal_mesh_asset(); anim = faces.sequence(f"closeup_{WHO}", mesh.skeleton, faces.acted([(0, None, 0), (.5 * sec / 3, None, 0), (1.0 * sec / 3, "alarm", 1), (1.6 * sec / 3, "alarm", 1), (2.1 * sec / 3, "terror", 1), (sec + 1, "terror", 1)], sec + .5), sec + .5, mesh=mesh)
    p = f"/Game/Tmp/Seq{int(time.time())}"; q = unreal.AssetToolsHelpers.get_asset_tools().create_asset(p.split("/")[-1], "/Game/Tmp", unreal.LevelSequence, unreal.LevelSequenceFactoryNew()); q.set_display_rate(unreal.FrameRate(FPS, 1)); q.set_playback_start(0); q.set_playback_end(N)
    q.add_possessable(actor); fbind = q.add_possessable(sk["Face"]); tr = fbind.add_track(unreal.MovieSceneSkeletalAnimationTrack); s = tr.add_section(); s.set_range(0, N + 12); pa = s.params; pa.animation = anim; pa.force_custom_mode = True; s.params = pa; mh.log("section", s.params.animation and s.params.animation.get_name(), s.params.force_custom_mode, s.get_start_frame(), s.get_end_frame()); mh.log("bindings", [(str(b.get_display_name()), [type(t).__name__ for t in b.get_tracks()], [o.get_path_name().split(".")[-1] if hasattr(o, "get_path_name") else o for o in unreal.SequencerTools.get_bound_objects(actor.get_world(), q, [b], unreal.SequencerScriptingRange(True, True, 0, N))[0].bound_objects]) for b in q.get_bindings()])
    cb = q.add_possessable(cam); cut = q.add_track(unreal.MovieSceneCameraCutTrack).add_section(); cut.set_range(0, N); cut.set_camera_binding_id(q.get_binding_id(cb))
    mv = cb.add_track(unreal.MovieScene3DTransformTrack).add_section(); mv.set_range(0, N); l0, r0 = cam.get_actor_location(), cam.get_actor_rotation(); ch = mv.get_all_channels()
    for i, (a, b) in enumerate([(l0.x, l0.x - 2), (l0.y, l0.y - 14), (l0.z, l0.z), (r0.roll, r0.roll), (r0.pitch, r0.pitch), (r0.yaw, r0.yaw)]): ch[i].add_key(unreal.FrameNumber(0), a); ch[i].add_key(unreal.FrameNumber(N), b)
    fc = q.add_possessable(k); ft = fc.add_track(unreal.MovieSceneFloatTrack); ft.set_property_name_and_path("ManualFocusDistance", "FocusSettings.ManualFocusDistance"); fs = ft.add_section(); fs.set_range(0, N); c0 = fs.get_all_channels()[0]; c0.add_key(unreal.FrameNumber(0), 110.0); c0.add_key(unreal.FrameNumber(N), 96.0)
    unreal.EditorAssetLibrary.save_loaded_asset(q); LV.save_current_level()
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem); Q = sub.get_queue(); [Q.delete_job(j) for j in Q.get_jobs()]
    AA = dict(none=unreal.AntiAliasingMethod.AAM_NONE, tsr=unreal.AntiAliasingMethod.AAM_TSR); jobs = [x.split(":") for x in BENCH.split(",")] if BENCH else [["", 8, "none", 1920]]
    for name, ts, meth, height in jobs:
        d = f"{OUT}/{name}" if name else OUT; os.makedirs(d, exist_ok=True); [os.remove(f"{d}/{f}") for f in os.listdir(d) if f.endswith(".png")]; st.setdefault('dirs', []).append((name, d)); height = int(height)
        j = Q.allocate_new_job(unreal.MoviePipelineExecutorJob); j.sequence = unreal.SoftObjectPath(q.get_path_name()); j.map = unreal.SoftObjectPath(lvl); c = j.get_configuration()
        c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase); c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG); o = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting); o.output_directory = unreal.DirectoryPath(d); o.file_name_format = "{frame_number}"; o.output_resolution = unreal.IntPoint(height * 9 // 16, height)
        aa = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting); aa.spatial_sample_count = 1; aa.temporal_sample_count = int(ts); aa.override_anti_aliasing = True; aa.anti_aliasing_method = AA[meth]; aa.engine_warm_up_count = 48; aa.render_warm_up_count = 48
        v = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting); [v.add_or_update_console_variable(a, b) for a, b in {"r.HairStrands.Strands": 1, "r.SSS.HalfRes": 0, "r.Streaming.PoolSize": 3000, "r.ForceLOD": 0, "r.SkeletalMeshLODBias": -10}.items()]
    st['t'] = time.time(); st['x'] = x = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    def done(ex, ok):
        for name, d in st['dirs']:
            t = sorted(os.path.getmtime(f"{d}/{f}") for f in os.listdir(d) if f.endswith(".png"))
            if len(t) > 1: mh.log("speed", name or "shot", "s per frame", round((t[-1] - t[0]) / (len(t) - 1), 3), "first frame at", round(t[0] - st['t'], 1), "last at", round(t[-1] - st['t'], 1))
        mh.log("finished", ok, round(time.time() - st['t']), "s; from start", round(time.time() - T0), "s, frames", len([f for f in os.listdir(OUT) if f.endswith(".png")])); unreal.SystemLibrary.quit_editor()
    x.on_executor_finished_delegate.add_callable_unique(done); x.on_executor_errored_delegate.add_callable_unique(lambda ex, pl, fatal, txt: mh.log("render error", fatal, txt))
T0 = time.time()
def tick(dt):
    if time.time() - T0 < 3: return
    if 'placed' not in st: st['placed'] = time.time(); place(); return   # Unreal swaps the parts of a freshly placed person: link to them only later
    if time.time() - st['placed'] < 4: return
    unreal.unregister_slate_post_tick_callback(H)
    try: go()
    except Exception:
        import traceback; unreal.log_error(traceback.format_exc()); unreal.SystemLibrary.quit_editor()
H = unreal.register_slate_post_tick_callback(tick)
