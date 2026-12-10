"""Live bridge: lets Claude build in a visible Blender window while the user watches.

Start Blender with the UI:   blender.exe --python scripts/live_bridge.py
Claude drops step scripts into live/inbox/*.py. Every half second this timer runs the oldest one
inside the 3D viewport's context, writes its printed output to live/outbox/<name>.log and moves the
script to live/done/. The viewport redraws after each step, so every change is visible.
"""
import contextlib
import io
import os
import shutil
import sys
import traceback

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LIVE = os.path.join(ROOT, "live")
INBOX, OUTBOX, DONE = (os.path.join(LIVE, d) for d in ("inbox", "outbox", "done"))
for d in (INBOX, OUTBOX, DONE):
    os.makedirs(d, exist_ok=True)
scripts_dir = os.path.join(ROOT, "scripts")
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)


def _view3d_override():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                region = next(r for r in area.regions if r.type == "WINDOW")
                return {"window": window, "screen": window.screen, "area": area, "region": region}
    return {}


def _run_next():
    try:
        pending = sorted(f for f in os.listdir(INBOX) if f.endswith(".py"))
    except FileNotFoundError:
        return 0.5
    if not pending:
        return 0.5
    name = pending[0]
    path = os.path.join(INBOX, name)
    with open(path, encoding="utf-8") as fh:
        code = fh.read()
    buf = io.StringIO()
    status = "OK"
    with contextlib.redirect_stdout(buf):
        try:
            with bpy.context.temp_override(**_view3d_override()):
                exec(compile(code, path, "exec"), {"__name__": "__live__", "__file__": path})
        except Exception:
            status = "ERROR"
            traceback.print_exc(file=buf)
    with open(os.path.join(OUTBOX, name[:-3] + ".log"), "w", encoding="utf-8") as fh:
        fh.write(f"STATUS {status}\n{buf.getvalue()}")
    shutil.move(path, os.path.join(DONE, name))
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()
    print(f"[live] {name}: {status}")
    return 0.2


bpy.app.timers.register(_run_next, first_interval=1.0, persistent=True)
print("[live] bridge running, watching", INBOX)
