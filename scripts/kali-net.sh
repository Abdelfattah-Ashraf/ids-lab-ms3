#!/bin/bash
# Address the lab interface of the Kali attacker.
# NetworkManager owns the second NIC on Kali and will drop a manually added
# address as soon as its own DHCP attempt fails, so the interface is detached
# from NetworkManager first and a small watchdog keeps the address in place.
set -u
DEF=$(ip route show default 2>/dev/null | awk '/default/ {print $5}' | head -1)
IF=$(for i in $(ls /sys/class/net); do [ "$i" = lo ] && continue; [ "$i" = "$DEF" ] && continue; echo "$i"; done | head -1)
echo "default_iface=$DEF lab_iface=$IF"

echo "--- NetworkManager state before"
nmcli -t -f DEVICE,STATE,CONNECTION device status 2>/dev/null | grep -E "^$IF:" || echo "nmcli: no entry for $IF"

mkdir -p /etc/NetworkManager/conf.d
printf '[keyfile]\nunmanaged-devices=interface-name:%s\n' "$IF" > /etc/NetworkManager/conf.d/99-lab-unmanaged.conf
nmcli device set "$IF" managed no 2>/dev/null || true
nmcli general reload conf 2>/dev/null || systemctl reload NetworkManager 2>/dev/null || true
systemctl stop "NetworkManager-wait-online.service" 2>/dev/null || true
sleep 2

ip addr flush dev "$IF" 2>/dev/null
ip addr add 192.168.56.10/24 dev "$IF"
ip link set "$IF" up
ip route replace 192.168.56.0/24 dev "$IF" src 192.168.56.10 2>/dev/null
echo "LAB_IF=$IF" > /tmp/lab_if

# keep the address and route in place for the whole run
pkill -f 'lab-net-watch' 2>/dev/null
nohup bash -c "while :; do ip -4 addr show dev $IF 2>/dev/null | grep -q 192.168.56.10 || ip addr add 192.168.56.10/24 dev $IF 2>/dev/null; ip route show 192.168.56.0/24 2>/dev/null | grep -q $IF || ip route replace 192.168.56.0/24 dev $IF src 192.168.56.10 2>/dev/null; sleep 5; done" >/dev/null 2>&1 &
echo "lab-net-watch pid=$!"

sleep 20
echo "--- 20 seconds later"
ip -4 addr show "$IF"
ip route show 192.168.56.0/24
nmcli -t -f DEVICE,STATE device status 2>/dev/null | grep -E "^$IF:" || true
