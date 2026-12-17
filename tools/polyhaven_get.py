"""Download Poly Haven (CC0) assets through the public API.

    python tools/polyhaven_get.py model island_tree_01 jacaranda_tree ...   -> assets/models/polyhaven/<id>/
    python tools/polyhaven_get.py hdri meadow_2 ...                         -> assets/hdri/<id>/<id>_2k.hdr
    python tools/polyhaven_get.py texture leafy_grass ...                   -> assets/textures/<id>/ (diff/nor_gl/rough/disp jpg)
    --res 1k|2k|4k (default 2k); already downloaded files are skipped.

Every downloaded id is appended to assets/polyhaven_downloads.json (id, type, res, url, bytes, date) so
ASSETS.md can be updated. Poly Haven assets are CC0: no credit line needed.
"""
import argparse
import datetime
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "asset-fetch/1.0"}
LOG = os.path.join(ROOT, "assets", "polyhaven_downloads.json")
TEX_MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl", "Rough": "rough", "Displacement": "disp", "AO": "ao"}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return os.path.getsize(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    os.replace(tmp, dest)
    return os.path.getsize(dest)


def pick(d, res):
    for r in (res, "2k", "1k", "4k"):
        if r in d:
            return r, d[r]
    raise KeyError(f"no resolution in {list(d)}")


def get_model(aid, files, res):
    r, g = pick(files["gltf"], res)
    g = g["gltf"]
    out = os.path.join(ROOT, "assets", "models", "polyhaven", aid)
    n = fetch(g["url"], os.path.join(out, os.path.basename(g["url"])))
    for rel, inc in g.get("include", {}).items():
        n += fetch(inc["url"], os.path.join(out, rel.replace("/", os.sep)))
    return r, g["url"], n


def get_hdri(aid, files, res):
    r, h = pick(files["hdri"], res)
    h = h["hdr"]
    out = os.path.join(ROOT, "assets", "hdri", aid)
    return r, h["url"], fetch(h["url"], os.path.join(out, os.path.basename(h["url"])))


def get_texture(aid, files, res):
    out = os.path.join(ROOT, "assets", "textures", aid)
    n, url, r = 0, "", res
    for key, short in TEX_MAPS.items():
        if key not in files:
            continue
        r, m = pick(files[key], res)
        m = m.get("jpg") or m.get("png")
        url = url or m["url"]
        ext = os.path.splitext(m["url"])[1]
        n += fetch(m["url"], os.path.join(out, f"{aid}_{short}_{r}{ext}"))
    return r, url, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["model", "hdri", "texture"])
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--res", default="2k")
    a = ap.parse_args()
    log = json.load(open(LOG, encoding="utf-8")) if os.path.exists(LOG) else []
    done = {(e["id"], e["type"]) for e in log}
    fn = {"model": get_model, "hdri": get_hdri, "texture": get_texture}[a.kind]
    total = 0
    for aid in a.ids:
        try:
            files = get_json(f"https://api.polyhaven.com/files/{aid}")
            r, url, n = fn(aid, files, a.res)
        except Exception as e:  # keep going, report at the end
            print(f"FAIL {a.kind} {aid}: {e}", file=sys.stderr)
            continue
        total += n
        print(f"ok {a.kind} {aid} {r} {n / 1e6:.1f} MB")
        if (aid, a.kind) not in done:
            log.append({"id": aid, "type": a.kind, "res": r, "url": f"https://polyhaven.com/a/{aid}",
                        "file": url, "bytes": n, "license": "CC0", "date": datetime.date.today().isoformat()})
            done.add((aid, a.kind))
    json.dump(log, open(LOG, "w", encoding="utf-8"), indent=1)
    print(f"total {total / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
