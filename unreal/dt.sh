#!/bin/bash
# dt.sh [material]: dust test pictures in both sets
cd /d/AI/Blender-Shorts/unreal; [ "$1" ] && ./ue.sh -r dustfx.py 170; grep "Shader compile\|error X" Saved/py/ue_dustfx.log | head -5
T=/c/Users/Hello/.claude/jobs/6ac10462/tmp; D=/d/AI/Blender-Shorts/renders/metahuman/town
[ "$2" != storm ] && { ./ue.sh -r dusttest.py 300 | grep "render\|Error"; (cd $D/dust; python ../strip.py $(cygpath -m $T)/dust.jpg); }
[ "$2" != town ] && { DESERT=1 ./ue.sh -r dusttest.py 300 | grep "render\|Error"; (cd $D/storm; python ../strip.py $(cygpath -m $T)/storm.jpg); }
