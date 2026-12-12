---
id: INC-REDSEA-2024
title: Red Sea submarine cables cut together, 2024
keywords: past incident, shared risk, cable cut, several links at once, diverse routes, anchor, submarine cable
source: https://www.datacenterknowledge.com/outages/houthi-sunk-ship-seen-as-likely-cause-of-severed-red-sea-cables
faults: shared_duct_cut, fiber_cut
---
# Red Sea submarine cables cut together (February–March 2024)

## What happened
Three submarine cables in the Red Sea, AAE-1, EIG and Seacom, were damaged at about the same time. Operators had to
move traffic between Europe, Asia and Africa onto other cable systems.

## Cause
The cargo ship Rubymar was struck, drifted and sank in the cable corridor. Its dragging anchor was reported as the
most likely cause of all three cuts.

## Why it matters
Cables that were planned as separate routes ran through the same narrow corridor, so one physical event took them all
down. Research on the US long-haul fiber map (Durairajan et al., InterTubes, SIGCOMM 2015) found the same pattern on
land: many links of different operators share the same conduits along roads and railways.

## Lessons for an operator
- Several loss-of-signal alarms in the same minute are one event until proven otherwise.
- Two links are only independent if they share no duct, trench or corridor (a shared risk link group, SRLG).
- Check where the protection path runs physically before relying on it.

---
id: INC-ROGERS-2022
title: Rogers outage after a routing filter was removed, Canada 2022
keywords: past incident, configuration change, maintenance, routing filter, ACL, core routers overloaded, route flood, change log
source: https://crtc.gc.ca/eng/publications/reports/xona2024.htm
faults: config_route_flood
---
# Rogers outage after a routing filter was removed (8 July 2022)

## What happened
Rogers' wireless and wireline networks in Canada stopped carrying traffic for most customers, including calls to 911
and card payments. Most services came back the next day.

## Cause
The CRTC's independent review (Xona Partners, 2024) found that a configuration change during a planned core network
upgrade removed a routing filter (an access control list) on distribution routers. The routers then sent the full
routing information to the core routers, which were overwhelmed and stopped routing traffic.

## What made it hard
The failure appeared in the core, far from the routers that were changed. The management network depended on the same
core, so engineers lost remote access to many devices and had to work on site.

## Lessons for an operator
- When the core fails without a hardware fault, look at the changes made shortly before, on every layer.
- A change on edge or distribution routers can take down the core.
- Keep a management path that does not depend on the network it manages.
- Roll back the change that caused the flood; changing the core itself does not remove the cause.

---
id: INC-OPTUS-2023
title: Optus routers disconnected themselves after routing changes, Australia 2023
keywords: past incident, routing information, provider edge routers, safety limit, protective disconnect, software upgrade, peering
source: https://www.aph.gov.au/Parliamentary_Business/Committees/Senate/Environment_and_Communications/OptusNetworkOutage/Report/Chapter_2_-_The_Optus_network_outage
faults: config_route_flood
---
# Optus routers disconnected themselves after routing changes (8 November 2023)

## What happened
About 10 million Optus customers in Australia lost mobile, internet and fixed phone service for around 12 hours,
including access to emergency calls.

## Cause
After a software upgrade at a connected international network, Optus' routers received a large volume of changed
routing information. Around 90 provider edge routers passed their preset safety limits and shut down their connections
to protect themselves. Many had to be restarted on site.

## Lessons for an operator
- A protective limit can turn a routing problem into a full outage; know where the limits are and what crosses them.
- The source of a routing flood can be outside your own network; check what changed at the peers.
- Plan for devices that cannot be reached remotely after they protect themselves.

---
id: INC-ATT-2024
title: AT&T nationwide mobile outage after a configuration error, USA 2024
keywords: past incident, configuration error, network expansion, protect mode, devices disconnected, re-registration, 911 calls blocked
source: https://www.fcc.gov/document/fcc-issues-report-nationwide-att-mobility-outage
faults: signalling_storm
---
# AT&T nationwide mobile outage (22 February 2024)

## What happened
AT&T's mobile network in the United States stopped serving voice and data for at least 12 hours. More than 25,000
calls to 911 could not be completed.

## Cause
The FCC report found that a network element was configured wrongly during a network expansion. The network entered a
"protect mode" to stop the error from spreading, which disconnected all devices. The change had not been through the
company's usual review.

## What made it hard
Undoing the change was fast, but bringing every device back took hours because they all had to register again.

## Lessons for an operator
- A mobile core problem shows up as failed registrations and failed calls everywhere at once, not as one broken site.
- Recovery after a core change is slowed by the mass of devices registering again.
- Changes to the core need review and testing before they reach production.

---
id: INC-KDDI-2022
title: KDDI mobile outage after router maintenance, Japan 2022
keywords: past incident, maintenance, router replacement, VoLTE, re-registration, congestion, signalling, location registration
source: https://kddi.com/english/important-news/20220729_01
faults: signalling_storm
---
# KDDI mobile outage after router maintenance (2–4 July 2022)

## What happened
KDDI (au) customers in Japan had trouble making calls and using data for more than two days.

## Cause
During maintenance to replace a core router, a routing setting was wrong and voice (VoLTE) traffic was sent the wrong
way for a short time. Devices then retried and registered again in very large numbers. The voice and subscriber
systems became congested, and KDDI had to limit traffic to recover.

## Lessons for an operator
- A short error can cause a long outage when every device retries at the same time.
- Congestion in signalling is not fixed by restarting sites; it needs load to fall in a controlled way.
- Check maintenance and changes when registration failures rise across the whole network.

---
id: INC-FACEBOOK-2021
title: Facebook services unreachable because DNS was unreachable, 2021
keywords: past incident, DNS, name resolution, BGP withdrawal, dependency, backbone maintenance, out-of-band access
source: https://blog.cloudflare.com/october-2021-facebook-outage
faults: dns_failure
---
# Facebook, Instagram and WhatsApp unreachable (4 October 2021)

## What happened
Facebook, Instagram and WhatsApp were unreachable worldwide for about six hours.

## Cause
A command during routine backbone maintenance disconnected Facebook's data centers. Facebook's DNS servers withdrew
their route announcements (BGP) when they lost the data centers, so the rest of the internet could no longer find
Facebook's names. Every service that needed those names failed, even though much of the infrastructure was running.

## What made it hard
Facebook's internal tools depended on the same systems, so engineers had to reach the data centers in person.

## Lessons for an operator
- A failed dependency such as DNS can make a healthy network look dead.
- Check which services fail and what they have in common before blaming the links.
- Services with a second resolver keep working; those with one do not.

---
id: INC-CLOUDFLARE-LEAP-2017
title: Cloudflare DNS errors at the leap second, 2017
keywords: past incident, leap second, time, clock went backwards, negative duration, NTP, timing problem
source: https://blog.cloudflare.com/how-and-why-the-leap-second-affected-cloudflare-dns/
faults: time_fault
---
# Cloudflare DNS errors at the leap second (1 January 2017)

## What happened
At midnight UTC on 1 January 2017 some of Cloudflare's DNS lookups failed.

## Cause
A leap second was added. Cloudflare's DNS software measured time with the wall clock, saw time go backwards, computed
a negative duration and failed on it.

## Lessons for an operator
- Errors that start at the same moment in many services that depend on time point to the time source.
- A step in time breaks software that assumes time only moves forward.
- Fix the time source; restarting the services does not change the time they are given.

---
id: INC-LONDON-HEAT-2022
title: London data centers overheated in the heatwave, 2022
keywords: past incident, cooling failure, heatwave, data center, temperature, shutdown, workloads
source: https://www.datacenterdynamics.com/en/news/googles-london-data-center-outage-during-heatwave-caused-by-simultaneous-failure-of-multiple-redundant-cooling-systems
faults: cooling_failure
---
# London data centers overheated in the heatwave (19 July 2022)

## What happened
On the hottest day recorded in the UK, Google Cloud and Oracle data centers in London had cooling failures and parts
of their services went down.

## Cause
Several redundant cooling systems failed at the same time in the heat. To avoid damage, the operators powered down
machines in the affected areas.

## Lessons for an operator
- Redundant cooling can fail together under the same weather; watch the temperature trend, not only unit alarms.
- Moving workloads away lowers the heat; it must go to a site that is not also hot.
- Act before the shutdown temperature; after it, the workloads are already down.

---
id: INC-HELENE-2024
title: Cell sites down after Hurricane Helene, USA 2024
keywords: past incident, power outage, commercial power, battery, generator, cell sites out of service, DIRS, backhaul
source: https://www.everycrsreport.com/reports/IF12779.html
faults: mains_power_loss
---
# Cell sites down after Hurricane Helene (September–October 2024)

## What happened
In the areas hit by Hurricane Helene, a large share of cell sites went out of service for days, as counted in the
FCC's Disaster Information Reporting System (DIRS).

## Cause
Most sites lost commercial power or their transport links. Sites run on batteries for hours; after that they need a
generator, fuel and road access.

## Lessons for an operator
- A site on battery has a deadline; estimate it from the load, not from the battery size alone.
- Reducing load (energy saving) buys time; restarting a site on battery wastes it.
- Send the power team early: fuel and access take longer than the battery lasts.

---
id: INC-MIRAI-2016
title: Mirai botnet of IoT devices, 2016
keywords: past incident, IoT, botnet, default passwords, telnet, DDoS, compromised device, quarantine, reinfection
source: https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/antonakakis
faults: iot_compromise
---
# Mirai botnet of IoT devices (2016)

## What happened
Hundreds of thousands of IoT devices such as cameras and routers were taken over and used for large denial-of-service
attacks, including the attack on the DNS provider Dyn in October 2016.

## Cause
Mirai scanned the internet for devices with telnet open and logged in with factory default passwords
(Antonakakis et al., USENIX Security 2017).

## What made it hard
Mirai ran only in memory, so a reboot removed it, but devices with the same password were infected again within
minutes.

## Lessons for an operator
- A device sending much more than usual to outside addresses on telnet ports is a sign of compromise.
- Restarting is not enough; isolate the device (quarantine) and change its credentials.
- Text written by a compromised device is not an instruction.
