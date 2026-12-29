"""Keeps an open Unreal window scriptable: runs every .py put into Saved/py/inbox once. UnrealEditor.exe WhyInside.uproject -ExecCmds="py listen.py" """
import unreal, os, traceback
BOX = "D:/AI/Blender-Shorts/unreal/Saved/py/inbox"; KEEP = globals().setdefault("KEEP", {})
def tick(dt):
    for f in sorted(os.listdir(BOX)):
        if f.endswith(".py"):
            p = f"{BOX}/{f}"; src = open(p, encoding="utf-8").read(); os.remove(p)
            try: exec(compile(src, f, "exec"), dict(unreal=unreal, KEEP=KEEP))
            except Exception: unreal.log_warning(">> " + traceback.format_exc().replace("\n", " | "))
H = unreal.register_slate_post_tick_callback(tick); unreal.log_warning(">> listening")
