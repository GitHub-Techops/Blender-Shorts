"""Where in the town? The pack's own camera spots in 9:16 + one from above. ue.sh -r scout.py 600 -> renders/metahuman/town/scout"""
import sys; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import town; from town import V, R
C = [(947, -179, 150, 148, 5), (-2485, 112, 150, -128, 8), (2286, -658, 170, 179, 2), (10325, -2311, 200, -158, 3), (2752, -6285, 187, 89, 0), (-18154, 391, 180, 83, 0), (-17002, 1265, 185, 15, 0), (-7072, 205, 157, -26, 0), (10263, 1020, 200, -150, 0), (4807, -612, 250, -69, 0), (0, 0, 160, 0, 2)]
def go(): town.stills("scout", [town.camera(V(x, y, z), R(roll=0, pitch=p, yaw=w), 28.0) for x, y, z, w, p in C] + [town.camera(V(-4000, -1000, 24000), R(roll=0, pitch=-90, yaw=0), 16.0)], "D:/AI/Blender-Shorts/renders/metahuman/town/scout", (540, 960), 32, 2)
town.run(town.load, go)
