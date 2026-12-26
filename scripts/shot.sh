#!/bin/bash
# shot.sh <slot> <file-to-display> [geometry]
# Renders one evidence panel: a real xterm on the Xvfb display showing the captured session output.
SLOT=$1; FILE=$2; GEO=${3:-200x55}
export DISPLAY=:99
if [ ! -s "$FILE" ]; then echo "shot-$SLOT SKIP empty $FILE"; exit 0; fi
LINES=$(grep -cve '^[[:space:]]*$' "$FILE")
if [ "$LINES" -lt 3 ]; then echo "shot-$SLOT SKIP only $LINES non-empty lines in $FILE"; exit 0; fi
if ! xdpyinfo -display :99 >/dev/null 2>&1; then Xvfb :99 -screen 0 1700x1000x24 >/tmp/xvfb.log 2>&1 & sleep 4; fi
xterm -geometry "$GEO" -fa Monospace -fs 8 -T "ms3lab $SLOT" -e bash -c "cat '$FILE'; echo; echo '--- end of output ---'; sleep 600" &
XPID=$!
WID=""
for i in $(seq 1 15); do
  sleep 2
  WID=$(xdotool search --pid $XPID 2>/dev/null | head -1)
  [ -n "$WID" ] && break
done
if [ -z "$WID" ]; then echo "shot-$SLOT FAIL no window"; kill $XPID 2>/dev/null; exit 1; fi
sleep 3
import -window "$WID" "screenshots/shot-$SLOT.png"
echo "shot-$SLOT.png $?"
kill $XPID 2>/dev/null
wait $XPID 2>/dev/null
