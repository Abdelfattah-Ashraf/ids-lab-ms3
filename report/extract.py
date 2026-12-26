#!/usr/bin/env python3
"""Print a compact, factual summary of one lab run directory."""
import os, re, sys, glob

run = sys.argv[1]
def rd(p):
    try:
        return open(os.path.join(run, p), errors='replace').read()
    except OSError:
        return ''

print('== screenshots')
for f in sorted(os.listdir(os.path.join(run, 'screenshots'))):
    print('  ', f)

print('== nmap (10-nmap.txt)')
nmap = rd('out/10-nmap.txt')
for ln in nmap.splitlines():
    if re.match(r'^\d+/tcp\s+open', ln) or 'OS details' in ln or 'Aggressive OS' in ln or 'Running:' in ln:
        print('  ', ln.strip())

print('== part 2 modules (13-msf.txt)')
msf = rd('out/13-msf.txt')
cur = None
for ln in msf.splitlines():
    m = re.match(r'^=== 2\.(\S+) start ===', ln)
    if m:
        cur = m.group(1); print('  --', cur); continue
    if cur and re.search(r'session \d+ opened|Exploit completed|Exploit failed|The value specified|no-access|no-target|Failure executing|Success: |vulnerable|Authentication failed|No suitable share', ln):
        print('     ', ln.strip()[:180])

print('== part 2 alerts (13-alerts.txt)')
al = rd('out/13-alerts.txt')
for ln in al.splitlines():
    if ln.startswith('---') or re.match(r'^\d\d/\d\d', ln):
        pass
    if ln.startswith('---'):
        print('  ', ln.strip())
snort_lines = [l for l in al.split('--- suricata')[0].splitlines() if re.match(r'^\d\d/\d\d-', l)]
suri_part = al.split('--- suricata fast.log:')[1].split('--- zeek logs')[0] if '--- suricata fast.log:' in al else ''
suri_lines = [l for l in suri_part.splitlines() if re.match(r'^\d\d/\d\d/', l)]
print('   snort alert lines:', len(snort_lines), ' suricata alert lines:', len(suri_lines))
from collections import Counter
print('   snort sids:', Counter(re.search(r'\[1:(\d+):', l).group(1) for l in snort_lines if re.search(r'\[1:(\d+):', l)).most_common())
print('   suricata sids:', Counter(re.search(r'\[1:(\d+):', l).group(1) for l in suri_lines if re.search(r'\[1:(\d+):', l)).most_common())

print('== part 3 (15-*)')
for f in ['15-snort.txt', '15-suricata.txt', '15-zeek.txt', '15-capinfos.txt']:
    t = rd('out/' + f)
    print('  --', f, len(t), 'bytes')
    for ln in t.splitlines()[:6]:
        print('     ', ln.strip()[:160])

print('== part 4 (16-part4-run.txt)')
p4 = rd('out/16-part4-run.txt')
for ln in p4.splitlines():
    if re.search(r'open ports found|nikto findings|foothold sessions|beacon|exfil|uid=|session \d+ opened|ms3lab-exfil|=== 4\.', ln):
        print('  ', ln.strip()[:180])
al4 = rd('out/16-alerts.txt')
s4 = [l for l in al4.splitlines() if re.match(r'^\d\d/\d\d-', l)]
print('   part4 snort alert lines:', len(s4))
print('   part4 sids:', Counter(re.search(r'\[1:(\d+):', l).group(1) for l in s4 if re.search(r'\[1:(\d+):', l)).most_common())
