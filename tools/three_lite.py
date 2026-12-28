"""Light copies of Poly Haven plants for the Three.js renderer: python tools/three_lite.py [ids ...] (no ids = the whole outdoor kit).

The originals have up to 7 million triangles (made for Cycles). Leaves and twigs are thousands of separate little pieces: a random
part of them is kept and enlarged, so the tree keeps its outline. Trunks stay whole. Textures are used from the original folder.
Output: three/lite/<id>.gltf + .bin (generated, not in git; made again on demand by three/render.py and stills.py).
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[1]
SRC, OUT = ROOT / "assets/models/polyhaven", ROOT / "three/lite"
# id -> most triangles for one variant
KIT = {"jacaranda_tree": 130000, "island_tree_01": 130000, "tree_small_02": 120000, "fir_tree_01": 90000, "pine_tree_01": 90000, "fir_sapling": 25000,
       "pine_sapling_small": 25000, "dead_tree_trunk_02": 20000, "shrub_01": 9000, "shrub_02": 9000, "shrub_03": 9000, "shrub_04": 9000, "fern_02": 2500,
       "moss_01": 4000, "rock_moss_set_01": 9000, "dry_branches_medium_01": 6000, "grass_medium_01": 420, "grass_medium_02": 420}
# close-up copies: <id>_hd.gltf, for hero trees and the ones next to the action (few of them: heavy)
HD = {"fir_tree_01": 1100000}
NP = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
W = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def thin(P, I, budget, rng):
    """Keep random whole pieces up to the budget and grow them about their own centre."""
    if len(I) <= budget:
        return P, I
    n = len(P)
    _, uni = np.unique(np.round(P / max(np.ptp(P, axis=0).max(), 1e-9) * 2e5).astype(np.int64), axis=0, return_inverse=True)
    uni = uni.ravel(); a, b = uni[I[:, [0, 1]]], uni[I[:, [1, 2]]]; e = np.vstack([a, b]); m = uni.max() + 1
    k, lab = connected_components(coo_matrix((np.ones(len(e), bool), (e[:, 0], e[:, 1])), shape=(m, m)), directed=False)
    tri = lab[uni[I[:, 0]]]; size = np.bincount(tri, minlength=k)
    if k < 30:
        return P, I                                      # one solid piece: a trunk or a rock
    big = size > budget * .15; order = np.concatenate([np.flatnonzero(big), rng.permutation(np.flatnonzero(~big))])
    keep = np.zeros(k, bool); keep[order[: np.searchsorted(np.cumsum(size[order]), budget) + 1]] = True
    grow = min(2.6, (size[~big].sum() / max(1, size[keep & ~big].sum())) ** .42)
    vl = lab[uni]; cnt = np.bincount(vl, minlength=k); C = np.stack([np.bincount(vl, P[:, i], k) for i in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    g = np.where(big, 1.0, grow)[vl][:, None]
    return ((P - C[vl]) * g + C[vl]).astype(np.float32), I[keep[tri]]


def lite(mid, hd=False):
    name = mid + "_hd" * hd; src = next((SRC / mid).glob("*.gltf")); j = json.loads(src.read_text(encoding="utf8")); buf = [(src.parent / b["uri"]).read_bytes() for b in j["buffers"]]; rng = np.random.default_rng(5)

    def read(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; w = W[a["type"]]; t = NP[a["componentType"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride")
        if st and st != w * t().itemsize:
            raw = np.frombuffer(buf[v["buffer"]], np.uint8, st * (a["count"] - 1) + w * t().itemsize, o); idx = np.arange(a["count"])[:, None] * st + np.arange(w * t().itemsize)
            return raw[idx].copy().view(t).reshape(-1, w)
        return np.frombuffer(buf[v["buffer"]], t, a["count"] * w, o).reshape(-1, w)
    out, views, acc = bytearray(), [], []

    def put(x, kind, target):
        while len(out) % 4: out.append(0)
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": x.nbytes, "target": target}); out.extend(x.tobytes())
        d = {"bufferView": len(views) - 1, "componentType": 5125 if target == 34963 else 5126, "count": len(x) if kind != "SCALAR" else x.size, "type": kind}
        if kind == "VEC3": d.update(min=x.min(0).tolist(), max=x.max(0).tolist())
        acc.append(d); return len(acc) - 1
    before = after = 0
    for m in j["meshes"]:
        prims = [p for p in m["primitives"]]; tot = [j["accessors"][p["indices"]]["count"] // 3 for p in prims]; budget = HD[mid] if hd else KIT.get(mid, 60000)
        small = sum(t for t in tot if t <= budget * .2); rest = sum(t for t in tot if t > budget * .2)
        for p, t in zip(prims, tot):
            A = p["attributes"]; P, I = read(A["POSITION"]).astype(np.float32), read(p["indices"]).reshape(-1, 3).astype(np.int64)
            b = t if t <= budget * .2 else int(max(budget - small, budget * .3) * (t / rest) ** .8 if rest else t)
            Q, I2 = thin(P, I, b, rng); used, inv = np.unique(I2, return_inverse=True); I2 = inv.reshape(-1, 3).astype(np.uint32); before += t; after += len(I2)
            na = {"POSITION": put(np.ascontiguousarray(Q[used]), "VEC3", 34962)}
            for k, kind in (("NORMAL", "VEC3"), ("TEXCOORD_0", "VEC2")):
                if k in A: na[k] = put(np.ascontiguousarray(read(A[k])[used].astype(np.float32)), kind, 34962)
            p["attributes"] = na; p["indices"] = put(I2.reshape(-1), "SCALAR", 34963)
    for im in j.get("images", []): im["uri"] = f"../../assets/models/polyhaven/{mid}/" + im["uri"]
    for mt in j["materials"]:
        if mt.get("alphaMode") in ("BLEND", "MASK"): mt.update(alphaMode="MASK", alphaCutoff=.35, doubleSided=True)
    OUT.mkdir(exist_ok=True); (OUT / f"{name}.bin").write_bytes(out); j.update(buffers=[{"uri": f"{name}.bin", "byteLength": len(out)}], bufferViews=views, accessors=acc)
    (OUT / f"{name}.gltf").write_text(json.dumps(j), encoding="utf8"); print(f"{name:24} {before:>9,} -> {after:>8,} triangles, {len(j['meshes'])} variants")


def ensure():
    for m in KIT:
        if (SRC / m).is_dir() and not (OUT / f"{m}.gltf").exists(): lite(m)
    for m in HD:
        if (SRC / m).is_dir() and not (OUT / f"{m}_hd.gltf").exists(): lite(m, True)


if __name__ == "__main__":
    ids = sys.argv[1:]
    [lite(m) for m in ids] if ids else [lite(m) for m in KIT if (SRC / m).is_dir()]
