#!/bin/bash
# Address the lab interface of the Metasploitable 3 target (Ubuntu 14.04, ifupdown).
set -u
cat > /etc/network/interfaces <<'EOI'
auto lo
iface lo inet loopback

auto eth0
iface eth0 inet dhcp

auto eth1
iface eth1 inet static
    address 192.168.56.20
    netmask 255.255.255.0
    broadcast 192.168.56.255
EOI
rm -f /etc/udev/rules.d/70-persistent-net.rules 2>/dev/null
ifdown eth1 2>/dev/null
ip addr flush dev eth1 2>/dev/null
ifup eth1 2>/dev/null
ip addr show eth1 | egrep 'inet |state'
iptables -F 2>/dev/null; iptables -X 2>/dev/null
iptables -P INPUT ACCEPT 2>/dev/null; iptables -P FORWARD ACCEPT 2>/dev/null; iptables -P OUTPUT ACCEPT 2>/dev/null
echo "--- routes"
ip route
