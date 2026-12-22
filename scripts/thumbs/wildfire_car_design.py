import subprocess
import sys

T = "renders/thumbs/wildfire_car/"
subprocess.run([sys.executable, "scripts/thumbs/big_text.py", T + "hero_full.png", T + "thumbnail.jpg", "STAY", "INSIDE?!", "--end", "560"], check=True)
