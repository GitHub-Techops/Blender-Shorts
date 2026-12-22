import subprocess
import sys

T = "renders/thumbs/forest_floor/"
subprocess.run([sys.executable, "scripts/thumbs/big_text.py", T + "hero_full.png", T + "thumbnail.jpg", "IT STEALS", "YOUR HEAT", "--end", "560"], check=True)
