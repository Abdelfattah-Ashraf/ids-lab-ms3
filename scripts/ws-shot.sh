#!/bin/bash
# ws-shot.sh <pcap> <display filter> <title> <out.png>
# Opens the capture in the Wireshark GUI on a private X display and grabs the window.
PCAP=$1; FILTER=$2; TITLE=$3; OUT=$4
export DISPLAY=:91
pkill -f "Xvfb :91" 2>/dev/null
Xvfb :91 -screen 0 1600x900x24 >/tmp/xvfb-ws.log 2>&1 &
sleep 4
rm -f "$OUT"
if command -v wireshark >/dev/null 2>&1; then
  wireshark -r "$PCAP" -Y "$FILTER" -o "gui.window_title:$TITLE" >/tmp/ws.log 2>&1 &
else
  # no GUI on this host: show the same dissection in a terminal with tshark
  echo "wireshark not installed, showing the tshark dissection" > /tmp/ws.log
  xterm -geometry 200x55 -fa Monospace -fs 8 -T "$TITLE" -e bash -c \
    "echo 'capture: $PCAP   filter: $FILTER'; echo; tshark -r '$PCAP' -Y '$FILTER' -V 2>/dev/null | head -120; echo; echo '--- end of dissection ---'; sleep 600" >/dev/null 2>&1 &
fi
WPID=$!
WID=""
for i in $(seq 1 20); do
  sleep 3
  WID=$(xdotool search --name "$TITLE" 2>/dev/null | head -1)
  [ -n "$WID" ] && break
done
[ -z "$WID" ] && WID=$(xdotool search --class wireshark 2>/dev/null | head -1)
if [ -z "$WID" ]; then echo "no wireshark window: $(tail -5 /tmp/ws.log)"; kill $WPID 2>/dev/null; exit 1; fi
sleep 6
import -window "$WID" "$OUT"
echo "ws shot $OUT rc=$?"
ls -l "$OUT" 2>/dev/null
kill $WPID 2>/dev/null; pkill -f "Xvfb :91" 2>/dev/null
