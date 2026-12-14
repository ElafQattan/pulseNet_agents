---
id: RB-20
title: Unauthorised login and configuration change on a router
keywords: unauthorized access, unauthorised login, brute force, password guessing, stolen credentials, valid accounts, SSH, management plane, failed logins, authentication failure, unrecorded change, change log, management access, ACL, security alarm
faults: unauthorized_access
source: NIST SP 800-61 Rev. 3 (April 2025); NSA Network Infrastructure Security Guidance (2022); MITRE ATT&CK T1110 Brute Force and T1078 Valid Accounts; ITU-T X.736 Security alarm reporting function
---
# Unauthorised login and configuration change on a router

Routers are managed over SSH. If the management service can be reached from outside, attackers try many passwords
(MITRE ATT&CK T1110, Brute Force) or log in with stolen ones (T1078, Valid Accounts, which names network devices among
its targets). MITRE's detection hint is a high volume of failed logins followed by a successful one. Once in, the
attacker can change the configuration, for example to keep the way in open, and that change has no change record.
ITU-T X.736 lists authentication failure and unauthorized access attempt among the causes of a security alarm. NSA
guidance asks that access lists let only administrator systems connect for remote management, and that devices wait
between login attempts to slow brute force down.

## Recognise it
- A security alarm on a router: many failed SSH logins from one outside address.
- In the device log, a successful login from that address, then a configuration change.
- No entry in the change log for that change.
- SSH sessions to the router from outside the management network.

## Respond (NIST SP 800-61 Rev. 3)
1. Analyse first: confirm the failed logins, the success, the change and the source address from logs and traffic.
2. Contain: restrict management access on that router again, so the outside address can no longer reach it.
3. Do not restart the router: it carries traffic and holds the evidence. Do not change other routers that show no
   sign of access.
4. Hand over to security with the evidence. Eradication follows containment: disable or reset the breached account,
   look for other changes, and find how the attacker got the password.

## In PulseNet
`AGG-…` raises `securityAlarm` (many failed SSH logins from one outside address). `search_logs` shows the successful
login and a configuration change made outside the change log; `get_change_log` has no record of it; `get_traffic` on
the router shows SSH sessions from outside. Fix with `update_config` on that router, setting `mgmt_access`, value
`restricted` (needs approval), and `open_ticket` for team `security`, priority `urgent`. Do not restart the router or
change other routers.
