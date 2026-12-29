# Unreal Shorts (UE 5.9 + MetaHuman)

Template: `scripts/dust_wall.py` + `videos/dust_wall/script.json` (`"renderer": "unreal"`, `"unreal": {"sets": [...], "assets": [...]}`).

- Whole film: `python tools/make.py final <topic>` (pictures, thumbnail, sound, QC) or only the pictures: `python unreal/render.py <topic> [set]`.
- One shot again: `cd unreal; SET=town SHOTS=12 ./ue.sh -r dust_wall.py 240`, then `python tools/make.py assemble <topic>`.
- Motion check: add `CHECK=1 RES=720x1280 TS=4` (goes to `renders/metahuman/town/check`); `RANGE=0-30` = only these frames. View: `scripts/check_sheet.py`.
- `ue.sh <script>` without `-r` = no picture, faster. Never two Unreals at once (graphics memory).

| File | What |
|---|---|
| `town.py` | places (town, desert), camera, start |
| `dustfx.py` | dust wall, storm cloud, cold air. After changing it: `./ue.sh -r dustfx.py 170` |
| `moves.py`, `pose.py`, `faces.py` | recorded moves, own poses on top, expressions; unchanged shots are reused (`Saved/py/bakes.json`) |
| `wear.py`, `mh.py`, `fixlook.py` | jeans and shoes, hair and brow colours (`./ue.sh fixlook.py 150` applies them) |
| `mudpic.py`, `noise3d.py` | draw the mud and noise pictures (system Python) |

Not in git: `Content/` (people, Downtown West, City Sample Crowds: licences and sources in `assets/ASSETS.md`), `Saved/`. A fresh copy of the
repository needs those packs from Fab and the people built with `build.py`, `cloud.py`, `mh.py`, `retarget.py` and `wear.prepare` first.
