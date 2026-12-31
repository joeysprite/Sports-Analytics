# Hand checks

Four real games, recomputed from the raw play-by-play by `hand_check.py`, which shares no code with the metric. Each table lists every score change, winner's score first.

Overtime has no clock, so an overtime game stops at the end of regulation.

## Troy 48-41 Texas State, 2025-10-11

Chosen because: lowest average lead of the season, and overtime.

| Method | control_total |
|---|---|
| Second by second | -39,392 |
| Score change by score change (table below) | -39,392 |
| `lead_metric.py` | -39,392 |

avg_lead = -39,392 / 3,600 seconds = **-10.9422**

avg_gap = 39,392 / 3,600 seconds = **10.9422** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 184 | +0 | +0 |
| Q1 11:56 | 184 | 0-7 | -7 | 101 | -707 | -707 |
| Q1 10:15 | 285 | 0-13 | -13 | 55 | -715 | -1,422 |
| Q1 9:20 | 340 | 0-14 | -14 | 411 | -5,754 | -7,176 |
| Q1 2:29 | 751 | 0-21 | -21 | 77 | -1,617 | -8,793 |
| Q1 1:12 | 828 | 7-21 | -14 | 64 | -896 | -9,689 |
| Q1 0:08 | 892 | 7-28 | -21 | 454 | -9,534 | -19,223 |
| Q2 7:34 | 1346 | 14-28 | -14 | 299 | -4,186 | -23,409 |
| Q2 2:35 | 1645 | 14-31 | -17 | 155 | -2,635 | -26,044 |
| Q2 0:00 | 1800 | 17-31 | -14 | 213 | -2,982 | -29,026 |
| Q3 11:27 | 2013 | 24-31 | -7 | 204 | -1,428 | -30,454 |
| Q3 8:03 | 2217 | 27-31 | -4 | 258 | -1,032 | -31,486 |
| Q3 3:45 | 2475 | 27-38 | -11 | 360 | -3,960 | -35,446 |
| Q4 12:45 | 2835 | 33-38 | -5 | 530 | -2,650 | -38,096 |
| Q4 3:55 | 3365 | 33-41 | -8 | 162 | -1,296 | -39,392 |
| Q4 1:13 | 3527 | 41-41 | +0 | 73 | +0 | -39,392 |

## Notre Dame 70-7 Syracuse, 2025-11-22

Chosen because: most dominant win of the season.

| Method | control_total |
|---|---|
| Second by second | 169,008 |
| Score change by score change (table below) | 169,008 |
| `lead_metric.py` | 169,008 |

avg_lead = 169,008 / 3,600 seconds = **46.9467**

avg_gap = 169,008 / 3,600 seconds = **46.9467** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 57 | +0 | +0 |
| Q1 14:03 | 57 | 7-0 | +7 | 104 | +728 | +728 |
| Q1 12:19 | 161 | 14-0 | +14 | 149 | +2,086 | +2,814 |
| Q1 9:50 | 310 | 21-0 | +21 | 198 | +4,158 | +6,972 |
| Q1 6:32 | 508 | 28-0 | +28 | 151 | +4,228 | +11,200 |
| Q1 4:01 | 659 | 35-0 | +35 | 245 | +8,575 | +19,775 |
| Q2 14:56 | 904 | 42-0 | +42 | 487 | +20,454 | +40,229 |
| Q2 6:49 | 1391 | 49-0 | +49 | 446 | +21,854 | +62,083 |
| Q3 14:23 | 1837 | 56-0 | +56 | 951 | +53,256 | +115,339 |
| Q4 13:32 | 2788 | 63-0 | +63 | 446 | +28,098 | +143,437 |
| Q4 6:06 | 3234 | 70-0 | +70 | 359 | +25,130 | +168,567 |
| Q4 0:07 | 3593 | 70-7 | +63 | 7 | +441 | +169,008 |

## Texas 34-31 Vanderbilt, 2025-11-01

Chosen because: biggest gap between average lead and final margin.

| Method | control_total |
|---|---|
| Second by second | 57,714 |
| Score change by score change (table below) | 57,714 |
| `lead_metric.py` | 57,714 |

avg_lead = 57,714 / 3,600 seconds = **16.0317**

avg_gap = 57,714 / 3,600 seconds = **16.0317** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 11 | +0 | +0 |
| Q1 14:49 | 11 | 7-0 | +7 | 191 | +1,337 | +1,337 |
| Q1 11:38 | 202 | 10-0 | +10 | 567 | +5,670 | +7,007 |
| Q1 2:11 | 769 | 17-0 | +17 | 349 | +5,933 | +12,940 |
| Q2 11:22 | 1118 | 17-3 | +14 | 260 | +3,640 | +16,580 |
| Q2 7:02 | 1378 | 24-3 | +21 | 411 | +8,631 | +25,211 |
| Q2 0:11 | 1789 | 24-10 | +14 | 359 | +5,026 | +30,237 |
| Q3 9:12 | 2148 | 31-10 | +21 | 546 | +11,466 | +41,703 |
| Q3 0:06 | 2694 | 34-10 | +24 | 301 | +7,224 | +48,927 |
| Q4 10:05 | 2995 | 34-16 | +18 | 371 | +6,678 | +55,605 |
| Q4 3:54 | 3366 | 34-24 | +10 | 201 | +2,010 | +57,615 |
| Q4 0:33 | 3567 | 34-31 | +3 | 33 | +99 | +57,714 |

## San Diego State 6-3 Northern Illinois, 2025-09-27

Chosen because: hardest-fought win of the season.

| Method | control_total |
|---|---|
| Second by second | -1,305 |
| Score change by score change (table below) | -1,305 |
| `lead_metric.py` | -1,305 |

avg_lead = -1,305 / 3,600 seconds = **-0.3625**

avg_gap = 1,305 / 3,600 seconds = **0.3625** (the same sum, counting every margin as positive)

| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |
|---|---|---|---|---|---|---|
| Q1 15:00 | 0 | 0-0 | +0 | 470 | +0 | +0 |
| Q1 7:10 | 470 | 0-3 | -3 | 435 | -1,305 | -1,305 |
| Q2 14:55 | 905 | 3-3 | +0 | 2695 | +0 | -1,305 |
| Q4 0:00 | 3600 | 6-3 | +3 | 0 | +0 | -1,305 |
