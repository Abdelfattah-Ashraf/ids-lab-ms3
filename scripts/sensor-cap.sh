#!/bin/bash
# sensor-cap.sh start|stop <file>
set -u
CMD=$1; F=${2:-/tmp/cap.pcap}
IF=""
for i in $(ls /sys/class/net); do
  [ "$i" = lo ] && continue
  ip -o -4 addr show dev "$i" 2>/dev/null | grep -q '192\.168\.56\.30' && { IF=$i; break; }
done
[ -z "$IF" ] && IF=$(ls /sys/class/net | egrep -v '^(lo|docker.*)$' | head -1)
case "$CMD" in
  start)
    pkill -f "tcpdump -i $IF" 2>/dev/null; sleep 1; rm -f "$F"
    nohup tcpdump -i "$IF" -w "$F" -U -s 0 -n > /tmp/cap.log 2>&1 &
    sleep 3
    echo "capture started on $IF -> $F"; pgrep -af tcpdump | head -2;;
  stop)
    pkill -INT -f "tcpdump -i $IF" 2>/dev/null; sleep 4
    echo "capture stopped"; ls -l "$F" 2>/dev/null;;
  *) echo "usage: sensor-cap.sh start|stop <file>";;
esac
