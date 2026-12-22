import subprocess
import sys

T = "renders/thumbs/rip_current/"
subprocess.run([sys.executable, "scripts/thumbs/big_text.py", T + "hero_full.png", T + "thumbnail.jpg", "WRONG", "WAY!", "--end", "560"], check=True)
