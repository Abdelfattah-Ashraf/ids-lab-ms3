#!/bin/bash
# Address the lab interface of the Kali attacker.
# NetworkManager owns the second NIC on Kali and drops a manually added address
# as soon as its own DHCP attempt fails, so the interface is detached from
# NetworkManager first and a watchdog keeps the address in place for the run.
set -u
DEF=$(ip route show default 2>/dev/null | awk '/default/ {print $5}' | head -1)
if [ -d /sys/class/net/eth1 ]; then
  IF=eth1
else
  IF=$(for i in $(ls /sys/class/net); do [ "$i" = lo ] && continue; [ "$i" = "$DEF" ] && continue; echo "$i"; done | head -1)
fi
echo "default_iface=$DEF lab_iface=$IF"
if [ -z "$IF" ] || [ "$IF" = "$DEF" ]; then
  echo "REFUSING: the lab interface would be the NAT interface"; exit 1
fi

echo "--- NetworkManager state before"
timeout 20 nmcli -t -f DEVICE,STATE,CONNECTION device status 2>/dev/null | grep -E "^$IF:" || echo "nmcli: no entry for $IF"

mkdir -p /etc/NetworkManager/conf.d
printf '[keyfile]\nunmanaged-devices=interface-name:%s\n' "$IF" > /etc/NetworkManager/conf.d/99-lab-unmanaged.conf
timeout 20 nmcli device set "$IF" managed no 2>/dev/null || true
timeout 25 nmcli general reload conf 2>/dev/null || timeout 20 systemctl reload NetworkManager 2>/dev/null || true
echo "--- NetworkManager state after"
timeout 20 nmcli -t -f DEVICE,STATE device status 2>/dev/null | grep -E "^$IF:" || true

ip addr flush dev "$IF" 2>/dev/null
ip addr add 192.168.56.10/24 dev "$IF"
ip link set "$IF" up
ip route replace 192.168.56.0/24 dev "$IF" src 192.168.56.10 2>/dev/null
echo "LAB_IF=$IF" > /tmp/lab_if

pkill -f 'lab-net-watch' 2>/dev/null
setsid bash -c "while :; do ip -4 addr show dev $IF 2>/dev/null | grep -q 192.168.56.10 || ip addr add 192.168.56.10/24 dev $IF 2>/dev/null; ip route show 192.168.56.0/24 2>/dev/null | grep -q $IF || ip route replace 192.168.56.0/24 dev $IF src 192.168.56.10 2>/dev/null; sleep 5; done" >/dev/null 2>&1 </dev/null &
echo "lab-net-watch started"

sleep 15
echo "--- 15 seconds later"
ip -4 addr show "$IF"
ip route show 192.168.56.0/24
echo "--- nat interface still addressed: $(ip -4 addr show dev "${DEF:-eth0}" 2>/dev/null | awk '/inet /{print $2}')"
