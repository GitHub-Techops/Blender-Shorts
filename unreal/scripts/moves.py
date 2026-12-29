"""Bake a move + a face into the two animations a person needs (body and face must agree bone by bone: the face mesh has its own spine, neck and head)."""
import unreal, faces, re, time, json, os
MAIN = re.compile(r'^(root|pelvis|spine_0\d|neck_0\d|head|(clavicle|upperarm|lowerarm|hand|thigh|calf|foot|ball)_[lr]|(thumb|index|middle|ring|pinky)_(metacarpal|0\d)_[lr])$')   # Unreal works out the helper bones itself
READ = {}; REFS = {}
LEAD = 1.25   # seconds of movement before the first frame (30 frames of 24): no jump out of the rest pose, hair already swinging
L = unreal.AnimationLibrary; FPS = 30
def _new(name, mesh, seconds):
    p = f"/Game/Anim/{name}"; unreal.EditorAssetLibrary.does_asset_exist(p) and unreal.EditorAssetLibrary.delete_asset(p)
    f = unreal.AnimSequenceFactory(); f.target_skeleton = mesh.skeleton; f.preview_skeletal_mesh = mesh; a = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, "/Game/Anim", unreal.AnimSequence, f); c = a.controller
    c.set_frame_rate(unreal.FrameRate(FPS, 1), False); c.set_number_of_frames(unreal.FrameNumber(round(seconds * FPS)), False); return a, c
def _key(*parts, edit=None):
    """what a bake depends on, as a short code: the same code = the finished movement on disk is used again"""
    import hashlib, os, linecache; H = "D:/AI/Blender-Shorts/unreal/scripts/"; t = [repr(x) for x in parts] + [open(H + f, encoding="utf-8").read() for f in ("moves.py", "faces.py", "pose.py")]
    if edit:
        f = edit.__code__.co_filename; src = open(f if os.path.isfile(f) else os.environ["FILM"], encoding="utf-8").read().split("\n"); i = edit.__code__.co_firstlineno - 1; j = i + 1
        while j < len(src) and src[j][:1] in (" ", "\t"): j += 1
        t += src[i:j] + [repr([c.cell_contents for c in edit.__closure__ or ()])] + re.findall(r"^def (?:breath|cover)\(.*(?:\n[ \t].*)*", "\n".join(src), re.M)
    return hashlib.md5("\n".join(t).encode()).hexdigest()
def bake(name, move, body, face, seconds, beats, phase=0.0, rate=1.0, look=None, lean=0.0, only=None, edit=None, own=None, hold=None):
    """look = [(t, yaw degrees)] turns the head; lean = extra forward lean in degrees. Returns (body animation, face animation)"""
    code = _key(name, move.get_path_name(), body.get_name(), face.get_name(), seconds, beats, phase, rate, look, lean, only, own and own.get_name(), hold, edit=edit); book = "D:/AI/Blender-Shorts/unreal/Saved/py/bakes.json"; done = json.load(open(book)) if os.path.exists(book) else {}; there = [f"/Game/Anim/{name}_{k}" for k in ("body", "face") if not only or k == only]
    if done.get(name) == code and all(unreal.EditorAssetLibrary.does_asset_exist(p) for p in there): return [unreal.load_asset(p) for p in there]
    t_ = time.time(); seconds += LEAD; beats = [(0, *beats[0][1:])] + [(t + LEAD, *r) for t, *r in beats]; look = look and [(0, look[0][1])] + [(t + LEAD, y) for t, y in look]
    n = round(seconds * FPS) + 1; D = move.get_play_length(); ts = [round((phase + min(i / FPS - LEAD, 1e9 if hold is None else hold) * rate) % D * FPS) / FPS % D for i in range(n)]; bones = [b for b in map(str, L.get_animation_track_names(move)) if MAIN.match(b)]; p0, p1 = (L.get_bone_pose_for_time(move, 'pelvis', t, False).translation for t in (0, D)); go = p1 - p0; unreal.log_warning(f'>> {name}: forward movement inside the recording {go.x:.0f} {go.y:.0f} cm (taken out), start {p0.x:.0f} {p0.y:.0f}'); tr = {b: [] for b in bones}
    for t in ts:   # each recorded frame is read once
        k = (move.get_name(), round(t * FPS))
        if k not in READ: READ[k] = L.get_bone_poses_for_time(move, bones, t, False)
        for b, x in zip(bones, READ[k]): tr[b].append(unreal.Transform(x.translation, x.rotation.rotator(), x.scale3d))
    if own or edit:   # own = our person's body mesh: the move keeps their own bone lengths
        import pose; m_ = own or body; key = m_.get_name()
        if key not in REFS:
            sm = unreal.SkeletonModifier(); sm.set_skeletal_mesh(m_); REFS[key] = {b: (sm.get_bone_transform(b, False).translation, sm.get_bone_transform(b, True).rotation.rotator()) for b in map(str, sm.get_all_bone_names()) if MAIN.match(b)}
        ref = REFS[key]; Q = lambda r: (lambda q: (q.x, q.y, q.z, q.w))(unreal.MathLibrary.conv_rotator_to_quaternion(r)); pose.Pose.REF = {b: Q(r) for b, (_, r) in ref.items()}; up = ref["pelvis"][0].z / max(1, p0.z)
        for i in range(n):
            loc, rt = {}, {}
            for b in bones:
                x = tr[b][i]; v = x.translation
                if own and b in ref and b != "root": v = ref[b][0] if b != "pelvis" else unreal.Vector(v.x, v.y, v.z * up); x.translation = v
                if own and b == 'root': v = unreal.Vector(0, 0, 0); x.translation = v   # some moves travel by the root
                loc[b] = (v.x, v.y, v.z); q = x.rotation; rt[b] = (q.x, q.y, q.z, q.w)
            if edit:
                old = dict(rt); P = pose.Pose(loc, rt); edit(i / FPS - LEAD, P)
                for b in bones:
                    if rt[b] is not old[b] and rt[b] != old[b]: x = tr[b][i]; q = x.rotation; q.x, q.y, q.z, q.w = rt[b]; x.rotation = q
    def yaw(t):
        if not look: return 0
        a = [k for k in look if k[0] <= t][-1]; z = next((k for k in look if k[0] > t), a); k = 0 if z is a else (t - a[0]) / (z[0] - a[0]); k = k * k * (3 - 2 * k); return a[1] + (z[1] - a[1]) * k
    out = []; tm = [time.time()]
    for kind, mesh in (("body", body), ("face", face)):
        if only and kind != only: continue
        a, c = _new(f"{name}_{kind}", mesh, seconds); c.open_bracket("bake", False)
        for b in bones:
            if kind == "face" and not (b == "root" or b == "pelvis" or b.startswith(("spine", "neck", "head", "clavicle", "upperarm"))): continue
            try:
                if not c.add_bone_curve(b, False): continue
            except RuntimeError: continue   # the face mesh has fewer bones
            pos, rot, scl = [], [], []
            for i, x in enumerate(tr[b]):
                q = x.rotation; y = yaw(i / FPS) * {"neck_01": .25, "neck_02": .25, "head": .5}.get(b, 0)
                if y: q = q.multiply(unreal.MathLibrary.quat_make_from_euler(unreal.Vector(y, 0, 0))) if hasattr(q, "multiply") else q * unreal.MathLibrary.conv_rotator_to_quaternion(unreal.Rotator(roll=y, pitch=0, yaw=0))
                if b == 'pelvis': x.translation = x.translation - unreal.Vector(p0.x + go.x * ts[i] / D, p0.y + go.y * ts[i] / D, 0)
                pos.append(x.translation); rot.append(q); scl.append(x.scale3d)
            c.set_bone_track_keys(b, pos, rot, scl, False)
        c.close_bracket(False)
        if kind == "face":
            keys = faces.acted(beats, seconds); c.open_bracket("face", False)
            for k in sorted({k for _, e in keys for k in e}): q = "CTRL_expressions_" + k; L.add_curve(a, q, unreal.RawCurveTrackTypes.RCT_FLOAT, False); L.add_float_curve_keys(a, q, [t for t, _ in keys], [e.get(k, 0.0) for _, e in keys])
        if kind == "face": c.close_bracket(False)
        tm.append(time.time()); unreal.EditorAssetLibrary.save_loaded_asset(a); out.append(a); tm.append(time.time())
    unreal.log_warning('>> bake seconds: read %.1f, ' % (tm[0] - t_) + ', '.join('%.1f' % (b - a) for a, b in zip(tm, tm[1:])) + ' (body write, save, face write, save)'); done[name] = code; json.dump(done, open(book, 'w'), indent=0); return out
