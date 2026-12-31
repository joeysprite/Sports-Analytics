"""College football (FBS): load the data and convert the clock.

Source: ESPN play-by-play published by sportsdataverse, and the schedule from its
cfbfastR-data repository (both CC BY 4.0).
https://github.com/sportsdataverse/sportsdataverse-data
https://github.com/sportsdataverse/cfbfastR-data

The metric, quality checks and charts are shared with basketball and live in
College Basketball/victory-ranker. Run this through ranker.py there, or the notebook here.
"""
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from download import cached
from quality import check_scoring_plays, conference_table

SEASON = 2025
HERE = Path(__file__).parent
RAW = HERE / "data"
ADMIN = HERE.parent / "admin"
QUARTER = 15 * 60
REGULATION = 4 * QUARTER
MAJOR = {"ACC", "Big 12", "Big Ten", "SEC"}
MAX_DOUBT = 60  # seconds that a score's time may be off

SOURCES = {
    "plays": ("https://github.com/sportsdataverse/sportsdataverse-data/releases/download/source_espn_cfb_pbp/"
              f"play_by_play_{SEASON}.parquet"),
    "schedule": ("https://raw.githubusercontent.com/sportsdataverse/cfbfastR-data/main/schedules/parquet/"
                 f"cfb_schedules_{SEASON}.parquet"),
}
PLAY_COLUMNS = {"source_game_id": "game_id", "sequenceNumber": "order", "period.number": "quarter",
                "clock.displayValue": "clock", "homeScore": "home", "awayScore": "away", "scoringPlay": "scoring"}

SPORT = {
    "title": "FBS games, 2025 season (bowls and playoff included)",
    "credit": "Data: ESPN play-by-play via sportsdataverse (CC BY 4.0)",
    "output": HERE / "output",
    "logos": ADMIN,
    "regulation_minutes": 60,
    "breaks": [15, 30, 45],
    "breaks_label": "quarters",
    "max_gap": None,  # many clocks stick between scores, so check() looks at the scores instead
    "scatter": {"floor": -40, "note_y": 12.5, "zoom_x": (0, 9), "zoom_y": (-12.5, -4.6),
                "zoom_xticks": range(0, 10), "zoom_yticks": [-10, -5],
                # One label position per win, in ranking order
                "dominant_labels": [(-28, 10), (-10, 30), (0, 30), (-10, 30), (-4, 30),
                                    (-32, 8), (32, -10), (8, -30), (24, -26), (-30, -18)],
                "zoom_labels": [(32, -8), (-32, 8), (-32, 0), (32, 0), (-32, -14),
                                (-32, 0), (32, -12), (32, 22), (-32, -6), (-32, 8)]},
}


def elapsed_seconds(quarter, clock):
    minutes, seconds = clock.split(":")
    left = min(int(minutes) * 60 + int(seconds), QUARTER)
    return quarter * QUARTER - left


def split_overtime(plays):
    """Separate regulation from overtime, which has no clock.

    plays is a list of (quarter, clock, home score, away score, is a scoring play).
    Returns (regulation rows, last overtime score or None, quarters seen). Each row is
    (elapsed, home, away, scoring, quarter).
    """
    rows = [(elapsed_seconds(quarter, clock), home, away, scoring, quarter)
            for quarter, clock, home, away, scoring in plays if quarter <= 4]
    overtime = [(home, away) for quarter, _, home, away, scoring in plays if quarter > 4 and scoring]
    return rows, overtime[-1] if overtime else None, {play[0] for play in plays}


def check(game):
    """Quality checks for this sport. Called by ranker.py."""
    return check_scoring_plays(game["rows"], (game["home_score"], game["away_score"]), game["overtime"],
                               game["overtime_score"], game["quarters"], REGULATION, MAX_DOUBT)


def load_plays(game_ids):
    """Plays of the given games in order, reading only the columns needed."""
    file = pq.ParquetFile(cached(SOURCES["plays"], f"espn_play_by_play_{SEASON}.parquet", RAW))
    parts = []
    for i in range(file.num_row_groups):
        part = file.read_row_group(i, columns=list(PLAY_COLUMNS)).to_pandas().rename(columns=PLAY_COLUMNS)
        for column in ("game_id", "order", "quarter", "home", "away"):
            part[column] = pd.to_numeric(part[column]).astype("int32")
        parts.append(part[part["game_id"].isin(game_ids)])
    return pd.concat(parts).sort_values(["game_id", "quarter", "order"], kind="stable")


def load_season():
    """Return (iterator of games, counts). See ranker.py for what a game contains."""
    schedule = pd.read_parquet(cached(SOURCES["schedule"], folder=RAW))
    completed = schedule[schedule["completed"]]
    fbs = (completed["home_division"] == "fbs") & (completed["away_division"] == "fbs")
    scope = {"scheduled": len(schedule), "not_played": len(schedule) - len(completed),
             "non_fbs": int((~fbs).sum()), "in_scope": int(fbs.sum())}
    return _games(completed[fbs].set_index("game_id").sort_index()), scope


def _games(schedule):
    by_game = dict(list(load_plays(set(schedule.index)).groupby("game_id")))
    abbreviations = pd.read_csv(ADMIN / "team_logos.csv").set_index("espn_id")["team_abbr"]
    # Start times are in UTC, where a night game falls on the next day
    dates = pd.to_datetime(schedule["start_date"], utc=True).dt.tz_convert("America/New_York").dt.date.astype(str)

    for game_id, info in schedule.iterrows():
        plays = by_game.get(game_id)
        columns = ["quarter", "clock", "home", "away", "scoring"]
        raw = [] if plays is None else list(plays[columns].itertuples(index=False, name=None))
        rows, overtime_score, quarters = split_overtime(raw)
        sides = {}
        for side in ("home", "away"):
            team_id = int(info[f"{side}_id"])
            sides.update({side: info[f"{side}_team"], f"{side}_score": int(info[f"{side}_points"]),
                          f"{side}_conference": info[f"{side}_conference"],
                          f"{side}_abbr": abbreviations.get(team_id, info[f"{side}_team"]), f"{side}_id": team_id})
        yield {"game_id": game_id, "date": dates[game_id], **sides, "rows": rows, "quarters": quarters,
               "overtime": max(quarters, default=4) > 4, "overtime_score": overtime_score,
               "seconds_played": REGULATION, "neutral_site": bool(info["neutral_site"]),
               "event": info["notes"] or f"Week {info['week']}"}


def exclusions_by_conference(season):
    """Share of each conference's games excluded. A game counts once for each team in it."""
    return conference_table(season, lambda name: name in MAJOR)
