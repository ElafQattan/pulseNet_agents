---
id: RB-19
title: DDoS flood against a city service
keywords: DDoS, denial of service, volumetric attack, flood, UDP flood, SYN flood, reflection, amplification, DNS, NTP, botnet, Mirai, scrubbing, blackhole, RTBH, FlowSpec, internet gateway, link saturation
faults: ddos_attack
source: CISA, FBI and MS-ISAC, Understanding and Responding to Distributed Denial-of-Service Attacks (March 2024); NIST SP 800-189 (2019); IETF RFC 7999 BLACKHOLE Community; IETF RFC 8955 Dissemination of Flow Specification Rules; Antonakakis et al., Understanding the Mirai Botnet, USENIX Security 2017; CIC-DDoS2019 dataset
---
# DDoS flood against a city service

A distributed denial-of-service (DDoS) attack sends more traffic at a target than it, or the links in front of it,
can carry. The CISA guide groups attacks as volumetric, protocol and application-layer. Common forms, all labelled in
the CIC-DDoS2019 dataset, are UDP floods, SYN floods to an open TCP port, and reflection: the attacker sends requests
with the victim's address to public servers such as DNS or NTP, whose larger answers all go to the victim (MITRE
ATT&CK T1498.002). Botnets of hacked IoT devices make this cheap. On 21 October 2016 the Mirai botnet hit the DNS
provider Dyn, mostly with SYN floods on port 53, and broke name resolution for many large sites.

## Recognise it
- The target service raises a DDoS or packet-loss alarm, and links on the way to it, above all from the internet
  gateway, run far above normal.
- Many outside sources send to one service address with one pattern: UDP from source port 53 (DNS) or 123 (NTP),
  or many SYN to one port such as 443 without finished sessions.
- Devices inside are slow because of the flood. They are not its cause.

## Respond
1. Confirm with flow data at the gateway: the address hit, the protocol and ports, how many sources.
2. Filter at the edge where the flood enters, not inside. Options: divert to a scrubbing service that drops the
   attack and passes the rest; a FlowSpec rule that drops or rate-limits the matching flows (RFC 8955); or a
   blackhole of the victim address (RFC 7999), which also makes it unreachable for real users. NIST SP 800-189
   recommends RTBH and FlowSpec for DDoS mitigation.
3. Do not quarantine, restart or reconfigure the services and devices inside: they are the victims.
4. Keep the evidence (times, target, source addresses, protocols, rates) and hand it to security. CISA asks victims
   to gather evidence and to tell their provider.

## In PulseNet
The service raises `denialOfService`, and backbone links run above 85 %. `get_traffic` on the internet
gateway shows many outside sources sending to one service address (for example UDP from port 53 or 123, or SYN to
443). Fix with `update_config` on the gateway the flood enters by, setting `ddos_protection`, value `on` (needs
approval), then `open_ticket` for team `security`, priority `urgent`, with the flow evidence. Do not quarantine or
restart inside devices: they are the victims.
