# Sports Analytics

Notebooks that look for the story behind the standings. The analysis covers the NHL, NFL, and college football and basketball. Team and conference logo tables are also ready for the NBA and MLB.

## Notebooks

| Notebook | Question |
|---|---|
| [NHL/pythagorean expectation.ipynb](NHL/pythagorean%20expectation.ipynb) | Which teams have better or worse results than their goals and expected goals (xG) suggest, and does it last? |
| [NHL/goals above expected.ipynb](NHL/goals%20above%20expected.ipynb) | Which teams score more, or allow fewer, goals than their shots would predict? |
| [NFL/sacks and scoring.ipynb](NFL/sacks%20and%20scoring.ipynb) | How often do drives still score after a sack? |
| [NFL/penalties on the offense.ipynb](NFL/penalties%20on%20the%20offense.ipynb) | How much does a penalty on the offense hurt its chance of scoring? |
| [NFL/penalties on the defense.ipynb](NFL/penalties%20on%20the%20defense.ipynb) | How much does a penalty on the defense help the offense score? |
| [NFL/best and worst drive events.ipynb](NFL/best%20and%20worst%20drive%20events.ipynb) | What are the best and worst things that can happen to a drive? |
| [NFL/when sacks and penalties happen.ipynb](NFL/when%20sacks%20and%20penalties%20happen.ipynb) | Do sacks and penalties cluster at certain points in the game or half? |
| Victory ranker: [college basketball](College%20Basketball/victory-ranker/README.md), [NFL](NFL/victory-ranker/README.md), [college football](College%20Football/victory-ranker/README.md) | Which wins were the most dominant, the hardest fought, or the hardest to explain, based on the lead throughout the game? |
| [scrape logos.ipynb](scrape%20logos.ipynb) | Setup: downloads the logos used in the charts and builds the team tables |

The NHL notebooks and the five NFL drive notebooks are saved here without their charts, because the charts show trademarked team logos. Run them to see the results. The victory rankers include their charts, findings and setup steps in their own folders.

## What the Pythagorean notebook found

Based on data through December 29, 2026. Past-season tests use the nine full 82-game seasons from 2015-16 to 2025-26.

- **Goals and results track closely.** Pythagorean expectation from goals has a 0.93 correlation with points percentage this season.
- **Gaps between goals and results don't last.** The most over- and underrated teams by goals were back to about average after game 41.
- **xG adds a modest hint about what comes next.** Among teams with weak records through 41 games, those with better xG went on to earn a points percentage about .061 higher than those with worse xG, after adjusting for their starting records. For middling teams it was .041. For strong teams there was no clear difference.
- **Most of what happens next is still unpredictable.** Adding xG to a team's record only slightly improves projections, and injuries, goalie changes and trades aren't included.

## What the NFL drive notebooks found

Based on 61,310 regular-season drives from 2016 through week 16 of 2026. Scoring means an offensive touchdown or a field goal. Changes are in percentage points, compared with the average play on the same down.

- **A sack is one of the worst things that can happen to a drive.** Drives score 24 points less often after one. Only intentional grounding, at 26 points, ranks lower, and the two are too close to separate.
- **Defensive pass interference is worth about as much as a 20-yard gain.** Drives score 23 points more often after it, and 22 points more often after a gain of 20 or more yards.
- **Offensive penalties cost less than sacks.** An accepted one lowers scoring by about 9 points. Accepted defensive penalties raise it by about 16.
- **Games start quietly.** Sacks and penalties are least common in the first minute. Defensive penalties rise in the last two minutes of each half, led by pass interference.
- **Declined penalties mostly reflect the play.** Teams usually decline when the play already went their way.
- **Bouncing back doesn't look like a team trait.** Within a season, differences in how teams respond to sacks and penalties are about what luck alone would produce.

These are frequencies, not proof of cause. They don't adjust for field position, score or team strength.

## Run it yourself

1. Install the packages:

   ```
   pip install -r requirements.txt
   ```

2. Run `scrape logos.ipynb` once to save the logos.
3. For the NHL notebooks only, go to [MoneyPuck's data page](https://moneypuck.com/data.htm), download the game-level file for all teams and all seasons, and save it as `NHL/data/all_teams.csv`. Both NHL notebooks use this one file. Please download it by hand, because MoneyPuck requires permission for automated downloads.
4. Open a notebook and run all cells. To update the NHL results later, replace the file and run it again. The NFL notebooks download their own data, about 230 MB the first time, and check for new games on every run. `NFL/refresh_notebooks.py` re-runs the five NFL drive notebooks, so they can refresh on a schedule.

## Website data

`NHL/output/pythagorean.json` holds the numbers behind the Pythagorean charts, for use on a website. The notebook writes it. `NHL/update_site_data.py` also rebuilds and pushes it, but only when `NHL/data/all_teams.csv` has been replaced, so it can run on a schedule.

## Data and credits

- **Goals and expected goals:** [MoneyPuck.com](https://moneypuck.com), free for non-commercial use with credit. The data isn't included in this repo.
- **NFL play-by-play:** [nflverse](https://github.com/nflverse/nflverse-data), licensed CC BY 4.0. The data isn't included in this repo.
- **College play-by-play:** ESPN data from [sportsdataverse](https://github.com/sportsdataverse/sportsdataverse-data), licensed CC BY 4.0. The raw files aren't included in this repo.
- **Shootout winners:** the NHL's public schedule, saved in `NHL/admin/shootout_winners.csv`.
- **Team details and logos:** ESPN's public endpoints, plus Wikipedia for the NHL conference logos. Logos are trademarks of their teams, schools and leagues, and aren't included in this repo.

This project isn't affiliated with or endorsed by any league, team or data provider.

## Next

**NHL goalie play:** how much of the gap between projected and actual results does goaltending explain? After that, injuries and other personnel decisions.
