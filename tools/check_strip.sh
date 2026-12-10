#!/bin/sh
# Usage: tools/check_strip.sh <topic> <shot> [out.png] -> first|middle|last check frames side by side (360 px each)
d="videos/$1/frames_check/shot$(printf %02d $2)"; out="${3:-tmp/check_$1_$2.png}"
set -- $(ls "$d"/f_*.png)
ffmpeg -y -loglevel error $(for f in "$@"; do printf -- "-i %s " "$f"; done) -filter_complex "$(i=0; for f in "$@"; do printf "[$i]scale=360:-1[v$i];"; i=$((i+1)); done; i=0; for f in "$@"; do printf "[v$i]"; i=$((i+1)); done; printf "hstack=$#")" "$out" && echo "$out"
