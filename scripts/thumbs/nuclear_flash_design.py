import subprocess
import sys

T = "renders/thumbs/nuclear_flash/"
subprocess.run([sys.executable, "scripts/thumbs/big_text.py", T + "hero_full.png", T + "thumbnail.jpg", "10 MINUTES", "TO HIDE", "--end", "560"], check=True)
