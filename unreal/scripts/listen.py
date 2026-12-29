"""Keeps an open Unreal window scriptable: runs every .py put into Saved/py/inbox once. UnrealEditor.exe WhyInside.uproject -ExecCmds="py listen.py" """
import unreal, os, traceback
BOX = "D:/AI/Blender-Shorts/unreal/Saved/py/inbox"; KEEP = globals().setdefault("KEEP", {})
def tick(dt):
    os.makedirs(BOX, exist_ok=True)   # a Fab install clears empty folders in the project
    for f in sorted(os.listdir(BOX)):
        if f.endswith(".py"):
            p = f"{BOX}/{f}"; src = open(p, encoding="utf-8").read(); os.remove(p)
            try: exec(compile(src, f, "exec"), dict(unreal=unreal, KEEP=KEEP))
            except Exception: unreal.log_warning(">> " + traceback.format_exc().replace("\n", " | "))
# at full speed also when another window is in front (otherwise 3 updates a second: downloads ran at 9 instead of 16 MB/s)
unreal.get_default_object(unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")).set_editor_property("bThrottleCPUWhenNotForeground", False)
H = unreal.register_slate_post_tick_callback(tick); unreal.log_warning(">> listening")
