# Cleaning log: BTS on-time flights

Rows in: 1,151,322. Rows out: 1,151,322

| step                                                                  |   rows affected |
|:----------------------------------------------------------------------|----------------:|
| Drop exact duplicate rows                                             |               0 |
| Drop duplicate flights (same date, airline, flight no., origin, time) |               0 |
| Parse dates; cancelled/diverted as 0/1                                |         1151322 |
| Derive scheduled departue hour                                        |         1151322 |
| Recompute dep_del15 where it disagreed with dep_delay_min             |               0 |
| Blank delay values on cancelled flights                               |             923 |
| Flag implausible delays as outliers (kept, excluded from averages)    |             109 |
| set delay-cause minutes to 0 for on-time arrivals                     |          854206 |
