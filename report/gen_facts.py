#!/usr/bin/env python3
"""Build facts.json for the report from one lab run directory."""
import json, os, re, sys
from collections import Counter

run = sys.argv[1]
out = os.path.join(run, 'out')

def rd(p):
    try:
        return open(os.path.join(run, p), errors='replace').read()
    except OSError:
        return ''

msf = rd('out/13-msf.txt')
alerts = rd('out/13-alerts.txt')
part4 = rd('out/16-part4-run.txt')
alerts4 = rd('out/16-alerts.txt')

# ---------------------------------------------------------------- part 2 modules
MODULES = [
    # name, module path, port, service, family, what the target is
    ('proftpd', 'exploit/unix/ftp/proftpd_modcopy_exec', '21', 'ProFTPD 1.3.5 mod_copy (CVE-2015-3306)', 'FTP service'),
    ('unreal', 'exploit/unix/irc/unreal_ircd_3281_backdoor', '6697/6667', 'UnrealIRCd 3.2.8.1 backdoor (CVE-2010-2075)', 'IRC daemon'),
    ('ssh_login', 'auxiliary/scanner/ssh/ssh_login', '22', 'SSH credential login (vagrant:vagrant)', 'remote access'),
    ('samba_pipename', 'exploit/linux/samba/is_known_pipename', '445', 'Samba is_known_pipename (CVE-2017-7494)', 'SMB service'),
    ('continuum', 'exploit/linux/http/apache_continuum_cmd_exec', '8080', 'Apache Continuum 1.4.2 command execution', 'Java web application'),
    ('drupal', 'exploit/unix/webapp/drupal_drupalgeddon2', '80', 'Drupal Drupalgeddon2 (CVE-2018-7600)', 'web application'),
    ('drupageddon', 'exploit/multi/http/drupal_drupageddon', '80', 'Drupal Drupageddon SQL injection (CVE-2014-3704)', 'web application'),
    ('phpmyadmin', 'exploit/multi/http/phpmyadmin_preg_replace', '80', 'phpMyAdmin 3.5.8 preg_replace (CVE-2013-3238)', 'web application'),
    ('phpcgi', 'exploit/multi/http/php_cgi_arg_injection', '80', 'PHP-CGI argument injection (CVE-2012-1823)', 'web application'),
    ('drb', 'exploit/linux/misc/drb_remote_codeexec', '9000', 'Ruby DRb remote code execution', 'Ruby service'),
]

sections = {}
cur = None
for ln in msf.splitlines():
    m = re.match(r'^=== 2\.(\S+) start ===', ln)
    if m:
        cur = m.group(1); sections[cur] = []
    elif cur is not None:
        if ln.startswith('=== all sessions'):
            cur = None
        else:
            sections[cur].append(ln)

def module_result(name):
    body = '\n'.join(sections.get(name, []))
    sess = re.findall(r'(\w[\w ]*?) session (\d+) opened \(([^)]*)\)', body)
    if sess:
        return True, sess[0][2]
    return False, ''

rows = []
working = []
for i, (name, mod, port, label, fam) in enumerate(MODULES, 1):
    ok, conn = module_result(name)
    if ok:
        res = 'session opened'
        working.append(name)
    elif name == 'proftpd':
        res = 'no session (payload copied but not executed by the web server)'
    elif name == 'samba_pipename':
        res = 'no session (no share accepted the payload)'
    elif name == 'phpmyadmin':
        res = 'no session (authentication rejected)'
    elif name == 'drupal':
        res = 'no session (target reported vulnerable)'
    elif name == 'phpcgi':
        res = 'no session (no PHP-CGI binary behind the web server)'
    elif name == 'drb':
        res = 'no session (service not present on this image)'
    else:
        res = 'no session'
    rows.append([str(i), mod, port, label, res])

# ---------------------------------------------------------------- alert counts
def sid_counts(text, datepat):
    return Counter(re.search(r'\[1:(\d+):', l).group(1) for l in text.splitlines() if datepat.match(l) and re.search(r'\[1:(\d+):', l))

snort_txt = alerts.split('--- suricata fast.log:')[0]
suri_txt = alerts.split('--- suricata fast.log:')[1].split('--- zeek logs')[0] if '--- suricata fast.log:' in alerts else ''
snort_sids = sid_counts(snort_txt, re.compile(r'^\d\d/\d\d-'))
suri_sids = sid_counts(suri_txt, re.compile(r'^\d\d/\d\d/'))
n_snort = sum(snort_sids.values()); n_suri = sum(suri_sids.values())

zeek_conn = ''
m = re.search(r'zeek conn rows:?\s*(\d+)', alerts)
if m: zeek_conn = m.group(1)

notice_lines = [l for l in alerts.split('--- zeek notice.log')[1].split('--- zeek http.log')[0].splitlines() if l.strip() and not l.startswith('#')] if '--- zeek notice.log' in alerts else []
notice_names = []
for l in notice_lines:
    m = re.search(r'(MS3LAB::\w+|CaptureLoss::\w+|Scan::\w+|Signatures::\w+)', l)
    if m:
        notice_names.append(m.group(1))

SIDNAME = {
    '2000002': 'SSH connection', '2000003': 'FTP control connection', '2000004': 'HTTP connection',
    '2000005': 'Tomcat connector 8080', '2000009': 'SMB connection', '2000014': 'Drupalgeddon2 parameter',
    '2000015': 'Drupal render callback', '2000016': 'PHP-CGI argument injection', '2000020': 'reverse shell port 4444',
    '2000021': 'C2 port 4445', '2000022': 'meterpreter C2 4446', '2000023': 'exfiltration port 9001',
    '2000024': 'exfiltration marker', '2000026': 'UnrealIRCd 6697', '2000028': 'UnrealIRCd 6667',
    '2000027': 'UnrealIRCd backdoor prefix', '2000025': 'repeated SSH attempts', '2000030': 'TCP SYN scan',
    '2000033': 'Nikto user agent',
}

def sid_summary(counter, n):
    parts = []
    for sid, c in counter.most_common():
        parts.append('%s x%d' % (SIDNAME.get(sid, 'sid ' + sid), c))
    return ', '.join(parts)

p2_totals = [
    ['Snort 2.9.20', 'fast alert file', '%d alerts (%s)' % (n_snort, sid_summary(snort_sids, n_snort))],
    ['Suricata 7.0.3', 'fast.log', '%d alerts (%s)' % (n_suri, sid_summary(suri_sids, n_suri))],
    ['Zeek 9.0.2', 'conn/http/ftp/irc/dce_rpc/files logs', '%d notices%s' % (len(notice_lines), (': ' + ', '.join(sorted(set(n for n in notice_names))) ) if notice_names else '')],
]

# ---------------------------------------------------------------- per exploit correlation
CORR = {
    'unreal': ['sid 2000026 (6697) and 2000027', 'sid 2000026', 'irc.log records the session'],
    'ssh_login': ['sid 2000002 and 2000025', 'sid 2000002', 'ssh.log records the login'],
    'continuum': ['sid 2000005 (8080) and 2000022 (4446)', 'sid 2000005 and 2000022', 'conn.log and the Shell_or_C2_Port notice'],
    'drupageddon': ['sid 2000004 (80)', 'sid 2000004', 'http.log records the POST and the payload fetch'],
    'drupal': ['sid 2000004, 2000014, 2000015', 'sid 2000004, 2000014', 'http.log'],
    'proftpd': ['sid 2000003 (21)', 'sid 2000003', 'ftp.log'],
    'samba_pipename': ['sid 2000009 (445)', 'sid 2000009', 'dce_rpc.log'],
    'phpmyadmin': ['sid 2000004 (80)', 'sid 2000004', 'http.log'],
    'phpcgi': ['sid 2000004 and 2000016', 'sid 2000004 and 2000016', 'http.log'],
    'drb': ['none', 'none', 'no connection to 9000'],
}
p2_corr = []
for name in working:
    c = CORR.get(name, ['-', '-', '-'])
    p2_corr.append([name, c[0], c[1], c[2], ''])

# ---------------------------------------------------------------- part 4
def p4(name):
    m = re.search(name, part4)
    return m.group(1) if m else ''

p4_exfil = p4(r'exfil bytes received on the attacker: (\d+)')
p4_beacon = p4(r'beacon bytes on the attacker: (\d+)')
p4_foothold = p4(r'foothold sessions: (\d+)')
m4 = re.search(r'--- snort alerts: (\d+) lines', alerts4)
p4_snort = int(m4.group(1)) if m4 else len([l for l in alerts4.splitlines() if re.match(r'^\d\d/\d\d-', l)])
p4_sids = sid_counts(alerts4, re.compile(r'^\d\d/\d\d-'))

facts = {
    'p2_rows': rows,
    'p2_totals': p2_totals,
    'p2_corr': p2_corr,
    'working': working,
    'n_snort': n_snort, 'n_suri': n_suri, 'n_notice': len(notice_lines),
    'p4_exfil': p4_exfil, 'p4_beacon': p4_beacon, 'p4_foothold': p4_foothold,
    'p4_snort': p4_snort, 'p4_sids': dict(p4_sids),
}
json.dump(facts, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'facts_raw.json'), 'w'), indent=1)
print(json.dumps(facts, indent=1)[:4000])
