---
id: RB-04
title: Cell site on battery after a power cut
keywords: power cut, mains lost, battery, backup power, generator, energy saving, minutes left, utility outage, power saving, discharge
faults: mains_power_loss
---
# Cell site on battery after a power cut

Cell sites carry batteries for a few hours at normal load, typically two to four. How long they actually last
depends on the traffic, so the remaining time shrinks faster at busy hours.

1. Read the charge and the estimated minutes left. Compare them with how long the utility expects the outage to
   last and how long a mobile generator takes to arrive (often about an hour in a city).
2. If the battery will not last, cut the load: most RAN vendors offer an energy-saving mode that switches off the
   capacity layers and keeps the coverage layer. Users see lower peak speeds, not an outage, and the battery lasts
   several times longer.
3. Order a generator early. Urgent if less than about 90 minutes are left.
4. **Never restart a site that runs on battery.** A restart draws a current surge and the boot sequence itself can
   take the last minutes of charge.

## In PulseNet
`get_asset` on the site: `power`, `battery_pct`, `battery_minutes_left`; `forecast` gives when it empties. Below 120
minutes: `update_config`, setting `energy_saving`, value `enabled` (needs approval); the result gives the new minutes
left. Ticket team `power`.
