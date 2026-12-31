# Victory ranker: NFL, 2025

Scores every NFL win of the 2025 season by how thoroughly the winner controlled the game, not just by the final margin. The main ranking is **avg_lead**: the winner's lead, averaged over every second played. A negative value means the winner mostly trailed. **avg_gap** ignores who is ahead, so its lowest values are the hardest-fought games. Both are explained in full in the [college basketball version](../../College%20Basketball/victory-ranker/README.md).

![Final margin against average lead, NFL](output/scatter_abbreviations.png)

## Findings

**[See the rankings](output/rankings.md):** the most dominant wins, the hardest-fought wins, and "How did they win that?"

- **Most dominant win:** Seattle 44-13 New Orleans, an average lead of 26.0. Seattle has three of the top five.
- **How did they win that?** Tennessee 22-21 Arizona, with the lowest average lead of any winner, -10.6. Tennessee trailed by as many as 18 and never led until the last play.
- **Hardest-fought win:** San Francisco 16-15 Arizona, an average gap of 1.0 points.
- **About 1 in 5 winners** (19%) trailed on average.
- The correlation between average lead and final margin is 0.78.

## Data

Play-by-play and schedules from [nflverse](https://github.com/nflverse/nflverse-data), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). All 285 games are there, playoffs included.

**284 games are ranked.** Green Bay 40-40 Dallas was a tie, so it has no winner to score. No game failed the quality checks, which are the same as for basketball except for the gap limit.

**The gap limit is 90 seconds, not 60.** Football's clock can run for 40 seconds between snaps, plus the play itself. The longest gap is 50 seconds in a typical game and 76 seconds at most. A 60-second limit would drop 14 games that look complete, including two of the 25 most dominant wins: Detroit 52-21 Chicago and San Francisco 41-22 Arizona.

**When a score counts.** nflverse gives the clock at the start of each play. A score is counted from the clock on the next row, which is when the play ended.

**Overtime** counts only the seconds actually played, read from the end-of-game row.

**One row out of order.** In Jets-Buccaneers, a timeout is listed 10 seconds late. It is sorted back into place, and no score changes.

**Independent checks.** Final scores match the official ones in all 285 games. Scores by quarter were also compared once with ESPN's, and all 285 games matched. So did the time of every score in three of the hand-checked games.

## Limitations

- **The hardest-fought list favors low-scoring games.** A 6-3 game can't get far from even.
- **The metric ignores when the lead happened.** A 10-point lead in the first quarter counts the same as one in the last minute.
- **It does not adjust for opponent strength.**
- It averages points, not the chance of winning.
- Average leads can't be compared between sports, because the sports score at different rates.

## Running it

The metric, quality checks and charts are shared with basketball, so download the whole repo. Tested with Python 3.10.

```
cd "College Basketball/victory-ranker"
pip install -r requirements.txt
python ranker.py nfl      # downloads the data, then writes the tables and charts to NFL/victory-ranker/output/
python game_report.py nfl 2025_22_SEA_NE  # one game: the Super Bowl
python hand_check.py nfl  # recomputes four games independently
pytest
```

Or open `victory_ranker_nfl.ipynb` here and run it from top to bottom.

| File | What it does |
|---|---|
| `nfl_loader.py` | NFL data, game clock and settings |
| `victory_ranker_nfl.ipynb` | The results, step by step |
| [Shared code](../../College%20Basketball/victory-ranker) | The metric, quality checks, charts and hand checks |

`output/scatter_logos.png` uses team logos, which are trademarked, so it stays out of the repo. It needs the logos saved by `scrape logos.ipynb`.
