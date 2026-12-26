#!/bin/bash
# Part 1: nmap -sV -O against the target, captured on the attacker interface.
set -u
T=192.168.56.20
mkdir -p /home/kali/ms3/pcaps
IF=$(ip -o route get $T 2>/dev/null | sed -n 's/.* dev \([^ ]*\).*/\1/p' | head -1)
echo "capture interface: $IF"
tcpdump -i "$IF" -w /home/kali/ms3/pcaps/part1-nmap.pcap -U 'host '"$T" > /tmp/tcpdump-nmap.log 2>&1 &
TP=$!
sleep 4
echo "=== nmap -sV -O $T ==="
nmap -sV -O -Pn -T4 --min-rate 500 $T -oN /home/kali/ms3/pcaps/part1-nmap-scan.txt
echo "nmap_rc=$?"
sleep 6
kill -INT $TP 2>/dev/null; sleep 3
ls -l /home/kali/ms3/pcaps
capinfos /home/kali/ms3/pcaps/part1-nmap.pcap 2>/dev/null | head -14
