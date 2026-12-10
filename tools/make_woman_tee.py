"""Derive our woman's T-shirt texture from MakeHuman's CC0 female_casualsuit01:
paint out the front logo with fabric from the back panel and recolour the tee coral (jeans untouched)."""
import sys
import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
im = np.array(Image.open(src).convert("RGB")).copy()
# Front-panel logo (2048 px texture): replace with the same rows of plain fabric from the back panel.
y0, y1, x0, x1 = 300, 720, 1420, 1800
im[y0:y1, x0:x1] = im[y0:y1, 440:440 + (x1 - x0)]
# Recolour shirt pixels (top half + sleeve pieces at bottom right) by rotating the hue of blue fabric.
hsv = np.array(Image.fromarray(im).convert("HSV")).astype(np.int16)
h, s = hsv[..., 0], hsv[..., 1]
rows, cols = np.indices(h.shape)
shirt_zone = (rows < 880) | ((rows > 1150) & (cols > 1500))
blue = (h > 120) & (h < 185) & (s > 60)          # PIL hue is 0-255
mask = shirt_zone & blue
hsv[..., 0] = np.where(mask, (h + 112) % 256, h)  # blue (about 215 deg) -> coral (about 5 deg)
hsv[..., 1] = np.where(mask, np.clip(s * 0.85, 0, 255), s)
out = Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB")
out.save(dst)
out.resize((512, 512)).save(dst.replace(".png", "_preview.png"))
print("saved", dst)
