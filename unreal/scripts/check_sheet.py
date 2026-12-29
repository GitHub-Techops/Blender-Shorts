"""One picture from chosen frames: python unreal/scripts/check_sheet.py <folder with shotNN> <out.jpg> <shot:frame/frame> ...   e.g. videos/dust_wall/frames_unreal sheet.jpg 1:0/30 5:12   (system Python, not Unreal's)"""
import glob, sys
from PIL import Image
d, out = sys.argv[1:3]; fs = []
for a in sys.argv[3:]:
    n, k = a.split(":"); f = sorted(glob.glob(f"{d}/shot{int(n):02}/*.png")); fs += [f[min(int(i), len(f) - 1)] for i in k.split("/")] if f else []
if not fs: raise SystemExit("no pictures there yet")
W, H = 468, 832; c = min(4, len(fs)); S = Image.new("RGB", (c * W, ((len(fs) - 1) // c + 1) * H))
for i, f in enumerate(fs): S.paste(Image.open(f).convert("RGB").resize((W, H), 3), (i % c * W, i // c * H))
S.save(out, quality=92)
