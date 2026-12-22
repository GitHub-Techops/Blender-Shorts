# Thumbnail text for power_line_v2: hero_full.png -> thumbnail.jpg, words end just above his hair.
import json
import subprocess
import sys

T = 'renders/thumbs/power_line_v2/'
hair = json.load(open(T + 'hero_full.json'))['hair'][1] * 1920
subprocess.run([sys.executable, 'scripts/thumbs/big_text.py', T + 'hero_full.png', T + 'thumbnail.jpg',
                "DON'T", 'WALK', '--end', str(round(hair - 45))], check=True)
