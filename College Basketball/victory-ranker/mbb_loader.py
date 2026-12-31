"""Men's college basketball: load the data and convert the clock.

Source: ESPN play-by-play published by sportsdataverse (CC BY 4.0), the data
behind the R package hoopR. https://github.com/sportsdataverse/sportsdataverse-data
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from download import cached

SEASON = 2026  # sportsdataverse names a season by its ending year: 2026 = 2025-26
HERE = Path(__file__).parent
HALF, OVERTIME = 20 * 60, 5 * 60

RELEASES = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download"
SOURCES = {
    "plays": f"{RELEASES}/espn_mens_college_basketball_pbp/play_by_play_{SEASON}.parquet",
    "schedule": f"{RELEASES}/espn_mens_college_basketball_schedules/mbb_schedule_{SEASON}.parquet",
}
# Read only these columns, in small types: the full file has 164 columns and 2.9 million rows
PLAY_COLUMNS = {
    "game_id": "int32", "order_index": "int32", "period_number": "int8",
    "clock_minutes": "int16", "clock_seconds": "int16", "home_score": "int16",
    "away_score": "int16", "scoring_play": "bool", "score_value": "int8",
}

SPORT = {
    "title": "Division I men's games, 2025-26",
    "credit": "Data: ESPN play-by-play via sportsdataverse (CC BY 4.0)",
    "output": HERE / "output",
    "logos": HERE.parent / "admin",
    "regulation_minutes": 40,
    "breaks": [20],
    "breaks_label": "halftime",
    "max_gap": 60,  # two full shot clocks
    "scatter": {"floor": -38, "note_y": 12.5, "zoom_x": (0, 7.6), "zoom_y": (-16.6, -6.8),
                "zoom_xticks": range(0, 8), "zoom_yticks": [-15, -10],
                # One label position per win, in ranking order
                "dominant_labels": [(-28, 10), (-28, 10), (-28, 10), (-28, 10), (-28, 10),
                                    (-28, 10), (-44, 0), (-30, -32), (30, 0), (28, -32)],
                "zoom_labels": [(-31, 20), (31, -20), (-31, -18), (31, 22)]},
}


# ---------------------------------------------------------------- clock

def period_start(period):
    """Elapsed seconds at the start of a period (1-2 are halves, 3+ are overtimes)."""
    return (period - 1) * HALF if period <= 2 else 2 * HALF + (period - 3) * OVERTIME


def period_length(period):
    return HALF if period <= 2 else OVERTIME


def game_length(periods):
    return period_start(periods) + period_length(periods)


def elapsed_seconds(period, seconds_left):
    """Elapsed game time. A clock reading outside the period is moved to its nearest end."""
    length = period_length(period)
    return period_start(period) + length - min(max(seconds_left, 0), length)


# ---------------------------------------------------------------- loading

def load_schedule():
    """Completed games between two Division I teams, plus a count of what was left out.

    ESPN gives a conference to Division I teams only, so a missing conference
    identifies a non-Division I team.
    """
    games = pd.read_parquet(cached(SOURCES["schedule"]))
    completed = games[games["status_type_completed"]]
    division_1 = completed["home_conference_id"].notna() & completed["away_conference_id"].notna()
    scope = {"scheduled": len(games), "not_played": len(games) - len(completed),
             "non_division_1": int((~division_1).sum()), "in_scope": int(division_1.sum())}
    return completed[division_1].set_index("game_id").sort_index(), scope


def load_plays():
    """Every play as a dict of arrays, sorted by game and play order.

    Uses sportsdataverse's order_index. ESPN's own sequence_number is out of
    order in most games.
    """
    file = pq.ParquetFile(cached(SOURCES["plays"]))
    plays = {}
    for column, dtype in PLAY_COLUMNS.items():
        parts = [np.asarray(file.read_row_group(i, columns=[column]).column(0)).astype(dtype)
                 for i in range(file.num_row_groups)]
        plays[column] = np.concatenate(parts)
    assert plays["order_index"].max() < 10_000
    order = np.argsort(plays["game_id"].astype("int64") * 10_000 + plays["order_index"], kind="stable")
    return {column: values[order] for column, values in plays.items()}


def iter_rows(plays):
    """Yield (game_id, rows). See quality.py for what a row contains."""
    ids = plays["game_id"]
    starts = np.r_[0, np.flatnonzero(np.diff(ids)) + 1]
    for start, end in zip(starts, np.r_[starts[1:], len(ids)]):
        part = {column: values[start:end].tolist() for column, values in plays.items()}
        left = [60 * m + s for m, s in zip(part["clock_minutes"], part["clock_seconds"])]
        points = [v if made else 0 for made, v in zip(part["scoring_play"], part["score_value"])]
        elapsed = [elapsed_seconds(p, s) for p, s in zip(part["period_number"], left)]
        yield int(ids[start]), list(zip(elapsed, part["home_score"], part["away_score"],
                                        points, part["period_number"]))


def first_period_score(line_scores):
    """The schedule stores period scores as text, such as "[{'period': 1.0, 'value': 33.0} ...]"."""
    return int(float(re.search(r"'value': ([\d.]+)", str(line_scores)).group(1)))


def load_season():
    """Return (iterator of games, counts). See ranker.py for what a game contains."""
    schedule, scope = load_schedule()
    return _games(schedule), scope


def _games(schedule):
    names = pd.read_csv(HERE / "conferences_2025_26.csv").set_index("conference_id")["conference"]

    def describe(game_id, rows):
        info = schedule.loc[game_id]
        periods = int(info["status_period"])
        sides = {}
        for side in ("home", "away"):
            sides.update({side: info[f"{side}_location"], f"{side}_score": int(info[f"{side}_score"]),
                          f"{side}_conference": names[int(info[f"{side}_conference_id"])],
                          f"{side}_abbr": info[f"{side}_abbreviation"], f"{side}_id": int(info[f"{side}_id"])})
        return {"game_id": game_id, "date": str(info["game_date"]), **sides, "rows": rows, "periods": periods,
                "overtime": periods > 2, "seconds_played": game_length(periods),
                "neutral_site": bool(info["neutral_site"]), "event": info["notes_headline"] or "",
                "official_first_period": tuple(first_period_score(info[f"{side}_linescores"])
                                               for side in ("home", "away"))}

    in_scope, seen = set(schedule.index), set()
    for game_id, rows in iter_rows(load_plays()):
        if game_id in in_scope:
            seen.add(game_id)
            yield describe(game_id, rows)
    for game_id in sorted(in_scope - seen):
        yield describe(game_id, [])


def exclusions_by_conference(season):
    """Share of each conference's games excluded. A game counts once for each team in it."""
    games, excluded = season["games"], season["excluded"]
    kept = pd.concat([games["winner_conference"], games["loser_conference"]]).value_counts()
    lost = pd.concat([excluded["home_conference"], excluded["away_conference"]]).value_counts()
    table = pd.DataFrame({"kept": kept, "excluded": lost}).fillna(0).astype(int)
    table["excluded_pct"] = 100 * table["excluded"] / (table["kept"] + table["excluded"])
    major = pd.read_csv(HERE / "conferences_2025_26.csv").set_index("conference")["major"]
    table.insert(0, "group", ["Major" if major[name] else "Other" for name in table.index])
    return table.rename_axis("conference").sort_values("excluded_pct", ascending=False).reset_index()
