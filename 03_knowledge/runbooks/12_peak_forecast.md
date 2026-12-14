---
id: RB-12
title: Forecasting the busy hour
keywords: forecast, prediction, daily peak, busy hour, secondary peak, traffic profile, capacity planning, what will happen later today, utilisation later
faults: 
---
# Forecasting the busy hour

Mobile traffic follows a daily curve that repeats closely from one week to the next. The simplest useful forecast
scales today's reading by the ratio between the usual traffic at the target hour and the usual traffic now, taken
from the last few weeks of the same weekday.

- The busy hour depends on the city and the service. In the Milan open data (Barlacchi et al. 2015) internet traffic
  peaks around 13:00 and falls to about 36 % of that between 04:00 and 06:00, so a link at 70 % early in the morning
  will pass 100 % at the peak unless something changes.
- Fix capacity in the morning. Changes made at the peak are riskier and come too late for the users already hit.
- Batteries and temperatures do not follow the traffic curve; extrapolate them from their own trend.
- Look for secondary peaks: prayer times, school and office hours, matches and events push some areas well above
  the citywide curve.

## In PulseNet
`forecast` with `at` as `HH:MM` (default `13:00`, the peak of the network's daily curve, measured on real Milan data).
