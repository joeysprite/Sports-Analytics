"""Recompute four real games directly from the raw play-by-play and show the work.

This deliberately shares no code with the metric, the loaders or the quality
checks. It reads the clock text itself, lists every score change, and adds up
the margin one second at a time, with and without its sign. The result is compared with games.csv.

Run after ranker.py: `python hand_check.py mbb` (or nfl, or cfb).
Writes hand_checks.md next to that sport's games.csv.
"""
import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
NFL = HERE.parents[1] / "NFL" / "victory-ranker"
CFB = HERE.parents[1] / "College Football" / "victory-ranker"
OUTPUT = {"mbb": HERE / "output", "nfl": NFL / "output", "cfb": CFB / "output"}
CHECKS = {  # date, winner, loser, why it was chosen
    "mbb": [
        ("2026-03-07", "Duquesne", "Richmond", "lowest average lead of the season"),
        ("2026-03-29", "UConn", "Duke", "NCAA tournament game decided at the end"),
        ("2025-11-25", "Florida Gulf Coast", "Rice", "overtime, and a 15-point win by a team that mostly trailed"),
        ("2026-03-07", "NJIT", "Maine", "hardest-fought win of the season"),
    ],
    "nfl": [
        ("2025-10-05", "Tennessee Titans", "Arizona Cardinals", "lowest average lead of the season"),
        ("2025-12-28", "Philadelphia Eagles", "Buffalo Bills", "biggest gap between average lead and final margin"),
        ("2025-11-23", "Kansas City Chiefs", "Indianapolis Colts", "overtime that ended before its clock ran out"),
        ("2025-09-21", "San Francisco 49ers", "Arizona Cardinals", "hardest-fought win of the season"),
    ],
    "cfb": [
        ("2025-10-11", "Troy", "Texas State", "lowest average lead of the season, and overtime"),
        ("2025-11-22", "Notre Dame", "Syracuse", "most dominant win of the season"),
        ("2025-11-01", "Texas", "Vanderbilt", "biggest gap between average lead and final margin"),
        ("2025-09-27", "San Diego State", "Northern Illinois", "hardest-fought win of the season"),
    ],
}


def seconds_left(clock):
    minutes, seconds = clock.split(":")
    return int(minutes) * 60 + int(seconds)


def mbb_scores(game_id):
    """Return ([(elapsed, home, away, clock label), ...], seconds played, final score)."""
    columns = ["order_index", "period_number", "clock_display_value", "home_score", "away_score"]
    table = pq.read_table(HERE / "data" / "play_by_play_2026.parquet", columns=columns,
                          filters=[("game_id", "=", game_id)]).to_pandas().sort_values("order_index")
    scores = []
    for _, period, clock, home, away in table.itertuples(index=False):
        elapsed = {1: 1200, 2: 2400}.get(period, 2400 + 300 * (period - 2)) - seconds_left(clock)
        name = {1: "1st", 2: "2nd"}.get(period, f"OT{period - 2}")
        scores.append((elapsed, home, away, f"{name} {clock}"))
    return scores, 2400 + 300 * (table["period_number"].max() - 2), scores[-1][1:3]


def nfl_scores(game_id):
    """The same for the NFL (regular season). A score counts from the clock on the next row."""
    columns = ["order_sequence", "qtr", "time", "total_home_score", "total_away_score"]
    table = pq.read_table(NFL / "data" / "nfl_play_by_play_2025.parquet", columns=columns,
                          filters=[("game_id", "=", game_id)]).to_pandas().sort_values("order_sequence")
    table = table[table["time"].notna()]
    scores, home, away = [], 0, 0
    for _, quarter, clock, home_after, away_after in table.itertuples(index=False):
        quarter = int(quarter)
        elapsed = (900 * quarter if quarter < 5 else 4200) - seconds_left(clock)
        scores.append((elapsed, home, away, f"{f'Q{quarter}' if quarter < 5 else 'OT'} {clock}"))
        home, away = int(home_after), int(away_after)
    return scores, scores[-1][0], scores[-1][1:3]


def cfb_scores(game_id):
    """The same for college football, from its scoring plays. Overtime is untimed, so it is left out."""
    columns = {"sequenceNumber": int, "period.number": int, "clock.displayValue": str, "homeScore": int, "awayScore": int}
    table = pq.read_table(CFB / "data" / "espn_play_by_play_2025.parquet", columns=[*columns, "scoringPlay"],
                          filters=[("source_game_id", "=", str(game_id))]).to_pandas()
    table = table[table["scoringPlay"]].astype(columns).sort_values(["period.number", "sequenceNumber"])
    scores = [(0, 0, 0, "Q1 15:00")]
    for _, quarter, clock, home, away in table[list(columns)].itertuples(index=False):
        if quarter <= 4:
            scores.append((900 * quarter - seconds_left(clock), home, away, f"Q{quarter} {clock}"))
    return scores, 3600, (home, away)


def work_through(scores, length, home_won):
    by_second = {}  # elapsed second -> last score at that time, winner first
    for elapsed, home, away, label in scores:
        by_second[elapsed] = ((home, away) if home_won else (away, home), label)

    # Method 1: add up the margin one second at a time
    total, gap, margin = 0, 0, 0
    for second in range(length):
        if second in by_second:
            won, lost = by_second[second][0]
            margin = won - lost
        total += margin
        gap += abs(margin)

    # Method 2: list each score change and how long that score lasted
    changes, previous = [(0, (0, 0), scores[0][3])], (0, 0)
    for elapsed in sorted(by_second):
        score, label = by_second[elapsed]
        if score != previous:
            changes.append((elapsed, score, label))
            previous = score
    lines, running = [], 0
    for i, (elapsed, (won, lost), label) in enumerate(changes):
        held = (changes[i + 1][0] if i + 1 < len(changes) else length) - elapsed
        running += (won - lost) * held
        lines.append(f"| {label} | {elapsed} | {won}-{lost} | {won - lost:+d} | {held} "
                     f"| {(won - lost) * held:+,} | {running:+,} |")
    return total, running, gap, lines


def main(sport="mbb"):
    read_scores = {"mbb": mbb_scores, "nfl": nfl_scores, "cfb": cfb_scores}[sport]
    games = pd.read_csv(OUTPUT[sport] / "games.csv")
    report = ["# Hand checks", "",
              "Four real games, recomputed from the raw play-by-play by `hand_check.py`, which shares no code "
              "with the metric. Each table lists every score change, winner's score first.", ""]
    if sport == "nfl":
        report += ["The clock on a play is when it started, so a score counts from the clock on the next row.", ""]
    if sport == "cfb":
        report += ["Overtime has no clock, so an overtime game stops at the end of regulation.", ""]
    for date, winner, loser, why in CHECKS[sport]:
        game = next(games[(games.date == date) & (games.winner == winner) & (games.loser == loser)].itertuples())
        scores, length, final = read_scores(game.game_id)
        by_second, by_change, gap, lines = work_through(scores, length, final[0] > final[1])
        assert by_second == by_change == game.control_total, (by_second, by_change, game.control_total)
        assert f"{max(final)}-{min(final)}" == game.final_score
        assert length == game.seconds_played
        assert abs(by_change / length - game.avg_lead) < 1e-3
        assert abs(gap / length - game.avg_gap) < 1e-3
        summary = [f"## {winner} {game.final_score} {loser}, {date}", "", f"Chosen because: {why}.", "",
                   "| Method | control_total |", "|---|---|", f"| Second by second | {by_second:,} |",
                   f"| Score change by score change (table below) | {by_change:,} |",
                   f"| `lead_metric.py` | {game.control_total:,} |", "",
                   f"avg_lead = {by_change:,} / {length:,} seconds = **{by_change / length:.4f}**", "",
                   f"avg_gap = {gap:,} / {length:,} seconds = **{gap / length:.4f}** (the same sum, counting every "
                   "margin as positive)", ""]
        print("\n".join(summary))
        report += summary + ["| Clock | Elapsed (s) | Score | Margin | Seconds held | Margin x seconds | Running total |",
                             "|---|---|---|---|---|---|---|", *lines, ""]
    (OUTPUT[sport] / "hand_checks.md").write_text("\n".join(report), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:2])
