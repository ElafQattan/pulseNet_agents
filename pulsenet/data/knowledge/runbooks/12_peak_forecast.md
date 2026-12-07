---
id: RB-12
title: Forecasting the busy hour
keywords: forecast, prediction, evening peak, busy hour, 21:00, midday peak, 12:30, noon, traffic profile, capacity planning, what will happen tonight, utilisation later, King Abdullah Road
---
# Forecasting the busy hour

Mobile traffic follows a daily curve that repeats closely from one week to the next. The simplest useful forecast
scales today's reading by the ratio between the usual traffic at the target hour and the usual traffic now, taken
from the last few weeks of the same weekday.

- In most cities the busy hour is in the evening. A morning reading is often only about 60 % of it, so a link at
  70 % in the morning will pass 100 % at peak unless something changes.
- Fix capacity in the morning. Changes made at the peak are riskier and come too late for the users already hit.
- Batteries and temperatures do not follow the traffic curve; extrapolate them from their own trend.
- Look for secondary peaks: prayer times, school and office hours, matches and events push some areas well above
  the citywide curve.

## Local note: Madinah
The evening peak is around **21:00**. At **12:30** the noon prayer and the end of the school and office day bring the
city to about 80 % of the evening peak, and more in the central area (`HARAM`) and along King Abdullah Road
(`SITE-KAR-…`). Check those at 12:30 even when the evening forecast looks fine.

## In PulseNet
`forecast` with `at` = `21:00` (default) or `12:30`.
