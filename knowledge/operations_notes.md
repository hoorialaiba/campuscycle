# Operations notes (written by the project author as general guidance, not published research)

## Rebalancing
Rebalancing means moving bicycles from stations where they pile up to stations that run empty. It is best planned before a demand peak, using the hourly profile for the type of day. This dataset is system-wide, so it cannot say which station needs bicycles.

## Maintenance windows
Repairs and battery or tyre checks are least disruptive in the hours with the lowest demand, usually overnight. Seasonal low months are the natural time for larger overhauls.

## Weather planning
In rain or snow, expect fewer riders and check brakes, lights and drainage at docks. A weather forecast can inform staffing, but forecasts carry their own error on top of the model error.

## Limits of demand estimates
The CampusCycle model learns from 2011 and 2012 data of one city. It does not know about events, road closures, new stations, price changes or current ridership. Its output is an estimate for scenario comparison, not a live operational forecast.
