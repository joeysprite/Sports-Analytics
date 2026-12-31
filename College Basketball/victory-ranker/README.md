# Victory ranker

Scores every win in a season by how thoroughly the winner controlled the game, not just by the final margin. This is men's college basketball, 2025-26. The [NFL](../../NFL/victory-ranker/README.md) and [college football](../../College%20Football/victory-ranker/README.md) versions use the same code.

![Final margin against average lead](output/scatter_abbreviations.png)

## The metric

- **margin(t)** is the winner's score minus the loser's score after *t* seconds of game time. The winner is the team that won the final result.
- **control_total** adds up margin × seconds, from start to finish, in point-seconds. The margin only changes when someone scores, so this is exact.
- **avg_lead** is control_total divided by the seconds played, overtime included. This is the main ranking.
- **avg_gap** is the same average, ignoring who is ahead. It is never negative, and a game that stays close scores near 0. The lowest values are the **hardest-fought** games.

Negative values are valid: the winner mostly trailed. For example, a team that trails by 10 for 39 minutes and then leads by 1 for the last minute has a control_total of -23,340 and an avg_lead of -9.725.

## Findings

**[See the rankings](output/rankings.md):** the most dominant wins, the hardest-fought wins, and "How did they win that?"

- **Most dominant win:** UConn 110-47 UMass Lowell, an average lead of 42.5.
- **How did they win that?** Duquesne 79-77 Richmond, with the lowest average lead of any winner, -14.6. Duquesne trailed by as many as 30 and never led until the final buzzer.
- **Hardest-fought win:** NJIT 60-58 Maine, an average gap of 1.5 points. The gap was never more than 5.
- **About 1 in 6 winners** (16%) trailed on average.
- Average lead and final margin usually agree (correlation 0.80). The exceptions are the interesting part.

## Checked against known answers

The tests score made-up games whose answers can be worked out by hand. The two marked * also run through each sport's clock conversion and quality checks, not just the formula.

| Made-up game | avg_lead | avg_gap |
|---|---|---|
| 100-0 from the opening second to the end * | 100 | 100 |
| Trails by 3 for a half, then leads by 3 for a half * | 0 | 3 |
| Leads by 20 throughout | 20 | 20 |
| Lead grows steadily from 1 to 100 | 50.5 | 50.5 |
| Trails by 10 for 39 minutes, then leads by 1 | -9.725 | 9.775 |

`hand_check.py` does the same for four real games per sport, using separate code.

## Look up one game

`ranker.py` stores every ranked game, including every score. `game_report.py` then gives you what you need to write about any one of them, without downloading or scoring anything again:

```
python game_report.py mbb --find Duquesne    # list a team's games and their numbers (add a date to narrow it)
python game_report.py mbb 401856600          # one game: the 2026 championship
```

It saves four files in `output/games/<game number>/`: the lead chart, the chart of both scores, `summary.md` (rankings, biggest lead and deficit, lead changes, and when the winner went ahead for good) and `scoring.csv` (every score). College game numbers are ESPN's, the ones in its web addresses. If a game was left out for bad data, it tells you why.

## Data

ESPN play-by-play and schedules, published by [sportsdataverse](https://github.com/sportsdataverse/sportsdataverse-data) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This is the data behind the R package hoopR. sportsdataverse names a season by its ending year, so 2025-26 is `2026`.

Files are downloaded once to `data/`, which is not in the repo. The source files are updated from time to time, so a new download could change results slightly.

## Which games are ranked

| | Games |
|---|---|
| Scheduled | 6,318 |
| Postponed or canceled | 18 |
| Against a non-Division I team (ignored) | 548 |
| **Division I games** | **5,752** |
| Excluded for data quality | 132 (2.3%) |
| **Ranked** | **5,620** |

| Reason for exclusion | Games |
|---|---|
| More than 60 seconds with no recorded play | 116 |
| No play-by-play | 12 |
| Last score doesn't match the official final | 3 |
| Score goes down and can't be explained | 1 |

A game is also excluded if time runs backward or a period is missing. No other game failed those checks. Every excluded game is listed in `output/excluded_games.csv`.

**The 60-second limit** is two full shot clocks. The longest gap in a typical game is 34 seconds. The metric assumes the score holds still between plays, so missing plays would distort it. The limit is strict: a 120-second limit would exclude 26 games instead of 132. Two of the games it drops would otherwise make a top 25: Oregon 104-62 UC Davis (dominant) and New Mexico 80-78 Fresno State (lowest average lead).

**Score repairs.** In 6 ranked games, the score goes down among plays that share one clock time, because plays are out of order or a basket was changed. The last score is used unless the next play shows that the highest score was right. Every case is listed in `output/repaired_scores.csv`.

**Smaller conferences lose more games.** Games between two major-conference teams (ACC, Big 12, Big East, Big Ten, SEC) were excluded 1.4% of the time, against 2.5% for games with no major team. The Ohio Valley (7.7%), WAC (6.6%) and SWAC (5.7%) lost the largest share. Those leagues are slightly under-represented in the rankings.

**Independent check.** The halftime score matches the official one in all 5,620 ranked games.

## Limitations

- **The metric ignores when the lead happened.** A 10-point lead in the first half counts the same as one in the last minute.
- **It does not adjust for opponent strength.** The most dominant wins are mostly strong teams beating much weaker ones.
- It averages points, not the chance of winning.
- Play times are entered by hand, so small timing errors carry through.

## Running it

Tested with Python 3.10.

```
pip install -r requirements.txt
python ranker.py mbb      # downloads the data, then writes the tables and charts to output/
python ranker.py nfl      # the same for the NFL, in NFL/victory-ranker/ (or cfb for college football)
python hand_check.py mbb  # recomputes four games independently (or nfl, or cfb)
pytest
```

Or open `victory_ranker.ipynb` and run it from top to bottom.

| File | What it does |
|---|---|
| `lead_metric.py` | The metric. Works for any sport |
| `quality.py` | The quality checks. Works for any sport |
| `mbb_loader.py` | Basketball data, game clock and settings |
| `download.py` | Downloads each raw file once |
| `ranker.py` | Scores the season and saves the tables |
| `charts.py` | Draws the charts |
| `game_report.py` | Charts and key facts for any one game |
| `hand_check.py` | Recomputes four games per sport without using the code above |
| `conferences_2025_26.csv` | Basketball conference names for that season |

`output/scatter_logos.png` uses team logos, which are trademarked, so it stays out of the repo. It needs the logos saved by `scrape logos.ipynb`.
