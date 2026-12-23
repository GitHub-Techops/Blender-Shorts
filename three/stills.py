"""python three/stills.py <topic> [n | n@frac ...] [--n 32]: check frames at full size -> three/out/still_NN_fff.png and one sheet."""
import sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import serve, shot
if __name__ == "__main__":
    sys.path.insert(0, str(serve.ROOT / "tools")); import three_lite, three_wear; three_lite.ensure(); three_wear.ensure()
    a = sys.argv[2:]; N = 32
    if "--n" in a: i = a.index("--n"); N = int(a[i + 1]); del a[i:i + 2]
    srv, port = serve.start(); out = []
    with sync_playwright() as p:
        t = time.time(); b, g = shot.page(p, port, sys.argv[1]); print(f"load {time.time() - t:.1f}s"); t = time.time()
        for x in a or [str(i) for i in range(1, 12)]:
            n, _, fr = x.partition("@"); n = int(n); c = g.evaluate(f"count({n})")
            for q in ([float(fr)] if fr else [.05, .5, .95]):
                f = max(1, min(c, round(q * c))); name = f"three/out/still_{n:02}_{f:03}.png"; 
                try: g.evaluate(f"frame({n},{f},'{name}',{N})"); out.append(name)
                except Exception as ex: print(f"shot {n} f{f}:", " | ".join(str(ex).splitlines()[:4]))
        print(f"{len(out)} frames, {(time.time() - t) / len(out):.2f} s each"); b.close()
    ims = [Image.open(serve.ROOT / o).convert("RGB").resize((360, 640), Image.LANCZOS) for o in out]; cols = min(6, len(ims))
    sh = Image.new("RGB", (cols * 364, -(-len(ims) // cols) * 644)); [sh.paste(im, (i % cols * 364, i // cols * 644)) for i, im in enumerate(ims)]; sh.save(serve.ROOT / "three/out/sheet.png"); print(out)
