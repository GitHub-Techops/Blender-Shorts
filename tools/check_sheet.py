"""One review sheet of every shot's check frames (render_shots.py --check: first / middle / last frame).

Usage: python tools/check_sheet.py <topic> [shots...] -> tmp/check_<topic>.png
Each shot is a labelled cell of its 3 frames; 4 shots per row. Speeds up review: one look per video
instead of one strip per shot (2026-12-10).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W = 200                       # width of one frame in the sheet (1080x1920 -> 200x356)
PER_ROW = 4


def main():
    topic = sys.argv[1]
    want = {int(a) for a in sys.argv[2:]}
    base = ROOT / "videos" / topic / "frames_check"
    shots = sorted(d for d in base.iterdir() if d.is_dir() and (not want or int(d.name[4:]) in want))
    H = int(W * 16 / 9)
    cells = []
    font = ImageFont.load_default(size=28)
    for d in shots:
        frames = sorted(d.glob("f_*.png"))
        cell = Image.new("RGB", (W * 3 + 8, H + 40), (25, 25, 30))
        for i, f in enumerate(frames[:3]):
            cell.paste(Image.open(f).convert("RGB").resize((W, H)), (i * (W + 4), 40))
        ImageDraw.Draw(cell).text((6, 4), f"shot {int(d.name[4:])}", fill=(255, 220, 60), font=font)
        cells.append(cell)
    if not cells:
        raise SystemExit(f"no check frames under {base}")
    cw, ch = cells[0].size
    rows = (len(cells) + PER_ROW - 1) // PER_ROW
    sheet = Image.new("RGB", (cw * min(PER_ROW, len(cells)) + 10 * (PER_ROW - 1), ch * rows + 10 * (rows - 1)),
                      (10, 10, 12))
    for i, c in enumerate(cells):
        sheet.paste(c, ((i % PER_ROW) * (cw + 10), (i // PER_ROW) * (ch + 10)))
    out = ROOT / "tmp" / f"check_{topic}.png"
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
