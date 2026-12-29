#!/bin/bash
# ue.sh <script.py> [seconds]        no picture (commandlet, fast)
# ue.sh -r <script.py> [seconds]     with rendering, off screen; the script must call unreal.SystemLibrary.quit_editor()
S=D:/AI/Blender-Shorts/unreal/Saved/py; B="/d/Unreal Engine/UE_5.9/Engine/Binaries/Win64"; P=D:/AI/Blender-Shorts/unreal
R=0; [ "$1" = "-r" ] && { R=1; shift; }; N=$(basename "$1" .py); L=$S/ue_$N.log; F=$P/scripts/$(basename "$1")
powershell -NoProfile -ExecutionPolicy Bypass -File $P/fast.ps1 ${2:-170} > $S/fast.log 2>&1 &   # full speed: Windows would use only the 4 slow cores
if [ $R = 1 ]; then timeout ${2:-170} env 'UE-LocalDataCachePath=D:\Unreal Engine\DDC' "$B/UnrealEditor-Cmd.exe" $P/WhyInside.uproject -ExecCmds="py $F" -RenderOffscreen -unattended -nosplash -nosound -stdout > $L 2>&1
else timeout ${2:-170} env 'UE-LocalDataCachePath=D:\Unreal Engine\DDC' "$B/UnrealEditor-Cmd.exe" $P/WhyInside.uproject -run=pythonscript -script="$F" -unattended -nosplash -nullrhi -stdout > $L 2>&1; fi
echo "exit $? log $L"; grep "LogPython.*\(>>\|Error\|Traceback\|File \"\)\|Fatal\|LogPython: Error" $L | grep -v "LogInit: Display" | sed 's/^\[[^]]*\]\[[^]]*\]//' | cut -c1-${W:-400} | tail -${T:-40}
