# Hand checks

Four real games, recomputed from the raw play-by-play by `hand_check.py`, which shares no code with the metric. Each table lists every score change, winner's score first.

The clock on a play is when it started, so a score counts from the clock on the next row.

## Tennessee Titans 22-21 Arizona Cardinals, 2025-10-05

Chosen because: lowest average lead of the season.

| Method | control_total |
|---|---|
| Second by second | -38,116 |
| Score change by score change (table below) | -38,116 |
| `lead_metric.py` | -38,116 |

avg_lead = -38,116 / 3,600 seconds = **-10.5878**

avg_gap = 38,116 / 3,600 seconds = **10.5878** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 246 | +0 | +0 |
| Q1 10:54 | 246 | 0-7 | -7 | 354 | -2,478 | -2,478 |
| Q1 05:00 | 600 | 3-7 | -4 | 261 | -1,044 | -3,522 |
| Q1 00:39 | 861 | 3-14 | -11 | 296 | -3,256 | -6,778 |
| Q2 10:43 | 1157 | 3-21 | -18 | 134 | -2,412 | -9,190 |
| Q2 08:29 | 1291 | 6-21 | -15 | 1683 | -25,245 | -34,435 |
| Q4 10:26 | 2974 | 12-21 | -9 | 347 | -3,123 | -37,558 |
| Q4 04:39 | 3321 | 19-21 | -2 | 279 | -558 | -38,116 |
| Q4 00:00 | 3600 | 22-21 | +1 | 0 | +0 | -38,116 |

## Philadelphia Eagles 13-12 Buffalo Bills, 2025-12-28

Chosen because: biggest gap between average lead and final margin.

| Method | control_total |
|---|---|
| Second by second | 28,982 |
| Score change by score change (table below) | 28,982 |
| `lead_metric.py` | 28,982 |

avg_lead = 28,982 / 3,600 seconds = **8.0506**

avg_gap = 28,982 / 3,600 seconds = **8.0506** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 865 | +0 | +0 |
| Q1 00:35 | 865 | 7-0 | +7 | 632 | +4,424 | +4,424 |
| Q2 05:03 | 1497 | 10-0 | +10 | 295 | +2,950 | +7,374 |
| Q2 00:08 | 1792 | 13-0 | +13 | 1497 | +19,461 | +26,835 |
| Q4 05:11 | 3289 | 13-6 | +7 | 306 | +2,142 | +28,977 |
| Q4 00:05 | 3595 | 13-12 | +1 | 5 | +5 | +28,982 |

## Kansas City Chiefs 23-20 Indianapolis Colts, 2025-11-23

Chosen because: overtime that ended before its clock ran out.

| Method | control_total |
|---|---|
| Second by second | -23,221 |
| Score change by score change (table below) | -23,221 |
| `lead_metric.py` | -23,221 |

avg_lead = -23,221 / 4,083 seconds = **-5.6872**

avg_gap = 23,221 / 4,083 seconds = **5.6872** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 409 | +0 | +0 |
| Q1 08:11 | 409 | 0-7 | -7 | 500 | -3,500 | -3,500 |
| Q2 14:51 | 909 | 3-7 | -4 | 260 | -1,040 | -4,540 |
| Q2 10:31 | 1169 | 3-14 | -11 | 492 | -5,412 | -9,952 |
| Q2 02:19 | 1661 | 6-14 | -8 | 132 | -1,056 | -11,008 |
| Q2 00:07 | 1793 | 9-14 | -5 | 355 | -1,775 | -12,783 |
| Q3 09:12 | 2148 | 9-17 | -8 | 466 | -3,728 | -16,511 |
| Q3 01:26 | 2614 | 9-20 | -11 | 469 | -5,159 | -21,670 |
| Q4 08:37 | 3083 | 17-20 | -3 | 517 | -1,551 | -23,221 |
| OT 10:00 | 3600 | 20-20 | +0 | 483 | +0 | -23,221 |
| OT 01:57 | 4083 | 23-20 | +3 | 0 | +0 | -23,221 |

## San Francisco 49ers 16-15 Arizona Cardinals, 2025-09-21

Chosen because: hardest-fought win of the season.

| Method | control_total |
|---|---|
| Second by second | 1,312 |
| Score change by score change (table below) | 1,312 |
| `lead_metric.py` | 1,312 |

avg_lead = 1,312 / 3,600 seconds = **0.3644**

avg_gap = 3,670 / 3,600 seconds = **1.0194** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 1275 | +0 | +0 |
| Q2 08:45 | 1275 | 0-3 | -3 | 263 | -789 | -789 |
| Q2 04:22 | 1538 | 3-3 | +0 | 245 | +0 | -789 |
| Q2 00:17 | 1783 | 6-3 | +3 | 520 | +1,560 | +771 |
| Q3 06:37 | 2303 | 6-6 | +0 | 647 | +0 | +771 |
| Q4 10:50 | 2950 | 13-6 | +7 | 133 | +931 | +1,702 |
| Q4 08:37 | 3083 | 13-13 | +0 | 322 | +0 | +1,702 |
| Q4 03:15 | 3405 | 13-15 | -2 | 195 | -390 | +1,312 |
| Q4 00:00 | 3600 | 16-15 | +1 | 0 | +0 | +1,312 |
