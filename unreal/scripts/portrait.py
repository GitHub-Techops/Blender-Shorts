"""Studio portraits of the people named in env MH_PEOPLE -> renders/metahuman/<name>.png (needs ue.sh -r)."""
import sys, os, time; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, mh, people, faces
NAMES = os.environ.get("MH_PEOPLE", "man_a").split(","); OUT = "D:/AI/Blender-Shorts/renders/metahuman"; V, R = unreal.Vector, unreal.Rotator
WAIT = float(os.environ.get("MH_WAIT", "25")); E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Game/Tmp/Studio" + str(int(time.time())))
def cmd(c): unreal.SystemLibrary.execute_console_command(None, c)
for c in ("r.HairStrands.Strands 1", "r.SkinCache.Mode 1", "r.Streaming.PoolSize 3000", "r.ScreenPercentage 100", "r.MotionBlurQuality 0", "r.SSS.HalfRes 0", "r.DepthOfFieldQuality 4", "sg.PostProcessQuality 4", "sg.ShadowQuality 4", "sg.GlobalIlluminationQuality 4", "r.VT.MaxUploadsPerFrame 64"): cmd(c)
def light(pos, aim, w, h, i, k):
    a = E.spawn_actor_from_class(unreal.RectLight, pos, unreal.MathLibrary.find_look_at_rotation(pos, aim)); l = a.get_component_by_class(unreal.RectLightComponent); l.set_mobility(unreal.ComponentMobility.MOVABLE)
    for n, v in dict(source_width=w, source_height=h, intensity_units=unreal.LightUnits.LUMENS, intensity=i, use_temperature=True, temperature=k, attenuation_radius=1500.0, barn_door_length=0.0).items(): l.set_editor_property(n, v)
FACES = [x for x in os.environ.get('MH_FACES', '').split(',') if x]   # finished people from /Game/Cast with these expressions
TEX = [int(x) for x in os.environ.get('MH_TEX', '').split(',') if x]   # try these skins on the first person
EVS = [float(x) for x in os.environ.get('MH_EV', '-5').split(',')]
st = dict(i=0, e=0, phase="load", t=0.0, actor=None, char=None, cam=None)
def head(a):
    b = [c for c in a.get_components_by_class(unreal.SkeletalMeshComponent) if "face" in c.get_name().lower()] or a.get_components_by_class(unreal.SkeletalMeshComponent); c = b[0]
    for s in ("FACIAL_C_FacialRoot", "head"):
        if c.does_socket_exist(s): return c.get_socket_location(s)
    return c.get_world_location() + V(0, 0, 165)
def setup(h):
    f = V(0, 1, 0); aim = h + V(0, 8, 0); light(h + V(-110, 150, 70), aim, 110, 110, 1500, 5600); light(h + V(150, 120, 0), aim, 160, 160, 380, 6200); light(h + V(90, -130, 80), aim, 40, 120, 1500, 6500)
    s = E.spawn_actor_from_class(unreal.SkyLight, V()); p = s.get_component_by_class(unreal.SkyLightComponent); p.set_mobility(unreal.ComponentMobility.MOVABLE); p.set_editor_property("intensity", .25)
    w = E.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), h + V(0, -260, 0)); w.set_actor_scale3d(V(14, .1, 14)); light(h + V(-60, -120, -60), h + V(0, -260, 10), 80, 80, 170, 6500)
    c = E.spawn_actor_from_class(unreal.CineCameraActor, h + V(4, 135, 2)); c.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(h + V(4, 135, 2), h + V(0, 0, 1.0)), False); k = c.get_cine_camera_component(); fb = k.filmback; fb.sensor_width = 24.0; fb.sensor_height = 30.0; k.filmback = fb; k.current_focal_length = 85.0; k.current_aperture = 5.6
    fo = k.focus_settings; fo.focus_method = unreal.CameraFocusMethod.MANUAL; fo.manual_focus_distance = 125.0; k.focus_settings = fo; pp = k.post_process_settings
    for n, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=EVS[0], auto_exposure_apply_physical_camera_exposure=False, vignette_intensity=.2, bloom_intensity=.15).items(): pp.set_editor_property("override_" + n, True); pp.set_editor_property(n, v)
    k.post_process_settings = pp; st['cam'] = c; unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).pilot_level_actor(c)
def act(x):
    face = next(c for c in st['actor'].get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == "Face"); m = face.get_skeletal_mesh_asset()
    a = faces.sequence(f"{x}_{NAMES[st['i']]}", m.skeleton, [(0, faces.FEAR[x]), (1, faces.FEAR[x])], 1, mesh=m); face.set_update_animation_in_editor(True); face.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE); face.play_animation(a, True); st['x_name'] = x
def skin(t):
    c = st['char']
    if t >= 1000:   # 1000 + 10 * hue + value (each 0-9): an iris colour instead of a skin
        e = c.eyes_settings
        for side in ('eye_left', 'eye_right'):
            q = getattr(e, side); i = q.iris; i.primary_color_u = i.secondary_color_u = (t - 1000) // 10 / 9; i.primary_color_v = i.secondary_color_v = t % 10 / 9; q.iris = i; setattr(e, side, q)
        mh.S.commit_eyes_settings(c, e); return
    s = c.get_editor_property('skin_settings'); k = s.skin; k.face_texture_index = t; s.skin = k; mh.S.commit_skin_settings(c, s)
def expose(ev):
    k = st['cam'].get_cine_camera_component(); pp = k.post_process_settings; pp.set_editor_property("auto_exposure_bias", ev); k.post_process_settings = pp
def tick(dt):
    try:
        now = time.time()
        if st['phase'] == "load":
            if st['i'] >= len(NAMES): unreal.unregister_slate_post_tick_callback(H); mh.log("done"); unreal.SystemLibrary.quit_editor(); return
            n = NAMES[st['i']]
            if FACES:
                bp = next(a for a in unreal.EditorAssetLibrary.list_assets(f"/Game/Cast/{n}", True) if a.split('.')[-1] == f"BP_{n}"); st['actor'] = E.spawn_actor_from_object(unreal.load_asset(bp), V()); st['k'] = 0; st.update(phase="aim", t=now); return
            c = unreal.load_asset(f"{mh.ROOT}/{n}"); mh.edit(c); st['char'] = c; mh.S.assemble_for_preview(character=c); st['actor'] = mh.S.spawn_meta_human_actor(character=c); st.update(phase="aim", t=now)
        elif st['phase'] == "aim" and now - st['t'] > 8:
            if FACES: act(FACES[0])
            else: mh.dress(st['char'], people.SPECS[NAMES[st['i']]]()); mh.S.on_edit_preview_collection(st['char'])
            h = head(st['actor'])
            if st['i'] == 0: mh.log("head", h, [c.get_name() for c in st['actor'].get_components_by_class(unreal.PrimitiveComponent)]); b4 = E.get_all_level_actors(); setup(h); st['h0'] = h; st['set'] = [a for a in E.get_all_level_actors() if a not in b4]
            else:   # move the studio, not the person: hair does not follow a moved person
                for a in st['set']: a.add_actor_world_offset(h - st['h0'], False, True)
                st['h0'] = h
            st.update(phase="wait", t=now)
        elif st['phase'] == "wait" and now - st['t'] > WAIT:
            ev = EVS[st['e']]; f = f"{OUT}/{NAMES[st['i']]}{'_' + st['x_name'] if FACES else ''}{'' if len(EVS) == 1 else '_ev%g' % ev}{'_t%d' % TEX[st['x']] if 'x' in st and not st.get('tdone') else ''}.png"; os.path.exists(f) and os.remove(f); unreal.AutomationLibrary.take_high_res_screenshot(1080, 1350, f, st['cam']); st.update(phase="shot", t=now, f=f)
        elif st['phase'] == "shot" and (os.path.exists(st['f']) or now - st['t'] > 40):
            if now - st['t'] < 3: return
            mh.log("shot", st['f'], os.path.exists(st['f']))
            if st['e'] + 1 < len(EVS): st['e'] += 1; expose(EVS[st['e']]); st.update(phase="wait", t=now - WAIT + 4); return
            if FACES and st['k'] + 1 < len(FACES): st['k'] += 1; act(FACES[st['k']]); st.update(phase="wait", t=now - WAIT + 4); return
            if TEX and st['i'] == 0 and not st.get('tdone'):
                st['x'] = st.get('x', -1) + 1
                if st['x'] < len(TEX): skin(TEX[st['x']]); st.update(phase="wait", t=now - WAIT + 5); return
                st['tdone'] = True
            st['e'] = 0; expose(EVS[0]); FACES or mh.S.remove_object_to_edit(st['char']); E.destroy_actor(st['actor']) if st['actor'] else None; st.update(phase="load", i=st['i'] + 1)
    except Exception as e:
        import traceback; unreal.log_error(traceback.format_exc()); unreal.unregister_slate_post_tick_callback(H); unreal.SystemLibrary.quit_editor()
H = unreal.register_slate_post_tick_callback(tick)
