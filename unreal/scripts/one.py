import sys; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import mh, people
import os
for n in (os.environ.get("MH_PEOPLE") or "hero,heroine").split(","): mh.make(n, people.SPECS[n]())
