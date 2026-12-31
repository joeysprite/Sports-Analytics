"""Score every game in a season, rank the wins and save the tables. Works for any sport.

    python ranker.py mbb      men's college basketball
    python ranker.py nfl      NFL
    python ranker.py cfb      college football (FBS)

Each sport has a loader module with:

SPORT          labels, output folder, gap limit and chart settings
load_season()  returns (games, counts). Each game is a dict with game_id, date,
               home/away (name, _score, _conference, _abbr, _id), rows (see
               quality.py), periods, overtime, seconds_played, neutral_site and
               event. official_first_period is optional.
check(game)    optional: replaces quality.check_game for this sport
"""
import importlib
import sys
from pathlib import Path

import pandas as pd

from lead_metric import score_control
from quality import check_game, longest_gap

# The football loaders live in their own folders
for folder in ("NFL", "College Football"):
    sys.path.append(str(Path(__file__).resolve().parents[2] / folder / "victory-ranker"))

# Games excluded only for one of these can still be scored, to show what was left out
TIMING = {"gap with no plays", "score time in doubt"}


def score_season(loader):
    """Check and score every game. Returns a dict of tables."""
    games, scope = loader.load_season()
    max_gap = loader.SPORT["max_gap"]
    results, excluded, repaired, steps_by_game = [], [], [], {}
    first_period = {"checked": 0, "matched": 0}

    for game in games:
        rows, seconds = game["rows"], game["seconds_played"]
        final = (game["home_score"], game["away_score"])
        if hasattr(loader, "check"):
            steps, repairs, reasons = loader.check(game)
        else:
            steps, repairs, reasons = check_game(rows, final, game["periods"], seconds, max_gap)
        gap = longest_gap(sorted(row[0] for row in rows), seconds) if rows else None
        control = None
        if set(reasons) <= TIMING:
            times, home, away = zip(*steps)
            control = score_control(times, home, away, *final, seconds)

        base = {key: game[key] for key in ("game_id", "date", "home", "away", "home_score", "away_score",
                                           "home_conference", "away_conference")}
        if reasons:
            # For games excluded only for timing, record what the metric would have been
            excluded.append({**base, "main_reason": reasons[0], "all_reasons": "; ".join(reasons),
                             "longest_gap": gap, "avg_lead_if_kept": control.avg_lead if control else None,
                             "avg_gap_if_kept": control.avg_gap if control else None})
            continue
        repaired.extend({**base, **repair} for repair in repairs)

        # Independent check, where the source has it: our score after one period against the official one
        if "official_first_period" in game:
            ours = [row[1:3] for row in rows if row[4] == 1][-1]
            first_period["checked"] += 1
            first_period["matched"] += ours == game["official_first_period"]

        w, l = ("home", "away") if control.winner == "home" else ("away", "home")
        results.append({
            "game_id": game["game_id"], "date": game["date"], "winner": game[w], "loser": game[l],
            "final_score": f"{game[f'{w}_score']}-{game[f'{l}_score']}",
            "final_margin": game[f"{w}_score"] - game[f"{l}_score"],
            "control_total": control.control_total, "avg_lead": control.avg_lead, "avg_gap": control.avg_gap,
            "overtime": game["overtime"], "neutral_site": game["neutral_site"],
            "winner_conference": game[f"{w}_conference"], "loser_conference": game[f"{l}_conference"],
            "winner_abbr": game[f"{w}_abbr"], "loser_abbr": game[f"{l}_abbr"],
            "winner_id": game[f"{w}_id"], "loser_id": game[f"{l}_id"],
            "winner_at": "neutral" if game["neutral_site"] else w,
            "seconds_played": seconds, "longest_gap": gap, "score_repaired": bool(repairs),
            "event": game["event"],
        })
        # (elapsed, winner's score, loser's score), for the charts
        steps_by_game[game["game_id"]] = [(t, h, a) if w == "home" else (t, a, h) for t, h, a in steps]

    table = pd.DataFrame(results)
    # Tied games share the average of their ranks: 1 = most dominant, or largest margin
    table["avg_lead_rank"] = table["avg_lead"].rank(ascending=False)
    table["margin_rank"] = table["final_margin"].rank(ascending=False)
    table["rank_difference"] = table["margin_rank"] - table["avg_lead_rank"]
    table = table.sort_values(["avg_lead", "game_id"], ascending=[False, True]).reset_index(drop=True)
    assert len(table) + len(excluded) == scope["in_scope"]
    columns = ["game_id", "date", "home", "away", "home_score", "away_score", "home_conference", "away_conference"]
    return {
        "sport": loader.SPORT, "games": table, "scope": scope, "first_period": first_period,
        "steps": steps_by_game,
        "excluded": pd.DataFrame(excluded, columns=columns + ["main_reason", "all_reasons", "longest_gap",
                                                              "avg_lead_if_kept", "avg_gap_if_kept"]).sort_values("game_id"),
        "repaired": pd.DataFrame(repaired, columns=columns + ["elapsed", "last_score", "score_used"]),
    }


def rankings(games, top=25, disagreements=15):
    size = games["rank_difference"].abs()
    return {
        "dominant": games.head(top),
        "how_did_they_win": games.sort_values(["avg_lead", "game_id"]).head(top),
        "disagreements": games.loc[size.sort_values(ascending=False, kind="stable").index].head(disagreements),
        "hardest_fought": games.sort_values(["avg_gap", "game_id"]).head(top),
    }


def score_timelines(steps_by_game):
    """Every score change in every ranked game, winner's score first. game_report.py reads this."""
    rows = []
    for game_id, steps in steps_by_game.items():
        score_at = {0: (0, 0), **{t: (won, lost) for t, won, lost in steps}}
        previous = None
        for t, score in score_at.items():
            if score != previous:
                rows.append((str(game_id), t, *score))
                previous = score
    table = pd.DataFrame(rows, columns=["game_id", "elapsed", "winner_score", "loser_score"])
    return table.astype({"elapsed": "int32", "winner_score": "int16", "loser_score": "int16"})


def rankings_page(season, lists, top=10):
    """The three rankings on one page, as Markdown."""
    sections = [
        ("Most dominant wins", "dominant", "avg_lead",
         "The winner's lead, averaged over the game. Highest first."),
        ("Hardest-fought wins", "hardest_fought", "avg_gap",
         "How far apart the teams were on average, no matter who was ahead. Lowest first."),
        ("How did they win that?", "how_did_they_win", "avg_lead",
         "The winner's average lead again, but lowest first: these teams spent most of the game behind and still won. "
         "It measures how far behind they were, not their odds of winning."),
    ]
    lines = ["# Rankings", "", f"{len(season['games']):,} {season['sport']['title']}. The top {top} of each list. "
             "The top 25 are in the CSV files next to this page.", ""]
    for title, name, column, meaning in sections:
        label, sign = ("Average lead", "+") if column == "avg_lead" else ("Average gap", "")
        lines += [f"## {title}", "", meaning, "", f"| | Win | Date | {label} | Game number |", "|---|---|---|---|---|"]
        for place, game in enumerate(lists[name].head(top).itertuples(), 1):
            overtime = " (OT)" if game.overtime else ""
            lines.append(f"| {place} | {game.winner} {game.final_score} {game.loser}{overtime} | {game.date} "
                         f"| {getattr(game, column):{sign}.1f} | {game.game_id} |")
        lines += ["", f"![Number 1: {title}](scores_{name}.png)", ""]
    return "\n".join([*lines, f"{season['sport']['credit']}.", ""])


def save_tables(season, extra=None):
    """Save every table as a CSV. `extra` is a dict of more tables to save, by name."""
    output = season["sport"]["output"]
    output.mkdir(parents=True, exist_ok=True)
    lists = rankings(season["games"])
    tables = {
        "games": season["games"], "excluded_games": season["excluded"], "repaired_scores": season["repaired"],
        "top25_dominant": lists["dominant"], "top25_how_did_they_win": lists["how_did_they_win"],
        "top15_rank_disagreements": lists["disagreements"], "top25_hardest_fought": lists["hardest_fought"],
        **(extra or {}),
    }
    for name, table in tables.items():
        table.to_csv(output / f"{name}.csv", index=False, float_format="%.4f", encoding="utf-8")
    score_timelines(season["steps"]).to_parquet(output / "score_timelines.parquet", index=False)
    (output / "rankings.md").write_text(rankings_page(season, lists), encoding="utf-8")
    return lists


def run(sport):
    """Score a season and save everything. Returns (season, lists)."""
    import charts

    loader = importlib.import_module(f"{sport}_loader")
    season = score_season(loader)
    extra = {}
    if hasattr(loader, "exclusions_by_conference"):
        extra["exclusions_by_conference"] = loader.exclusions_by_conference(season)
    lists = save_tables(season, extra)
    charts.save_all(season, lists)
    return season, lists


if __name__ == "__main__":
    season, _ = run(sys.argv[1] if len(sys.argv) > 1 else "mbb")
    print(season["scope"], season["first_period"])
    print(f"{len(season['games'])} games ranked, {len(season['excluded'])} excluded")
