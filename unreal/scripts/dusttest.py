import sys, os; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import town, dustfx, unreal; from town import V, R
EV = float(os.environ.get("MH_EV", "1.4")); DES = os.environ.get("DESERT"); STM = dict(Storm=1, Front=1.2e6, Rad=1000, CenY=0, Height=45000, Wild=2.6)
T = [(-500, 170, 14, dict(STM)), (-500, 170, 14, dict(STM, Down=.6, Flash=1)), (-500, 170, 12, dict(STM, Down=1, Front=450000, Rad=350000)), (-500, 170, 12, dict(STM, Down=1, Front=60000, Rad=740000))] if DES else [(100, 160, 13, dict(Front=50000)), (100, 160, 13, dict(Front=22000, Haze=1)), (100, 160, 11, dict(Front=7000, Haze=1)), (100, 150, 2, dict(Front=-600, Dens=.004, Depth=700))]
def go():
    cams = []
    for x, z, p, d in T: c = town.camera(V(x, -60 if DES else -450, z), R(roll=0, pitch=p, yaw=0 if DES else 2), 24.0, 5.6, EV); dustfx.put(c.get_cine_camera_component()); cams.append(c)
    def bind(q, n):
        ks = []
        for i, (_, _, _, d) in enumerate(T): e = dict(dustfx.S, SkyDist=300000, CenY=-450); e.update(d); e['T'] = 3 + i; ks += [(i, e), (i + .97, e)]
        dustfx.track(q, ks, n)
    town.stills("dust", cams, "D:/AI/Blender-Shorts/renders/metahuman/town/" + ("storm" if DES else "dust"), (720, 1280), 24, 8, bind=bind)
town.run(town.desert if DES else town.load, go)
