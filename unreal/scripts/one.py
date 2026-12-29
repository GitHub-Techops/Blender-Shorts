import sys; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import mh, people
for n in list(people.SPECS): mh.make(n, people.SPECS[n]())
