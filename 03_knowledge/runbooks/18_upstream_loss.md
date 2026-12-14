---
id: RB-18
title: Packet loss from the transit provider behind an internet gateway
keywords: internet gateway, transit provider, upstream, ISP, packet loss, BGP flap, BGP session, drain, graceful shutdown, LOCAL_PREF, traffic shift, second gateway, provider ticket
faults: upstream_loss
source: IETF RFC 8326 Graceful BGP Session Shutdown; IETF RFC 7454 (BCP 194) section 7, BGP Route Flap Dampening; Cloudflare, A Post Mortem on this Morning's Incident (Telia packet loss, 21 June 2016)
---
# Packet loss from the transit provider behind an internet gateway

The city network reaches the internet through gateways, each connected over BGP to a transit provider. When the
provider's own network drops packets, every path that leaves through that gateway loses packets too, although the
gateway and its links are healthy. BGP does not help: Cloudflare notes that it has "no mechanism built in to detect
packet loss and performance issues on a path". In June 2016 Cloudflare saw heavy loss inside one transit backbone,
Telia, and took its ports to that provider down so that its other providers carried the traffic. When the session
flaps, routes are withdrawn and announced again and traffic swings back and forth; RFC 7454 warns that route flap
dampening can do more harm than good unless its thresholds are adjusted. The clean way to move traffic off a link is
BGP graceful shutdown (RFC 8326): the routes through it stay in use with a low preference while the other path is
chosen, so little traffic is lost during the move.

## Recognise it
- Packet loss on the gateway and on every service or site whose path leaves through it; paths through the other
  gateway are clean.
- The BGP session to the provider goes down and up again (flaps), while the gateway's own interfaces are normal.
- No change on our side explains it.

## Fix
1. Trace the paths of the affected services and confirm they all leave by the same gateway.
2. Check that the other gateway is healthy and has room for the extra traffic. If it has not, do not move traffic.
3. Drain the failing gateway: lower the preference of its routes (as in RFC 8326) so traffic leaves by the other
   gateway. Never drain both gateways: the city would lose the internet.
4. Read the affected services again and confirm the loss has gone.
5. Report to the provider, with the times and the loss seen. Bring the gateway back only when they confirm the fix.

## In PulseNet
`IGW-…` raises `degradedSignal` with packet loss and BGP flaps; services and sites that leave through it show
`packetLoss`. `trace_path` shows which gateway a path leaves by. Check the other gateway is healthy and has room, then
`update_config` on the failing gateway, setting `traffic`, value `drained` (needs approval), and `open_ticket` for
team `core` (they contact the provider), priority `high`. Never drain both gateways.
