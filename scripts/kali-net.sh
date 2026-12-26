#!/bin/bash
# Address the lab interface of the Kali attacker.
set -u
DEF=$(ip route show default 2>/dev/null | awk '/default/ {print $5}' | head -1)
IF=$(for i in $(ls /sys/class/net); do [ "$i" = lo ] && continue; [ "$i" = "$DEF" ] && continue; echo "$i"; done | head -1)
echo "default_iface=$DEF lab_iface=$IF"
ip addr flush dev "$IF" 2>/dev/null
ip addr add 192.168.56.10/24 dev "$IF"
ip link set "$IF" up
ip route replace 192.168.56.0/24 dev "$IF" src 192.168.56.10 2>/dev/null
ip -4 addr show "$IF"
echo "LAB_IF=$IF" > /tmp/lab_if
