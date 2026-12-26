#!/bin/bash
# sensor-ids.sh - install, configure, self-test and run Snort 2.9, Suricata 7 and Zeek on the monitoring host.
# usage: sensor-ids.sh setup | configs | selftest <pcap> | start <dir> | stop <dir> | promisc | p3conf
set -u
export DEBIAN_FRONTEND=noninteractive
LABNET=192.168.56.0/24
SENSOR=192.168.56.30
RULEDIR=/etc/snort/rules

iface(){
  for i in $(ls /sys/class/net); do
    case "$i" in lo) continue;; esac
    ip -o -4 addr show dev "$i" 2>/dev/null | grep -q "$SENSOR" && { echo "$i"; return; }
  done
  for i in enp0s8 eth1 eth0; do [ -e "/sys/class/net/$i" ] && { echo "$i"; return; }; done
  echo eth0
}

write_confs(){
  mkdir -p /etc/snort/rules /etc/suricata/rules /var/log/snort /var/log/suricata
  cat > /etc/snort/snort.conf <<'CONF'
# Snort 2.9 configuration for the ms3lab segment (192.168.56.0/24).
var HOME_NET 192.168.56.0/24
var EXTERNAL_NET any
var RULE_PATH rules

config checksum_mode: none
config detection: search-method ac-split
config event_queue: max_queue 8 log 3

include $RULE_PATH/ms3lab-local.rules
include $RULE_PATH/ms3lab-scan.rules
CONF
  chmod 644 /etc/snort/snort.conf

  cat > /etc/suricata/suricata.yaml <<'YAML'
%YAML 1.1
---
default-log-dir: /var/log/suricata
vars:
  address-groups:
    HOME_NET: "[192.168.56.0/24]"
    EXTERNAL_NET: "!$HOME_NET"
  port-groups:
    HTTP_PORTS: "80"
    SHELLCODE_PORTS: "!80"
default-rule-path: /etc/suricata/rules
rule-files:
  - ms3lab.rules
outputs:
  - fast:
      enabled: yes
      filename: fast.log
  - eve-log:
      enabled: yes
      filetype: regular
      filename: eve.json
      types:
        - alert
        - http
        - dns
        - tls
        - files
        - ftp
        - ssh
        - flow
YAML
  chmod 644 /etc/suricata/suricata.yaml
}

setup(){
  echo "### sensor interface: $(iface)"
  apt-get update -qq 2>&1 | tail -2
  for p in snort suricata tshark; do
    apt-get install -y --reinstall "$p" > /tmp/apt-$p.log 2>&1; echo "install $p rc=$?"
  done
  echo "### zeek"
  for rel in xUbuntu_24.04 xUbuntu_22.04; do
    curl -fsSL "https://download.opensuse.org/repositories/security:/zeek/$rel/Release.key" 2>/dev/null \
      | gpg --dearmor > /usr/share/keyrings/zeek.gpg 2>/dev/null
    echo "deb [signed-by=/usr/share/keyrings/zeek.gpg] http://download.opensuse.org/repositories/security:/zeek/$rel/ /" \
      > /etc/apt/sources.list.d/zeek.list
    apt-get update -qq 2>/dev/null
    if apt-get install -y zeek-core zeekctl > /tmp/zeek.log 2>&1; then echo "zeek-core installed from $rel"; break; fi
    apt-get -f install -y > /tmp/zeek-fix.log 2>&1; apt-get install -y zeek-core zeekctl > /tmp/zeek2.log 2>&1 && { echo "zeek-core installed from $rel after fix-broken"; break; }
    echo "zeek from $rel failed: $(tail -2 /tmp/zeek.log | tr '\n' ' ')"
  done
  ls -l /opt/zeek/bin/zeek 2>/dev/null || echo "ZEEK MISSING"
  write_confs
  echo "### versions"
  snort -V 2>&1 | grep -i 'version' | head -1
  suricata -V 2>&1 | head -1
  /opt/zeek/bin/zeek --version 2>&1 | head -1
}

configs(){
  write_confs
  echo "### snort validate"
  snort -T -c /etc/snort/snort.conf 2>&1 | grep -E 'successfully validated|ERROR|Fatal' | tail -3
  echo "### suricata validate"
  suricata -T -c /etc/suricata/suricata.yaml -S /etc/suricata/rules/ms3lab.rules 2>&1 | tail -2
  echo "### zeek script check"
  /opt/zeek/bin/zeek -a /opt/zeek/share/zeek/site/ms3lab.zeek 2>&1 | head -5; echo "zeek_check_rc=$?"
}

p3conf(){
  # offline configuration: the provided capture uses 192.168.5.0/24 and 192.168.6.0/24, not our lab net
  sed 's|^var HOME_NET.*|var HOME_NET any|' /etc/snort/snort.conf > /etc/snort/snort-p3.conf
  sed 's|HOME_NET: "\[[^]]*\]"|HOME_NET: "any"|; s|EXTERNAL_NET: "!$HOME_NET"|EXTERNAL_NET: "any"|' \
      /etc/suricata/suricata.yaml > /etc/suricata/suricata-p3.yaml
  echo "p3 configs written"
  grep -n 'HOME_NET' /etc/snort/snort-p3.conf | head -2
  grep -n 'HOME_NET' /etc/suricata/suricata-p3.yaml | head -2
}

promisc(){
  IF=$(iface); ip link set dev "$IF" promisc on; ip link show "$IF" | head -2
}

selftest(){
  PCAP=${1:-}
  D=/tmp/selftest; rm -rf "$D"; mkdir -p "$D"
  IF=$(iface)
  ip link set dev "$IF" promisc on 2>/dev/null
  timeout 12 tcpdump -i "$IF" -w "$D/st.pcap" icmp > "$D/tcpdump.out" 2>&1 &
  sleep 2
  ping -c 3 -W 1 192.168.56.20 > "$D/ping.out" 2>&1
  sleep 3; wait 2>/dev/null
  WIDE=0
  if [ ! -s "$D/st.pcap" ] || ! grep -q ' 0% packet loss' "$D/ping.out"; then
    echo "live capture unusable, using the stored capture with HOME_NET any"
    [ -n "$PCAP" ] && [ -s "$PCAP" ] && cp "$PCAP" "$D/st.pcap" && WIDE=1
  fi
  CONF=/etc/snort/snort.conf; SURCONF=/etc/suricata/suricata.yaml
  if [ "$WIDE" = 1 ]; then
    sed 's|^var HOME_NET.*|var HOME_NET any|' /etc/snort/snort.conf > "$D/snort-test.conf"; CONF="$D/snort-test.conf"
    sed 's|HOME_NET: "\[[^]]*\]"|HOME_NET: "any"|' /etc/suricata/suricata.yaml > "$D/suricata-test.yaml"; SURCONF="$D/suricata-test.yaml"
  fi
  mkdir -p "$D/snort" "$D/suri" "$D/zeek"; chmod 777 "$D/zeek"
  snort -c "$CONF" -r "$D/st.pcap" -A fast -k none -q -l "$D/snort" > "$D/snort.out" 2>&1; echo "snort rc=$?"
  suricata -r "$D/st.pcap" -c "$SURCONF" -S /etc/suricata/rules/ms3lab.rules -l "$D/suri" -k none > "$D/suri.out" 2>&1; echo "suricata rc=$?"
  ( cd "$D/zeek" && /opt/zeek/bin/zeek -C -r "$D/st.pcap" local > "$D/zeek.out" 2>&1 ); echo "zeek rc=$?"
  echo "--- snort said:"; head -4 "$D/snort.out" 2>/dev/null
  echo "--- suricata said:"; head -4 "$D/suri.out" 2>/dev/null
  S=$(wc -l < "$D/snort/alert" 2>/dev/null || echo 0)
  U=$(wc -l < "$D/suri/fast.log" 2>/dev/null || echo 0)
  Z=$(grep -vc '^#' "$D/zeek/conn.log" 2>/dev/null || echo 0)
  echo "selftest lines: snort=$S suricata=$U zeek_conn=$Z"
  R1=FAIL; R2=FAIL; R3=FAIL
  [ "${S:-0}" -ge 1 ] && R1=PASS
  [ "${U:-0}" -ge 1 ] && R2=PASS
  [ "${Z:-0}" -ge 1 ] && R3=PASS
  echo "SELFTEST snort=$R1 suricata=$R2 zeek=$R3"
}

start(){
  D=${1:-/tmp/ids}
  IF=$(iface)
  mkdir -p "$D"; rm -f "$D/alert" "$D/fast.log" "$D"/*.log
  ip link set dev "$IF" promisc on 2>/dev/null
  chmod 777 "$D"
  setsid bash -c "exec snort -c /etc/snort/snort.conf -i $IF -A fast -q -l $D" > "$D/snort-run.log" 2>&1 &
  setsid bash -c "exec suricata -c /etc/suricata/suricata.yaml -i $IF -l $D" > "$D/suricata-run.log" 2>&1 &
  setsid bash -c "cd $D && exec /opt/zeek/bin/zeek -i $IF local" > "$D/zeek-run.log" 2>&1 &
  sleep 25
  echo "--- what the engine paths look like"
  ls -l /usr/sbin/snort /usr/sbin/suricata /opt/zeek/bin/zeek 2>&1 | head -6
  command -v snort suricata 2>&1 | head -4
  echo "--- processes"
  ps -eo pid,comm,args 2>/dev/null | grep -E 'snort|suricata|zeek' | grep -v grep | head -6
  echo "--- files in $D"
  ls -l "$D" | head -14
  echo "--- memory"
  free -m | head -2
  for e in snort suricata zeek; do
    echo "--- $e log:"
    head -12 "$D/$e-run.log" 2>/dev/null
  done
  echo "--- kernel messages"
  dmesg 2>/dev/null | tail -4
}

stop(){
  D=${1:-/tmp/ids}
  pkill -INT -f 'snort -c /etc/snort/snort.conf' 2>/dev/null
  pkill -INT -f 'suricata -c /etc/suricata/suricata.yaml' 2>/dev/null
  pkill -INT -f 'zeek -i' 2>/dev/null
  sleep 6
  echo "--- snort alerts: $(wc -l < "$D/alert" 2>/dev/null || echo 0) lines"
  tail -40 "$D/alert" 2>/dev/null
  echo "--- suricata fast.log: $(wc -l < "$D/fast.log" 2>/dev/null || echo 0) lines"
  tail -40 "$D/fast.log" 2>/dev/null
  echo "--- zeek logs"
  ls "$D"/*.log 2>/dev/null | head
  echo "--- zeek notice.log"
  grep -v '^#' "$D/notice.log" 2>/dev/null | head -20
  echo "--- zeek http.log (first rows)"
  grep -v '^#' "$D/http.log" 2>/dev/null | head -10
}

case "${1:-}" in
  setup|configs|p3conf|promisc) "$1";;
  selftest) selftest "${2:-}";;
  start|stop) "$1" "${2:-/tmp/ids}";;
  *) echo "usage: sensor-ids.sh setup|configs|p3conf|promisc|selftest <pcap>|start <dir>|stop <dir>";;
esac
