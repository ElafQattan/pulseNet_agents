---
id: RB-16
title: Name resolution failure
keywords: DNS, name resolution, resolver, name server, lookup errors, unreachable services, redundancy, secondary server
faults: dns_failure
source: IETF RFC 2182 (BCP 16) Selection and Operation of Secondary DNS Servers; Facebook outage of 4 October 2021
---
# Name resolution failure

Applications reach each other by name, so they depend on the DNS servers that translate names into addresses. When
the resolver a service uses stops answering, the service fails even though every link and server behind it is up:
the address is never found. Outages caused this way are confusing because the network itself looks healthy
(INC-FACEBOOK-2021). RFC 2182 asks for several name servers in different places and on different networks, so that
one event cannot take them all down; services configured with only one resolver lose this protection.

## Recognise it
- Applications report lookup errors, while their paths are up and their links are not loaded.
- A resolver that stopped responding, or a process error on it.
- Services that have a second resolver keep working; services that depend on one resolver only fail.

## Fix
1. Confirm which resolver stopped and which services depend on it with no alternative.
2. Restart the resolver process. It is usually back within minutes; read it again to confirm it answers.
3. If it does not come back, send the team that owns it. Do not change the services that depend on it: they are not
   broken, and changing them adds risk.
4. Afterwards, recommend a second resolver for every service that has only one.

## In PulseNet
`get_asset` on the resolver (`answering`) and on the services (`problems`); `impact_of` shows who depends on it.
`restart_asset` on the resolver (needs approval). Ticket team `core` if it stays down.
