---
id: RB-12
title: Forecasting the evening peak
keywords: forecast, prediction, evening peak, 21:00, midday peak, 12:30, noon, King Abdullah Road, traffic profile, capacity planning, what will happen tonight, utilisation later
---
# Forecasting the evening peak

City traffic peaks around **21:00**. In the morning traffic is about 60 % of the peak. `forecast` scales today's
readings with the 30-day hourly profile.

- A link at 72 % at 09:30 will be above 100 % at 21:00 unless something changes: packets will be dropped for
  every district on that path.
- Fix capacity problems in the morning; do not wait for the peak.
- Batteries and temperatures are forecast by their trend, not by the traffic profile.

## The midday peak
At **12:30** the noon prayer and offices and schools letting out push traffic to about 80 % of the evening peak
across the city. The central area (`HARAM`) and the sites on King Abdullah Road (`SITE-KAR-…`) get more on top:
their cells can be full at 12:30 even when the evening forecast looks fine. Check `forecast` at 12:30 for them.
