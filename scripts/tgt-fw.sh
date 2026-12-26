#!/bin/bash
# tgt-fw.sh - open the target's host firewall for the lab segment and report what was there.
# Metasploitable 3 ships an iptables rule set that ends in "-A INPUT -j DROP" plus a few service
# exceptions; for a lab whose only purpose is to be attacked, the segment is opened completely.
set -u
echo "--- services that could re-apply rules"
service knockd stop 2>/dev/null; service ufw stop 2>/dev/null; ufw disable 2>/dev/null
service iptables-persistent stop 2>/dev/null; service netfilter-persistent stop 2>/dev/null
echo "--- rules before"
iptables -S 2>&1 | head -25
echo "--- flush"
while iptables -D INPUT -j DROP 2>/dev/null; do :; done
while iptables -D INPUT -i eth1 -j DROP 2>/dev/null; do :; done
iptables -F 2>&1; iptables -X 2>&1
iptables -t nat -F 2>/dev/null; iptables -t mangle -F 2>/dev/null
iptables -P INPUT ACCEPT; iptables -P OUTPUT ACCEPT; iptables -P FORWARD ACCEPT
iptables -I INPUT 1 -s 192.168.56.0/24 -j ACCEPT
iptables -I OUTPUT 1 -d 192.168.56.0/24 -j ACCEPT
iptables -I INPUT 1 -p icmp -j ACCEPT
echo "--- rules after"
iptables -S 2>&1 | head -25
echo "--- listening sockets"
ss -ltn 2>/dev/null | head -20
