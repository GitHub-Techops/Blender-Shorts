#!/bin/bash
# look.sh out.png dir frame frame ... : a strip of film frames
O=$1; D=$2; shift 2; python - "$O" "$D" "$@" <<'P'
import sys; from PIL import Image
o,d,*f=sys.argv[1:]; c=min(5,len(f)); W=Image.new("RGB",(c*400,-(-len(f)//c)*712))
for i,k in enumerate(f): W.paste(Image.open(f"{d}/{int(k):04d}.png").convert("RGB").resize((400,712)),(i%c*400,i//c*712))
W.save(o)
P
