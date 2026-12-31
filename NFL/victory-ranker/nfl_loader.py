"""NFL: load the data and convert the clock.

Source: nflverse play-by-play and schedules (CC BY 4.0).
https://github.com/nflverse/nflverse-data

The metric, quality checks and charts are shared with basketball and live in
College Basketball/victory-ranker. Run this through ranker.py there, or the notebook here.
"""
from pathlib import Path

import pandas as pd

from download import cached

SEASON = 2025
HERE = Path(__file__).parent
QUARTER = 15 * 60
OVERTIME = {"REG": 10 * 60, "POST": 15 * 60}  # length of an overtime period

RELEASES = "https://github.com/nflverse/nflverse-data/releases/download"
SOURCES = {
    "plays": (f"{RELEASES}/pbp/play_by_play_{SEASON}.parquet", f"nfl_play_by_play_{SEASON}.parquet"),
    "schedule": (f"{RELEASES}/schedules/games.csv", "nfl_games.csv"),
}
RAW = HERE / "data"
ADMIN = HERE.parent / "admin"
ROUNDS = {"WC": "Wild Card", "DIV": "Divisional", "CON": "Conference Championship", "SB": "Super Bowl"}

SPORT = {
    "title": "NFL games, 2025 season (playoffs included)",
    "credit": "Data: nflverse play-by-play (CC BY 4.0)",
    "output": HERE / "output",
    "logos": ADMIN,
    "regulation_minutes": 60,
    "breaks": [15, 30, 45],
    "breaks_label": "quarters",
    # Football's clock runs between plays: 40 seconds of play clock plus the play itself. The longest
    # gap in a typical game is 50 seconds. 90 is two play clocks and a 10-second play.
    "max_gap": 90,
    "scatter": {"floor": -36, "note_y": 7.5, "zoom_x": (0, 8), "zoom_y": (-11.8, -4.5),
                "zoom_xticks": range(0, 9), "zoom_yticks": [-10, -5],
                # One label position per win, in ranking order
                "dominant_labels": [(-28, 10), (-28, 10), (30, -8), (-28, 10), (28, 8),
                                    (-28, 14), (-30, -16), (30, -14), (2, 28), (10, 26)],
                "zoom_labels": [(-32, -6), (-32, 8), (34, 0), (-32, 6), (-32, 0),
                                (-32, -10), (32, 8), (32, 0), (32, -8), (-32, 0)]},
}


def elapsed_seconds(quarter, seconds_left, season_type="REG"):
    length = QUARTER if quarter <= 4 else OVERTIME[season_type]
    start = (quarter - 1) * QUARTER if quarter <= 4 else 4 * QUARTER + (quarter - 5) * OVERTIME[season_type]
    return start + length - min(max(seconds_left, 0), length)


def game_rows(plays):
    """Turn plays into (elapsed, home, away, points, quarter) rows.

    The clock on a play is the time it *started*, but the score beside it is the
    score *after* it. A touchdown on a play starting at 14:26 may be scored at
    14:20. The next row's clock shows when the play ended, so each score is moved
    to the row after it. The last row is always END GAME, where nothing is scored.

    plays is a list of (quarter, seconds left, home score, away score, season type).
    """
    rows, before, earlier = [], (0, 0), (0, 0)
    for quarter, left, home, away, season_type in plays:
        points = sum(before) - sum(earlier)
        rows.append((elapsed_seconds(quarter, left, season_type), *before, points, quarter))
        earlier, before = before, (home, away)
    if plays and before != earlier:
        raise ValueError("the last row changes the score")
    return rows


def load_season():
    """Return (iterator of games, counts). See ranker.py for what a game contains."""
    schedule = pd.read_csv(cached(*SOURCES["schedule"], RAW), usecols=[
        "game_id", "season", "game_type", "week", "gameday", "home_team", "away_team",
        "home_score", "away_score", "location", "overtime"])
    schedule = schedule[schedule["season"] == SEASON].set_index("game_id").sort_index()
    played = schedule[schedule["home_score"].notna()]
    ties = played["home_score"] == played["away_score"]
    scope = {"scheduled": len(schedule), "not_played": len(schedule) - len(played),
             "ties": int(ties.sum()), "in_scope": int((~ties).sum())}
    return _games(played[~ties]), scope


def _games(schedule):
    columns = ["game_id", "season_type", "qtr", "quarter_seconds_remaining", "total_home_score",
               "total_away_score", "order_sequence"]
    plays = pd.read_parquet(cached(*SOURCES["plays"], RAW), columns=columns)
    # Rows without a clock are comments, such as a lightning delay
    plays = plays[plays["quarter_seconds_remaining"].notna()]
    plays = plays.sort_values(["game_id", "order_sequence"], kind="stable")
    by_game = dict(list(plays.groupby("game_id")))
    teams = pd.read_csv(ADMIN / "team_logos.csv").set_index("nflverse_abbr")

    for game_id, info in schedule.iterrows():
        game = by_game.get(game_id)
        raw = [] if game is None else list(zip(
            game["qtr"].astype(int), game["quarter_seconds_remaining"].astype(int),
            game["total_home_score"].astype(int), game["total_away_score"].astype(int), game["season_type"]))
        rows = game_rows(raw)
        periods = 5 if info["overtime"] == 1 else 4
        # In overtime, the last row's clock shows how much was actually played
        seconds = 4 * QUARTER if periods == 4 or not rows else rows[-1][0]
        sides = {}
        for side in ("home", "away"):
            team = teams.loc[info[f"{side}_team"]]
            sides.update({side: team["team_name"], f"{side}_score": int(info[f"{side}_score"]),
                          f"{side}_conference": team["division"], f"{side}_abbr": info[f"{side}_team"],
                          f"{side}_id": int(team["espn_id"])})
        yield {"game_id": game_id, "date": info["gameday"], **sides, "rows": rows, "periods": periods,
               "overtime": periods > 4, "seconds_played": seconds, "neutral_site": info["location"] == "Neutral",
               "event": ROUNDS.get(info["game_type"], f"Week {info['week']}")}
