#!/bin/bash
# final.sh : render the three shots at final quality. Resumable: frames that already exist are skipped.
cd "$(dirname "$0")"
BL="<USER_HOME>/Downloads/HOCO FOOTBALL GAME/work/tools/blender-5.2.2-windows-x64/blender.exe"
D="$(cygpath -m "$PWD")"
for SH in cg1 cg2 cg3; do
  echo "=== $SH start $(date +%H:%M:%S)"
  "$BL" -b work/rink.blend --python shots.py -- --shot $SH --samples 112 --out "$D/out/$SH" 2>&1 | grep --line-buffered -E "RENDERED|AVERAGE|Error|Traceback|File \"|SHOT"
  echo "=== $SH done $(date +%H:%M:%S) frames: $(ls out/$SH/*.png | wc -l)"
done
echo "=== ALL DONE $(date +%H:%M:%S)"
