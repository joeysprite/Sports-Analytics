"""Shared by the NFL notebooks: keeps the play-by-play files up to date and turns plays into drives.

Data: nflverse (https://github.com/nflverse/nflverse-data), CC BY 4.0.
"""
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests

FOLDER = Path(__file__).parent
DATA = FOLDER / "data"
VERSIONS = DATA / "versions.json"
RELEASE = "https://api.github.com/repos/nflverse/nflverse-data/releases/tags/pbp"

DRIVE = ["game_id", "fixed_drive"]
COLUMNS = DRIVE + [
    "play_id", "season", "season_type", "week", "home_team", "away_team", "posteam", "defteam", "play_type",
    "down", "ydstogo", "sack", "touchdown", "td_team", "extra_point_result", "two_point_conv_result",
    "field_goal_result", "fixed_drive_result", "div_game"]
TEXT = ["season_type", "home_team", "away_team", "posteam", "defteam", "play_type", "td_team",
        "extra_point_result", "two_point_conv_result", "field_goal_result", "fixed_drive_result"]
ROUNDS = ["Wild card", "Divisional", "Conference championship", "Super Bowl"]


def update_data(first_season):
    """Download any season that is missing or has changed. Returns the seasons available.

    If the check fails, for example with no internet, the saved files are used instead.
    """
    DATA.mkdir(exist_ok=True)
    versions = json.loads(VERSIONS.read_text()) if VERSIONS.exists() else {}
    try:
        response = requests.get(RELEASE, timeout=30)
        response.raise_for_status()
        for asset in response.json()["assets"]:
            name = asset["name"]
            year = name[len("play_by_play_"):-len(".parquet")]
            if not (name.endswith(".parquet") and year.isdigit() and int(year) >= first_season):
                continue
            path = DATA / name
            same_size = path.exists() and path.stat().st_size == asset["size"]
            if not same_size or versions.get(name, asset["updated_at"]) != asset["updated_at"]:
                print(f"Downloading {year}")
                file = requests.get(asset["browser_download_url"], timeout=(10, 180))
                file.raise_for_status()
                partial = path.with_suffix(".partial")  # so a dropped download can't replace a good file
                partial.write_bytes(file.content)
                partial.replace(path)
            versions[name] = asset["updated_at"]
            VERSIONS.write_text(json.dumps(versions, indent=1, sort_keys=True))
    except requests.RequestException as error:
        print(f"Couldn't check for new data, so using the saved files. ({type(error).__name__})")
    seasons = sorted(int(path.stem[-4:]) for path in DATA.glob("play_by_play_*.parquet"))
    seasons = [season for season in seasons if season >= first_season]
    if not seasons:
        raise FileNotFoundError("No saved data. Connect to the internet and run this again.")
    return seasons


def load_plays(first_season, extra_columns=()):
    """Every play since first_season, after checking for new data."""
    columns = COLUMNS + [column for column in extra_columns if column not in COLUMNS]
    seasons = update_data(first_season)
    tables = [pq.read_table(DATA / f"play_by_play_{season}.parquet", columns=columns) for season in seasons]
    # Storing repeated text as categories keeps ten-plus seasons small enough for a laptop
    return pa.concat_tables(tables, promote=True).to_pandas(categories=TEXT)


def scrimmage_snaps(plays):
    """Runs and passes that counted. Leaves out kneels, spikes, two-point tries and plays wiped out by penalties."""
    return plays[plays["play_type"].isin(["run", "pass"]) & plays["down"].notna()]


def counted_plays(plays):
    """Every run, pass, punt and field goal try that counted."""
    return plays[plays["play_type"].isin(["run", "pass", "punt", "field_goal"]) & plays["down"].notna()]


def build_drives(plays):
    """One row per drive with at least one run or pass, and how it ended.

    td and fg count points scored by the offense only. A return touchdown, or a muffed punt recovered in the
    end zone, isn't an offensive score.
    """
    snaps = scrimmage_snaps(plays)
    groups = snaps.groupby(DRIVE)
    details = ["season", "season_type", "week", "home_team", "away_team", "posteam", "defteam", "div_game"]
    drives = snaps.drop_duplicates(DRIVE).set_index(DRIVE)[details].sort_index()  # from the first snap of each drive
    drives = drives.rename(columns={"posteam": "offense", "defteam": "defense"}).astype({"offense": str, "defense": str})
    drives["snaps"] = groups.size()
    drives["sacks"] = groups["sack"].sum().astype(int)
    drives["result"] = plays.drop_duplicates(DRIVE).set_index(DRIVE)["fixed_drive_result"].reindex(drives.index)

    scores = snaps[(snaps["touchdown"] == 1) & (snaps["td_team"].astype(str) == snaps["posteam"].astype(str))]
    drives["td"] = drives.index.isin(scores.set_index(DRIVE).index)
    kicks = plays[plays["field_goal_result"] == "made"]
    drives["fg"] = drives.index.isin(kicks.set_index(DRIVE).index)
    drives["scored"] = drives["td"] | drives["fg"]

    extra = ((plays["extra_point_result"] == "good") * 1 + (plays["two_point_conv_result"] == "success") * 2)
    extra = extra.groupby([plays[column] for column in DRIVE]).sum().reindex(drives.index)
    drives["points"] = drives["td"] * (6 + extra) + drives["fg"] * 3

    teams = pd.read_csv(FOLDER / "admin" / "team_logos.csv").set_index("nflverse_abbr")["conference"]
    same_conference = drives["offense"].map(teams) == drives["defense"].map(teams)
    drives["opponent"] = "Other conference"
    drives.loc[same_conference, "opponent"] = "Same conference, other division"
    drives.loc[drives["div_game"] == 1, "opponent"] = "Division"

    regular_weeks = drives["season"].map(lambda season: 17 if season < 2021 else 18)
    drives["round"] = (drives["week"] - regular_weeks).map(dict(enumerate(ROUNDS, start=1)))
    return drives.reset_index()


# "PENALTY on KC-72-E.Fisher, False Start, 5 yards, enforced at..." or "Penalty on KC-..., Offensive Holding, declined."
PENALTY = r"(?i:penalty on) (?P<team>[A-Z]{2,3})(?:-[^,]*?)?, (?P<type>.+?), (?P<outcome>(?i:declined|offsetting)|-?\d+ yards?)"


PENALTY_COLUMNS = ["desc", "interception", "fumble_lost"]  # extra columns find_penalties needs


def find_penalties(plays):
    """One row per penalty during a drive, read from the play descriptions. Needs load_plays(..., PENALTY_COLUMNS).

    The play-by-play flags accepted penalties but not declined ones, so both are read from the text.
    Leaves out offsetting penalties, kickoffs, extra points, and punts and field goals that counted, because the
    drive is over by then. A penalty that wipes out a punt or field goal is kept, because the drive can continue.
    Also leaves out accepted penalties on a touchdown or turnover that stood. Accepting a foul from before the score
    or turnover would have wiped out the play, so these came too late to affect the drive.
    """
    during = plays[plays["down"].notna() & ~plays["play_type"].isin(["punt", "field_goal", "kickoff"])]
    # A plain loop, because pandas' text search needs far more memory across this many plays
    mentions = [isinstance(text, str) and "penalty on" in text.lower() for text in during["desc"]]
    during = during[mentions]
    text = during["desc"]
    text = text.str.split("REVERSED").str[-1]  # after a replay reversal, only the corrected play counts
    found = text.str.extractall(PENALTY).reset_index(level=1, drop=True)
    found["outcome"] = found["outcome"].str.lower().where(found["outcome"].str.lower().isin(["declined", "offsetting"]), "accepted")
    found = found[found["outcome"] != "offsetting"]
    found["type"] = found["type"].str.replace(r" \(.*\)", "", regex=True).str.strip()

    penalties = found.join(during[DRIVE + ["play_id", "posteam", "defteam", "down", "ydstogo", "touchdown", "td_team", "play_type", "interception", "fumble_lost"]])
    ended = (penalties["touchdown"] == 1) | (penalties["interception"] == 1) | (penalties["fumble_lost"] == 1)
    ended &= penalties["play_type"].isin(["run", "pass"])
    penalties = penalties[~(ended & (penalties["outcome"] == "accepted"))].copy()
    offense, defense = penalties["posteam"].astype(str), penalties["defteam"].astype(str)
    penalties["side"] = "neither"
    penalties.loc[penalties["team"] == offense, "side"] = "offense"
    penalties.loc[penalties["team"] == defense, "side"] = "defense"
    penalties["on_touchdown"] = (penalties["touchdown"] == 1) & (penalties["td_team"].astype(str) == offense)
    return penalties.reset_index(drop=True)
