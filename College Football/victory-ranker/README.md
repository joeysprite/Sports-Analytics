# Victory ranker: college football, 2025

Scores wins between FBS teams in the 2025 season by how thoroughly the winner controlled the game, not just by the final margin. The main ranking is **avg_lead**: the winner's lead, averaged over the 60 minutes of regulation. A negative value means the winner mostly trailed. **avg_gap** ignores who is ahead, so its lowest values are the hardest-fought games. Both are explained in full in the [college basketball version](../../College%20Basketball/victory-ranker/README.md).

![Final margin against average lead, college football](output/scatter_abbreviations.png)

## Findings

**[See the rankings](output/rankings.md):** the most dominant wins, the hardest-fought wins, and "How did they win that?"

- **Most dominant win:** Notre Dame 70-7 Syracuse, an average lead of 46.9. Notre Dame led 35-0 after one quarter.
- **How did they win that?** Troy 48-41 Texas State in overtime, with the lowest average lead of any winner, -10.9. Troy trailed by as many as 21 and never led in regulation.
- **Hardest-fought win:** San Diego State 6-3 Northern Illinois, an average gap of 0.4 points. It was tied for all but about seven minutes.
- **About 1 in 6 winners** (16%) trailed on average.
- The correlation between average lead and final margin is 0.84.

## Data

ESPN play-by-play from [sportsdataverse](https://github.com/sportsdataverse/sportsdataverse-data), and the schedule from its [cfbfastR-data](https://github.com/sportsdataverse/cfbfastR-data) repository. Both are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Files are downloaded once to `data/`, which is not in the repo. The source files are updated from time to time, so a new download could change results slightly.

## Which games are ranked

| | Games |
|---|---|
| Played, with at least one FBS team | 934 |
| Against an FCS team (ignored) | 126 |
| **FBS against FBS** | **808** |
| Excluded for data quality | 25 (3.1%) |
| **Ranked** | **783** |

| Reason for exclusion | Games |
|---|---|
| Scoring plays don't add up | 15 |
| A score's time could be off by more than 60 seconds | 8 |
| Time runs backward | 1 |
| No play-by-play | 1 |

Every excluded game is listed in `output/excluded_games.csv`. One is a playoff semifinal, Indiana 56-22 Oregon.

**These checks differ from the other two sports.** In this data, the clock often sticks between scores, and timeouts and penalties can show an old score. A limit on time between plays, as used for basketball and the NFL, would drop 230 games (28%), and would fall harder on smaller conferences. But the lead only changes when someone scores, and the scoring plays are reliable. So only the scoring plays are used:

- Each score must follow from the one before (1, 2, 3, 6, 7 or 8 points for one team), and the last must match the official final.
- A score's time is in doubt if the clock hadn't moved since the play before, or if the next play has an earlier time. A game is dropped if any score could be off by more than 60 seconds.

**Overtime has no clock**, so only regulation counts. The final result decides the winner. Overtime games are flagged, must be tied after regulation, and must end on the official score. There are 39 in the rankings.

**Smaller conferences** lose about the same share of games. "Major" means the ACC, Big 12, Big Ten and SEC, so Notre Dame counts as "Other". The full table is in `output/exclusions_by_conference.csv`.

**Independent checks**, each run once:

- [CollegeFootballData](https://collegefootballdata.com) has 99% of the same scores, and all but two of those at exactly the same time.
- The margin after each quarter matches ESPN's official line scores in all but one ranked game. In Boise State-Nevada, ESPN's records disagree about when a field goal was made. That could change the average lead by about 0.2 points.

## Limitations

- **The hardest-fought list favors low-scoring games.** A 6-3 game can't get far from even.
- **The metric ignores when the lead happened.** A 10-point lead in the first quarter counts the same as one in the last minute.
- **It does not adjust for opponent strength.** Many of the most dominant wins are strong teams beating much weaker ones.
- It averages points, not the chance of winning.
- It leaves out overtime.
- Average leads can't be compared between sports, because the sports score at different rates.

## Running it

The metric, quality checks and charts are shared with basketball, so download the whole repo. Tested with Python 3.10.

```
cd "College Basketball/victory-ranker"
pip install -r requirements.txt
python ranker.py cfb      # downloads the data, then writes the tables and charts to College Football/victory-ranker/output/
python game_report.py cfb 401769076       # one game: the 2026 championship
python hand_check.py cfb  # recomputes four games independently
pytest
```

Or open `victory_ranker_cfb.ipynb` here and run it from top to bottom.

| File | What it does |
|---|---|
| `cfb_loader.py` | College football data, game clock and settings |
| `victory_ranker_cfb.ipynb` | The results, step by step |
| [Shared code](../../College%20Basketball/victory-ranker) | The metric, quality checks, charts and hand checks |

`output/scatter_logos.png` uses team logos, which are trademarked, so it stays out of the repo. It needs the logos saved by `scrape logos.ipynb`.
