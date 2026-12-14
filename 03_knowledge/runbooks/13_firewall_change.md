---
id: RB-13
title: City service blocked after a firewall rule change
keywords: firewall, access control list, ACL, rule set, deny rule, blocked port, TCP 443, HTTPS, refused sessions, clean-up, change log, rollback, service unavailable
faults: firewall_change
source: NIST SP 800-41 Rev. 1 Guidelines on Firewalls and Firewall Policy, sections 4 and 5.5; Independent Report, The Triple Zero Outage at Optus: 18 September 2025 (Schott, December 2025)
---
# City service blocked after a firewall rule change

A firewall, or an access list on a router, checks every session against its rules and refuses what the rules do not
allow. NIST SP 800-41 recommends deny by default, so one new deny rule, or one allow rule removed during a clean-up of
old rules, is enough to cut a service off while every link and server stays up. NIST asks that rule changes go
through formal configuration management, that a log is kept of every rule change, that rule sets are backed up, and
that rules are tested to confirm they work as expected. On 18 September 2025 a firewall upgrade at Optus stopped
most Triple Zero emergency calls in parts of Australia for about 14 hours. The checks after the change showed call
failures rising, and early alerts got only cursory attention (Schott review).

## Recognise it
- A service reports it is unavailable, while its links, its router and its servers are up and not loaded.
- Sessions to one port (often TCP 443, HTTPS) are refused at a firewall or router on the path, not lost or slow.
- A rule change on that device in the change log shortly before the first refusals.
- Other services behind the same device that use other ports keep working.

## Fix
1. Find the device that refuses the sessions, then read its change log. A rule change there just before the
   refusals is the prime suspect; an unrelated change close in time is not.
2. Put the rule set on that device back to its last known good version. Do not edit the service or its servers:
   they are not broken.
3. Read the traffic again and confirm the sessions are accepted and the service alarm clears.
4. Tell the team that made the change. Propose a test of the ports each critical service needs after every rule
   change, as NIST asks that rules are tested.

## In PulseNet
`get_overview` shows the service alarm `serviceUnavailable`. `get_traffic` on the service or its aggregation router
shows sessions refused by the firewall, and `get_change_log` shows the rule change on the router `AGG-…`. Undo it
with `update_config` on that router, setting `firewall_rule`, value `baseline` (needs approval). Do not change the
service itself: it is critical.
