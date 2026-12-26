#!/bin/bash
# zeek-txt.sh <log dir> <out file> - flatten the Zeek logs into one readable file.
D=$1; OUT=$2
: > "$OUT"
for f in conn.log http.log notice.log files.log ftp.log ssh.log weird.log dns.log; do
  [ -f "$D/$f" ] || continue
  echo "===== $f" >> "$OUT"
  grep -v '^#' "$D/$f" | head -60 >> "$OUT"
  echo >> "$OUT"
done
wc -l "$OUT"
