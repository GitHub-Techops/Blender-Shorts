"""python three/sheet.py <topic> <out.png> shot:frame ... : a contact sheet from finished frames."""
import sys; from pathlib import Path; from PIL import Image
R = Path(__file__).resolve().parents[1]; t, out, *fs = sys.argv[1:]; ims = []
for x in fs:
    s, f = map(int, x.split(":")); ims.append(Image.open(R / f"videos/{t}/frames_three/shot{s:02}/f_{f:04}.png").convert("RGB").resize((400, 711), Image.LANCZOS))
c = min(5, len(ims)); sh = Image.new("RGB", (c * 404, -(-len(ims) // c) * 715)); [sh.paste(im, (i % c * 404, i // c * 715)) for i, im in enumerate(ims)]; sh.save(R / out)
