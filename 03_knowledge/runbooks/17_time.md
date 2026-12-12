---
id: RB-17
title: Wrong time served by a time server
keywords: time, clock, NTP, time server, offset, time step, leap second, GPS, GNSS, certificates, tokens
faults: time_fault
source: IETF RFC 8633 (BCP 223) Network Time Protocol Best Current Practices; Cloudflare leap second incident of 1 January 2017
---
# Wrong time served by a time server

Many systems refuse to work when their clock is wrong: certificates and login tokens are valid only within a time
window, logs and billing records lose their order, and software that measures intervals can fail when time steps
backwards (INC-CLOUDFLARE-LEAP-2017). A time server that receives a wrong time from its upstream source passes it on
to every client. RFC 8633 recommends four or more diverse time sources, so that one bad source can be outvoted; a
server with a single upstream source has nothing to compare against.

## Recognise it
- Services report failed time or certificate checks, with a clock offset of a second or more.
- The time server shows its own offset, or a step in the time it receives from upstream.
- No transport or power alarm explains the failures.

## Fix
1. Confirm the offset on the time server and which services use it.
2. Move the time server to an independent source, such as a satellite (GNSS) receiver or another trusted reference,
   so that it serves the correct time again.
3. Do not restart the services: they come back with the same wrong time. Once the server is correct they recover.
4. Ask the owning team to add diverse upstream sources so one bad source is outvoted next time.

## In PulseNet
`get_asset` on the time server (`offset_s`, `source`) and on the services (`problems`). `update_config`, setting
`time_source`, value `gps` (needs approval). Ticket team `core`.
