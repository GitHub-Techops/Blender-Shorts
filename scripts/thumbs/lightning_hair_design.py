import subprocess
import sys

T = "renders/thumbs/lightning_hair/"
subprocess.run([sys.executable, "scripts/thumbs/big_text.py", T + "hero_full.png", T + "thumbnail.jpg", "HAIR UP?", "RUN!", "--end", "560"], check=True)
