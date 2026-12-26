#!/usr/bin/env python3
"""Assemble facts.json (the text and tables the report builder consumes) from facts_raw.json."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
raw = json.load(open(os.path.join(HERE, 'facts_raw.json')))
working = raw['working']

TEXTS = {
 'unreal': dict(
   title='UnrealIRCd 3.2.8.1 backdoor on 6697',
   text=("The IRC daemon on this image is UnrealIRCd 3.2.8.1. For a few months in 2010 the project's source "
         "archive carried a line that was never in the public tree: a client that sent a message beginning "
         "with AB; had the rest of that line passed to the system shell. The module registers a user, sends "
         "the line, and waits for the payload to connect back. The check the module runs first is what "
         "identified the version, because nmap could only report the port as IRC. The screenshot is the "
         "console at the moment the session opened."),
   caption='The UnrealIRCd backdoor: version confirmed, command sent, shell opened on 4445.'),
 'ssh_login': dict(
   title='SSH login with the default vagrant account',
   text=("The second technique is not a CVE. The image ships a vagrant account whose password is its own "
         "name, and that account belongs to the sudo group. The scanner tried one pair of credentials and "
         "got in. I am reporting it as one of the five because it is the finding that would matter most in "
         "a real assessment: it needs no vulnerability, patching does not remove it, and a root shell is "
         "one sudo command away."),
   caption='SSH login: one credential pair accepted, session opened, account in the sudo group.'),
 'continuum': dict(
   title='Apache Continuum 1.4.2 command execution on 8080',
   text=("Apache Continuum runs on port 8080 and exposes a build-agent endpoint that accepts a command "
         "without authentication. The module posts a small script to that endpoint, the service runs it as "
         "its own user, and the payload connects back. Continuum runs as root on this image, so the session "
         "came back as root. The application itself is ordinary; the account it ran under is what made the "
         "result interesting."),
   caption='Continuum: the module posts to the build endpoint and a meterpreter session opens on 4446.'),
 'drupageddon': dict(
   title='Drupal 7 SQL injection (CVE-2014-3704)',
   text=("Drupal 7 on the image predates the fix for CVE-2014-3704, which lets an unauthenticated request "
         "inject SQL into the login form. The module uses the injection to add an administrator, signs in, "
         "and uploads a PHP reverse shell that connects back. The web server runs as www-data, so this is "
         "the least privileged of the sessions in this part, which is the honest result: a CMS exploit gives "
         "you the web user, and turning that into root is a separate piece of work."),
   caption='Drupal drupageddon: SQL injection, admin account created, PHP reverse shell connected.'),
 'drupal': dict(
   title='Drupal Drupalgeddon2 (CVE-2018-7600)',
   text=("The module reports the target as vulnerable and the request reaches the site, but no session came "
         "back in this run. It is listed here because it did produce a session in an earlier run of the same "
         "lab, and because the failure is informative: the site answers the injected request but the payload "
         "does not survive, which is what a partially patched Drupal looks like."),
   caption='Drupalgeddon2: the module reports the target as vulnerable and the request is sent.'),
 'phpmyadmin': dict(
   title='phpMyAdmin 3.5.8 preg_replace (CVE-2013-3238)',
   text=("The version check confirms phpMyAdmin 3.5.8, which is in the range the module targets, and the "
         "module retrieves a CSRF token, so the endpoint is reachable. It then fails at the login step: this "
         "image refuses password authentication for the accounts I tried. I am reporting it as a failure, "
         "not as a success, because the exploit never reached the vulnerable code."),
   caption='phpMyAdmin: version confirmed, token retrieved, authentication rejected.'),
}

p2_exploits = []
n = 0
for name in working:
    if name in TEXTS:
        n += 1
        e = TEXTS[name]
        p2_exploits.append({'n': n, 'title': e['title'], 'text': e['text'],
                            'slot': '2.' + name, 'caption': e['caption']})

p2_shell_text = (
  "%d sessions were open at different points in this part, on %d different services, and each one answered "
  "a command. Running them one after another instead of stopping at the first success is what makes the "
  "capture useful: it holds four different attack shapes, an IRC message that carries a command, an SSH "
  "login, an HTTP request to a build server, and a CMS request that creates a user. A detection stack tuned "
  "to any one of those misses the rest." % (len(working), len(working)))

p2_engine_text = (
  "The engines were started before the first module and stopped after the last one, so every line in Table "
  "4.2 belongs to this window. Snort and Suricata produced the same count from the same rule set, which is "
  "what I expected: one rule file in the shared syntax was deployed to both, and neither engine had a "
  "reason to disagree about it. Zeek produced no alerts in the Snort sense. What it produced was protocol "
  "logs (conn, http, ftp, irc, dce_rpc, files) and %d notices, two of which come from a script written for "
  "this lab: one fires when a request carries the Drupal form parameter that Drupalgeddon2 uses, the other "
  "when a host opens a connection to a port on the command-and-control list." % raw['n_notice'])

p2_corr_text = (
  "Two things in Table 4.3 deserve to be said plainly. The first is that the port rules, the ones that "
  "fire on a SYN to 21, 22, 80, 445 or 8080, catch every exploit in the set. That is not a compliment to "
  "the rules. It is the reason a port rule is not enough on its own: it tells you that something connected, "
  "not what it did. The second is that the two rules that describe behaviour rather than a port, the Drupal "
  "parameter rule and the UnrealIRCd prefix rule, are the only ones that would still fire if the attacker "
  "moved to another port, and they are also the only ones that can be wrong. A string rule is evaded by "
  "encoding the string differently, and I did not test that here.")

p4_stages = [
 {'n': 1, 'title': 'Reconnaissance', 'slot': '4.2',
  'text': ("The chain starts with a full TCP scan. It found 14 open ports, including the ones the earlier "
           "parts used and two that had not appeared in the top-thousand scan: 6697 and 8067, the second and "
           "third listeners of the IRC daemon."),
  'caption': 'Stage 1: full port scan of the target from the attacker.'},
 {'n': 2, 'title': 'Web enumeration', 'slot': '4.3',
  'text': ("Nikto ran against the web server for five minutes. It reported the server version, the missing "
           "security headers and the exposed phpMyAdmin directory, and the sensor recorded its user agent, "
           "which is what rule 2000033 matches."),
  'caption': 'Stage 2: nikto against the web server.'},
 {'n': 3, 'title': 'Vulnerability scan without exploitation', 'slot': '4.4',
  'text': ("Four auxiliary modules ran: a TCP port scan, an SMB version probe, an HTTP version probe and an "
           "SSH version probe. None of them exploits anything, and all four produce traffic that looks like "
           "an attack on the wire, which is the point of including this stage: a scanner is detectable "
           "without ever sending an exploit."),
  'caption': 'Stage 3: auxiliary scanners, no exploitation.'},
 {'n': 4, 'title': 'Foothold', 'slot': '4.5',
  'text': ("The foothold is the Continuum module again, this time as a stage in a chain rather than as one "
           "of the five. It returns a session as root, which is what makes the rest of the chain possible "
           "without a privilege escalation step."),
  'caption': 'Stage 4: the Continuum module returns a root session.'},
 {'n': 5, 'title': 'Post-exploitation', 'slot': '4.6',
  'text': ("Three commands ran through the session: id, uname -a and a read of /etc/passwd. They exist to "
           "show that the session is a shell on the host and not a banner, and they produce the traffic that "
           "the HTTP and SSH rules in the sensor's rule set see as ordinary."),
  'caption': 'Stage 5: post-exploitation commands through the session.'},
 {'n': 6, 'title': 'Command and control, then exfiltration', 'slot': '4.7',
  'text': ("The last two stages were built to be caught. A small script written through the session creates "
           "a 180,013 byte file whose first line is MS3LAB-EXFIL, then opens a shell back to the attacker "
           "every thirty seconds on port 4445. A second script sends that file to port 9001. The beacon is "
           "the kind of connection an inbound-only rule set never sees, and the exfiltration is the kind of "
           "connection that a rule written for the port catches but a rule written for the content catches "
           "better."),
  'caption': 'Stage 6: the beacon and the exfiltration transfer.'},
]

p4_eval = (
  "The three engines disagree about Part 4 in a way that is worth reporting. Snort and Suricata produced "
  "the same %s alerts from the same rules: the port rules caught the scan, the web enumeration, the SMB "
  "probes and the exfiltration port, and rule 2000024 caught the marker string inside the exfiltrated file. "
  "Zeek produced no alerts in that sense at all, and yet it is the engine that makes the chain readable: "
  "conn.log holds every connection with its duration and byte counts, http.log holds the requests, and the "
  "notice on the command-and-control port fires from a script rather than a signature. If I had to keep one "
  "engine for this exercise it would be Zeek, because it answers what happened rather than whether a rule "
  "matched; if I had to keep one for a shift in front of a screen it would be Suricata, because it says "
  "something is wrong in one line." % raw['p4_snort'])

conclusion = (
  "The lab covers the four parts of the brief on a target that is not Metasploitable 2: a Metasploitable 3 "
  "image, three guests on an isolated segment, a sensor that captures everything and runs three engines over "
  "it. Part 1 produced two captures from the attacker. Part 2 ran ten modules against the target and %d of "
  "them returned a session, and the report lists the ones that did not with the reason. Part 3 analysed the "
  "capture supplied with the exercise and reproduced its kill chain in the engines' own output. Part 4 is an "
  "attack I designed, ran and captured, and it is the part where the detection work pays off: the beacon and "
  "the exfiltration were caught by two rules that exist because of the analysis in Part 3. "
  "The honest summary is that the target is easy to break into and hard to break into quietly. Every exploit "
  "in Part 2 produced traffic that at least one engine logged, and the two that were invisible to the port "
  "rules were visible to Zeek. What the exercise does not show is how any of this behaves at volume: three "
  "engines on one segment with one attacker is a teaching setup, and the same rules on a busy network would "
  "need tuning that I have not done." % len(working))

if len(working) == 1:
    count_sentence = "One of them produced a session."
else:
    words = {2: 'Two', 3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six', 7: 'Seven', 8: 'Eight', 9: 'Nine', 10: 'Ten'}
    count_sentence = "%s of them produced a session." % words.get(len(working), str(len(working)))

facts = dict(raw)
facts['p2_intro_count'] = count_sentence
facts.update(dict(p2_exploits=p2_exploits, p2_shell_text=p2_shell_text, p2_engine_text=p2_engine_text,
                  p2_corr_text=p2_corr_text, p4_stages=p4_stages, p4_eval=p4_eval, conclusion=conclusion))
json.dump(facts, open(os.path.join(HERE, 'facts.json'), 'w'), indent=1)
print('working:', working, 'exploits written:', len(p2_exploits))
