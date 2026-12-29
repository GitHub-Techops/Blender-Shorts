"""After a new pack: prepare its textures in small groups (all at once runs out of memory). Finished ones are kept in the DDC. PACK=/Game/... ue.sh -r prepare.py 1500"""
import unreal, os, time
P = os.environ.get("PACK", "/Game/Downtown_West"); AR = unreal.AssetRegistryHelpers.get_asset_registry(); AR.wait_for_completion(); L = sorted(str(a.package_name) for a in AR.get_assets_by_path(P, True) if str(a.asset_class_path.asset_name) == "Texture2D"); T0 = time.time(); s = dict(i=0, n=0); say = lambda *a: unreal.log_warning(">> " + " ".join(map(str, a)))
say(len(L), "textures in", P, "memory limit", unreal.SystemLibrary.get_console_variable_int_value("Editor.AsyncAssetCompilationMaxMemoryUsage"), "GB")
def tick(dt):
    try:
        if s['i'] >= len(L): unreal.unregister_slate_post_tick_callback(H); say("time prepared", round(time.time() - T0), "s"); unreal.SystemLibrary.quit_editor(); return
        k = [unreal.load_asset(x) for x in L[s['i']:s['i'] + 24]]; unreal.SystemLibrary.execute_console_command(None, "Editor.AsyncTextureCompilationFinishAll"); s['i'] += 24; del k; unreal.SystemLibrary.collect_garbage(); say(min(s['i'], len(L)), "of", len(L), round(time.time() - T0), "s")
    except Exception:
        import traceback; unreal.log_error(traceback.format_exc()); unreal.unregister_slate_post_tick_callback(H); unreal.SystemLibrary.quit_editor()
H = unreal.register_slate_post_tick_callback(tick)
