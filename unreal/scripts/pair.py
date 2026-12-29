"""Our man and woman in the town, dressed. ue.sh -r pair.py 600 -> renders/metahuman/town/pair. SPOT = x,y,ground,yaw they look at"""
import sys, os, math; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, town, wear, moves, mh; from town import V, R, E
X, Y, Z, YAW = map(float, os.environ.get("SPOT", "0,0,0,0").split(",")); EV = os.environ.get("MH_EV"); st = {}; F = V(math.cos(math.radians(YAW)), math.sin(math.radians(YAW)), 0); S = V(-F.y, F.x, 0)
def at(f, s, z): return V(X, Y, Z + z) + F * f + S * s
def build():
    town.load(); W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); st['p'] = {}; st['c'] = {}
    for w, side, turn in (("hero", 30, 6), ("heroine", -30, -8)):
        p = at(0, side, 0); h = unreal.SystemLibrary.line_trace_single(W, p + V(0, 0, 150), p - V(0, 0, 200), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True); g = h.to_tuple()[4].z if h else p.z; mh.log("ground", w, round(g, 1), bool(h))
        st['p'][w] = E.spawn_actor_from_object(unreal.load_asset(f"/Game/Cast/{w}/BP_{w}"), V(p.x, p.y, g), R(roll=0, pitch=0, yaw=YAW - 90 + turn)); st['c'][w] = wear.dress(st['p'][w], w)
def go():
    A = {}
    for w, ph in (("hero", 0), ("heroine", 1.0)):
        c = {x.get_name(): x for x in st['p'][w].get_components_by_class(unreal.SkeletalMeshComponent)}; mh.log(w, "parts", list(c)); A[w] = (c, moves.bake(f"pair_{w}", unreal.load_asset(f"/Game/Moves/idle_{w}"), c["Body"].get_skeletal_mesh_asset(), c["Face"].get_skeletal_mesh_asset(), 2, [(0, None, 0), (3, None, 0)], phase=ph))
    def bind(q, n):
        for w, (c, a) in A.items():
            for k, an in zip(("Body", "Face"), a): s = q.add_possessable(c[k]).add_track(unreal.MovieSceneSkeletalAnimationTrack).add_section(); s.set_range(-30, n + 12); pa = s.params; pa.animation = an; pa.force_custom_mode = True; s.params = pa
            wear.follow(q, w, st['c'][w], f"pair_{w}", unreal.load_asset(f"/Game/Moves/idle_{w}"), 2, n, phase=dict(hero=0, heroine=1.0)[w])
    def cam(f, s, z, tz, focal, stop=4.0): a, b = at(f, s, z), at(0, 0, tz); return town.camera(a, unreal.MathLibrary.find_look_at_rotation(a, b), focal, stop, float(EV) if EV else None, (b - a).length() - 12)
    town.stills("pair", [cam(520, 40, 135, 98, 55), cam(330, 10, 150, 130, 50), cam(260, 60, 50, 45, 45), cam(-420, 30, 120, 90, 50)], "D:/AI/Blender-Shorts/renders/metahuman/town/pair", samples=8, bind=bind, cvars={'r.HairStrands.Simulation': 0})
town.run(build, go)
