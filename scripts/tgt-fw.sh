#!/bin/bash
# tgt-fw.sh - bring the target's vulnerable services up and open the host firewall for the lab segment.
set -u
echo "--- services that could re-apply rules"
service knockd stop 2>/dev/null; service ufw stop 2>/dev/null; ufw disable 2>/dev/null
service iptables-persistent stop 2>/dev/null; service netfilter-persistent stop 2>/dev/null
echo "--- rules before"
iptables -S 2>&1 | head -20
while iptables -D INPUT -j DROP 2>/dev/null; do :; done
iptables -F 2>&1; iptables -X 2>&1
iptables -t nat -F 2>/dev/null; iptables -t mangle -F 2>/dev/null
iptables -P INPUT ACCEPT; iptables -P OUTPUT ACCEPT; iptables -P FORWARD ACCEPT
iptables -I INPUT 1 -s 192.168.56.0/24 -j ACCEPT
iptables -I OUTPUT 1 -d 192.168.56.0/24 -j ACCEPT
iptables -I INPUT 1 -p icmp -j ACCEPT
echo "--- rules after"
iptables -S 2>&1 | head -10

echo "--- starting the vulnerable services"
for s in apache2 mysql smbd nmbd proftpd unrealircd continuum chatbot sinatra nodejs docker; do
  out=$(service "$s" start 2>&1 | tr '\n' ' ')
  case "$out" in
    *"unrecognized service"*|*"Unknown job"*) echo "$s: not installed";;
    *) echo "$s: $out";;
  esac
done
sleep 5
echo "--- listening sockets"
ss -ltn 2>/dev/null | head -30
echo "--- http probe from the target itself"
for u in http://127.0.0.1/ http://127.0.0.1/drupal/ http://127.0.0.1/phpmyadmin/ http://127.0.0.1:8080/continuum/; do
  printf "%-42s " "$u"; curl -s -m 6 -o /dev/null -w "%{http_code}\n" "$u" 2>/dev/null || echo "-"
done
