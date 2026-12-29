"""Downtown West as our set. load(): a level of our own that shows the pack's town + its daylight as sub-levels (the pack's files are never changed). stills(): one picture per camera, in one render job."""
import unreal, time, os, mh
V, R = unreal.Vector, unreal.Rotator; E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LV = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); M = "/Game/Downtown_West/Maps/"; FPS = 24; st = {}
def load(light=True):
    st['lvl'] = f"/Game/Tmp/Town{int(time.time())}"; LV.new_level(st['lvl']); W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for n in ("Demo_Environment",) + (("Sub-Levels/Daytime_Lighting",) if light else ()):
        s = unreal.EditorLevelUtils.add_level_to_world(W, M + n, unreal.LevelStreamingAlwaysLoaded); mh.log("town part", n, bool(s))
    LV.set_current_level_by_name(st['lvl'].split("/")[-1]); return W
def camera(pos, rot, focal, stop=5.6, ev=None, focus=None):
    c = E.spawn_actor_from_class(unreal.CineCameraActor, pos, rot); k = c.get_cine_camera_component(); fb = k.filmback; fb.sensor_width = 18.0; fb.sensor_height = 32.0; k.filmback = fb; k.current_focal_length = focal; k.current_aperture = stop; fo = k.focus_settings
    if focus: fo.focus_method = unreal.CameraFocusMethod.MANUAL; fo.manual_focus_distance = focus
    else: fo.focus_method = unreal.CameraFocusMethod.DISABLE
    k.focus_settings = fo; pp = k.post_process_settings; d = dict(motion_blur_amount=0.0, vignette_intensity=.25, bloom_intensity=.2)
    if ev is not None: d.update(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=ev, auto_exposure_apply_physical_camera_exposure=False)
    for n, v in d.items(): pp.set_editor_property("override_" + n, True); pp.set_editor_property(n, v)
    k.post_process_settings = pp; return c
def stills(name, cams, out, size=(1080, 1920), warm=48, samples=8, done=None, bind=None, cvars={}):
    p = f"Seq_{name}_{int(time.time())}"; q = unreal.AssetToolsHelpers.get_asset_tools().create_asset(p, "/Game/Tmp", unreal.LevelSequence, unreal.LevelSequenceFactoryNew()); q.set_display_rate(unreal.FrameRate(FPS, 1)); q.set_playback_start(0); q.set_playback_end(len(cams)); t = q.add_track(unreal.MovieSceneCameraCutTrack)
    for i, c in enumerate(cams): s = t.add_section(); s.set_range(i, i + 1); s.set_camera_binding_id(q.get_binding_id(q.add_possessable(c)))
    if bind: bind(q, len(cams))
    unreal.EditorAssetLibrary.save_loaded_asset(q); LV.save_current_level(); os.makedirs(out, exist_ok=True); [os.remove(f"{out}/{f}") for f in os.listdir(out) if f.endswith(".png")]; sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem); Q = sub.get_queue(); [Q.delete_job(j) for j in Q.get_jobs()]
    j = Q.allocate_new_job(unreal.MoviePipelineExecutorJob); j.sequence = unreal.SoftObjectPath(q.get_path_name()); j.map = unreal.SoftObjectPath(st['lvl']); c = j.get_configuration(); c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase); c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG); o = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting); o.output_directory = unreal.DirectoryPath(out); o.file_name_format = "{frame_number}"; o.output_resolution = unreal.IntPoint(*size)
    aa = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting); aa.spatial_sample_count = 1; aa.temporal_sample_count = samples; aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE; aa.engine_warm_up_count = warm; aa.render_warm_up_count = warm
    v = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting); [v.add_or_update_console_variable(a, b) for a, b in {"r.HairStrands.Strands": 1, "r.SSS.HalfRes": 0, "r.Streaming.PoolSize": 3000, "r.ForceLOD": 0, "r.SkeletalMeshLODBias": -10, **cvars}.items()]
    t0 = time.time(); st['x'] = x = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    def fin(ex, ok): mh.log("time render", len(cams), "pictures", round(time.time() - t0, 1), "s", ok); (done or unreal.SystemLibrary.quit_editor)()
    x.on_executor_finished_delegate.add_callable_unique(fin); x.on_executor_errored_delegate.add_callable_unique(lambda ex, pl, fatal, txt: mh.log("render error", fatal, txt))
def run(build, go, wait=5):
    """build() once the editor is ready, go() some seconds later (hair and people need them)"""
    T0 = time.time(); s = {}
    def tick(dt):
        if time.time() - T0 < 3: return
        try:
            if 'b' not in s: s['b'] = 1; build(); s['b'] = time.time(); mh.log("time built", round(s['b'] - T0, 1)); return
            if time.time() - s['b'] < wait: return
            unreal.unregister_slate_post_tick_callback(s['h']); go()
        except Exception:
            import traceback; unreal.log_error(traceback.format_exc()); unreal.unregister_slate_post_tick_callback(s['h']); unreal.SystemLibrary.quit_editor()
    s['h'] = unreal.register_slate_post_tick_callback(tick)
