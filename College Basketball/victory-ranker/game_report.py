"""Everything needed to write about one game: both charts, the key facts and every score.

    python game_report.py nfl 2025_03_ARI_SF             one game, by its number
    python game_report.py mbb --find Duquesne            list a team's games and their numbers
    python game_report.py mbb --find Duquesne 2026-03-07 the same, on one date

Reads the results stored by ranker.py, so it doesn't download or score anything.
Writes to output/games/<game number>/ in that sport's folder.
"""
import importlib
import sys

import matplotlib.pyplot as plt
import pandas as pd

import charts
import ranker  # noqa: F401  (makes the football folders importable)


def sport_settings(sport):
    return importlib.import_module(f"{sport}_loader").SPORT


def load_games(sport):
    return pd.read_csv(sport_settings(sport)["output"] / "games.csv", dtype={"game_id": str})


def find(sport, team, date=None):
    """Ranked games for a team, by any part of its name or its exact abbreviation."""
    games = load_games(sport)
    match = pd.Series(False, index=games.index)
    for side in ("winner", "loser"):
        match |= games[side].str.contains(team, case=False, regex=False)
        match |= games[f"{side}_abbr"].str.lower() == team.lower()
    if date:
        match &= games["date"] == date
    return games.loc[match, ["game_id", "date", "winner", "final_score", "loser"]].sort_values("date")


def load_game(sport, game_id):
    """Return (game, timeline). timeline is [(elapsed, winner's score, loser's score), ...]."""
    game_id, output = str(game_id), sport_settings(sport)["output"]
    games = load_games(sport)
    games["avg_gap_rank"] = games["avg_gap"].rank()  # 1 = hardest fought
    games["games_ranked"] = len(games)
    row = games[games["game_id"] == game_id]
    if row.empty:
        excluded = pd.read_csv(output / "excluded_games.csv", dtype={"game_id": str}).set_index("game_id")
        if game_id in excluded.index:
            game = excluded.loc[game_id]
            raise LookupError(f"{game['home']}-{game['away']} ({game['date']}) was not scored because its play-by-play "
                              f"can't be trusted: {game['all_reasons']}")
        raise LookupError(f"No ranked {sport} game has the number {game_id}. Ties and games against "
                          "lower-division teams are not scored.")
    timeline = pd.read_parquet(output / "score_timelines.parquet", filters=[("game_id", "=", game_id)])
    return next(row.itertuples()), list(timeline.drop(columns="game_id").itertuples(index=False, name=None))


def clock(elapsed, settings):
    """Elapsed seconds as a period and time left, such as "Q2 8:45"."""
    ends = [60 * minute for minute in (*settings["breaks"], settings["regulation_minutes"])]
    names = ["1st half", "2nd half"] if len(ends) == 2 else ["Q1", "Q2", "Q3", "Q4"]
    for name, end in zip(names, ends):
        if elapsed <= end:
            return f"{name} {(end - elapsed) // 60}:{(end - elapsed) % 60:02d}"
    past = elapsed - ends[-1]
    return f"overtime, {past // 60}:{past % 60:02d} in"


def key_facts(timeline, seconds_played):
    """Facts about how the lead moved, from the winner's side."""
    ends = [t for t, _, _ in timeline[1:]] + [seconds_played]
    held = {"led": 0, "tied": 0, "trailed": 0}
    biggest_lead, biggest_deficit = (0, None), (0, None)  # (points, when first reached)
    lead_changes = ties = 0
    leader, before, ahead_since = 0, 0, None
    for (t, won, lost), end in zip(timeline, ends):
        margin = won - lost
        held["led" if margin > 0 else "trailed" if margin < 0 else "tied"] += end - t
        if margin > biggest_lead[0]:
            biggest_lead = (margin, t)
        if -margin > biggest_deficit[0]:
            biggest_deficit = (-margin, t)
        side = (margin > 0) - (margin < 0)
        lead_changes += side != 0 and leader != 0 and side != leader
        ties += side == 0 and before != 0
        if side > 0 and before <= 0:
            ahead_since = t
        leader, before = side or leader, side
    return {**held, "biggest_lead": biggest_lead, "biggest_deficit": biggest_deficit, "lead_changes": lead_changes,
            "ties": ties, "ahead_for_good": ahead_since if before > 0 else None}


def summary(game, timeline, settings):
    """The facts as Markdown."""
    facts = key_facts(timeline, game.seconds_played)
    count = f"{game.games_ranked:,}"
    day = pd.Timestamp(game.date)

    def length(seconds):
        return f"{seconds // 60}:{seconds % 60:02d} ({seconds / game.seconds_played:.0%})"

    def most(points_and_time):
        points, t = points_and_time
        return "none" if t is None else f"{points}, first at {clock(t, settings)}"

    place = "Neutral site" if game.winner_at == "neutral" else f"At {game.winner if game.winner_at == 'home' else game.loser}"
    untimed = game.overtime and not charts.timed_overtime(game, settings)
    event = f", {game.event}" if isinstance(game.event, str) and game.event else ""
    rows = [
        ("Average lead", f"{game.avg_lead:+.1f} points (number {game.avg_lead_rank:,.0f} of {count}; 1 is the most dominant)"),
        ("Average gap", f"{game.avg_gap:.1f} points (number {game.avg_gap_rank:,.0f} of {count}; 1 is the hardest fought)"),
        ("Final margin", f"{game.final_margin} (number {game.margin_rank:,.0f} of {count}; 1 is the largest)"),
        ("Biggest lead", most(facts["biggest_lead"])),
        ("Biggest deficit", most(facts["biggest_deficit"])),
        ("Time ahead", length(facts["led"])), ("Time tied", length(facts["tied"])),
        ("Time behind", length(facts["trailed"])),
        ("Lead changes", facts["lead_changes"]), ("Times tied after 0-0", facts["ties"]),
        ("Took the lead for good", "in overtime" if facts["ahead_for_good"] is None
         else clock(facts["ahead_for_good"], settings)),
    ]
    overtime = " (overtime)" if game.overtime else ""
    lines = [f"# {game.winner} {game.final_score} {game.loser}{overtime}", "",
             f"{day:%B} {day.day}, {day.year}{event}. {place}. Game number {game.game_id}.", "",
             "| From the winner's side | |", "|---|---|", *(f"| {name} | {value} |" for name, value in rows), ""]
    if untimed:
        lines += ["Overtime has no clock, so everything above except the final margin covers regulation only.", ""]
    return "\n".join([*lines, f"{settings['credit']}.", ""])


def make_report(sport, game_id, title=None):
    """Save one game's charts, facts and scores. Returns the folder."""
    settings = sport_settings(sport)
    game, timeline = load_game(sport, game_id)
    folder = settings["output"] / "games" / str(game.game_id)
    folder.mkdir(parents=True, exist_ok=True)
    for name, draw in (("lead", charts.lead_chart), ("scores", charts.score_chart)):
        figure = draw(game, timeline, title or f"{game.winner} vs. {game.loser}", settings)
        figure.savefig(folder / f"{name}.png", dpi=160)
        plt.close(figure)
    (folder / "summary.md").write_text(summary(game, timeline, settings), encoding="utf-8")
    scores = pd.DataFrame(timeline, columns=["elapsed_seconds", "winner_score", "loser_score"])
    scores.insert(1, "clock", [clock(t, settings) for t in scores["elapsed_seconds"]])
    scores["winner_lead"] = scores["winner_score"] - scores["loser_score"]
    scores.to_csv(folder / "scoring.csv", index=False, encoding="utf-8")
    return folder


def main(args):
    if len(args) in (3, 4) and args[1] == "--find":
        games = find(args[0], *args[2:])
        print(games.to_string(index=False) if len(games) else "No ranked games found")
    elif len(args) == 2:
        try:
            folder = make_report(*args)
        except LookupError as problem:
            sys.exit(str(problem))
        print((folder / "summary.md").read_text(encoding="utf-8"))
        print(f"Saved to {folder}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
