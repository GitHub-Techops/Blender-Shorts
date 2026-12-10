#!/bin/sh
# Send a step to the live Blender safely: write under a temp name, then rename (atomic), then wait for its log.
# Usage: tools/send.sh <name> < script.py      (name like 250_preview)
name="$1"; root="$(dirname "$0")/.."
cat > "$root/live/inbox/$name.py.part" && mv "$root/live/inbox/$name.py.part" "$root/live/inbox/$name.py"
rm -f "$root/live/outbox/$name.log"
for i in $(seq 1 ${WAIT:-600}); do [ -f "$root/live/outbox/$name.log" ] && break; sleep 1; done
grep -v "INFO\|nodeservice" "$root/live/outbox/$name.log"
