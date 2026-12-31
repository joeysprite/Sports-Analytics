# Sports Analytics

Notebooks that look for the story behind the standings. The analysis so far covers the NHL, and team and conference logo tables are ready for the NFL, NBA, MLB, and college football and basketball.

## Notebooks

| Notebook | Question |
|---|---|
| [NHL/pythagorean expectation.ipynb](NHL/pythagorean%20expectation.ipynb) | Which teams have better or worse results than their goals and expected goals (xG) suggest, and does it last? |
| [NHL/goals above expected.ipynb](NHL/goals%20above%20expected.ipynb) | Which teams score more, or allow fewer, goals than their shots would predict? |
| [scrape logos.ipynb](scrape%20logos.ipynb) | Setup: downloads the logos used in the charts and builds the team tables |

The notebooks are saved here without their charts, because the charts show trademarked team logos. Run them to see the results.

## What the Pythagorean notebook found

Based on data through December 29, 2026. Past-season tests use the nine full 82-game seasons from 2015-16 to 2025-26.

- **Goals and results track closely.** Pythagorean expectation from goals has a 0.93 correlation with points percentage this season.
- **Gaps between goals and results don't last.** The most over- and underrated teams by goals were back to about average after game 41.
- **xG adds a modest hint about what comes next.** Among teams with weak records through 41 games, those with better xG went on to earn a points percentage about .061 higher than those with worse xG, after adjusting for their starting records. For middling teams it was .041. For strong teams there was no clear difference.
- **Most of what happens next is still unpredictable.** Adding xG to a team's record only slightly improves projections, and injuries, goalie changes and trades aren't included.

## Run it yourself

1. Install the packages:

   ```
   pip install -r requirements.txt
   ```

2. Run `scrape logos.ipynb` once to save the logos.
3. Go to [MoneyPuck's data page](https://moneypuck.com/data.htm), download the game-level file for all teams and all seasons, and save it as `NHL/data/all_teams.csv`. Both NHL notebooks use this one file. Please download it by hand, because MoneyPuck requires permission for automated downloads.
4. Open a notebook and run all cells. To update the results later, replace the file and run it again.

## Data and credits

- **Goals and expected goals:** [MoneyPuck.com](https://moneypuck.com), free for non-commercial use with credit. The data isn't included in this repo.
- **Shootout winners:** the NHL's public schedule, saved in `NHL/admin/shootout_winners.csv`.
- **Team details and logos:** ESPN's public endpoints, plus Wikipedia for the NHL conference logos. Logos are trademarks of their teams, schools and leagues, and aren't included in this repo.

This project isn't affiliated with or endorsed by any league, team or data provider.

## Next

Goalie play: how much of the gap between projected and actual results does goaltending explain? After that, injuries and other personnel decisions.
