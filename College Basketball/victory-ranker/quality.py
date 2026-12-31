"""Quality checks on one game's play-by-play. Nothing here is specific to a sport.

A game's rows are its plays in order. Each is
(elapsed seconds, home score, away score, points scored since the row before, period).

check_game uses every play. check_scoring_plays uses only the scoring plays, for a
source whose other plays have unreliable clocks and scores.
"""
import pandas as pd

POINTS = {1, 2, 3, 6, 7, 8}  # what one football score can be worth, with its extra point or conversion


def _leads_to(score, play):
    """True if `play`, including any points scored on it, follows directly from `score`."""
    _, home, away, points, _ = play
    gained = sorted((home - score[0], away - score[1]))
    return gained == [0, points]


def scores_by_time(rows, final):
    """Reduce plays to one score per clock time, repairing out-of-order plays.

    Normally the last score at each time counts. If the score goes down among
    plays sharing one clock time, those plays are out of order or a score was
    changed. The candidates are then the last score and the highest score, and
    the next play (or the final score, at the end of the game) decides.

    Returns (steps, repairs, problem). steps is [(elapsed, home, away), ...].
    """
    groups = []
    for row in rows:
        if groups and groups[-1][0][0] == row[0]:
            groups[-1].append(row)
        else:
            groups.append([row])

    steps, repairs = [], []
    for i, group in enumerate(groups):
        scores = [(h, a) for _, h, a, _, _ in group]
        last = scores[-1]
        if any(h2 < h1 or a2 < a1 for (h1, a1), (h2, a2) in zip(scores, scores[1:])):
            highest = (max(h for h, _ in scores), max(a for _, a in scores))
            if i + 1 < len(groups):
                fits = [s for s in (last, highest) if _leads_to(s, groups[i + 1][0])]
            else:
                fits = [s for s in (last, highest) if s == final]
            if not fits:
                return None, repairs, "score goes down"
            repairs.append({"elapsed": group[0][0], "last_score": last, "score_used": fits[0]})
            last = fits[0]
        steps.append((group[0][0], *last))

    if any(h2 < h1 or a2 < a1 for (_, h1, a1), (_, h2, a2) in zip(steps, steps[1:])):
        return None, repairs, "score goes down"
    return steps, repairs, None


def longest_gap(times, seconds_played):
    """Longest stretch with no recorded play, including before the first and after the last."""
    points = [0, *times, max(seconds_played, times[-1])]
    return max(later - earlier for earlier, later in zip(points, points[1:]))


def check_game(rows, final, periods, seconds_played, max_gap):
    """Apply every quality check. Returns (steps, repairs, list of reasons to exclude)."""
    if not rows:
        return None, [], ["no play-by-play"]
    reasons = []
    if any(b[0] < a[0] for a, b in zip(rows, rows[1:])):
        # Sorting by time is the only repair available, and it must leave the scores in order
        rows = sorted(rows, key=lambda row: row[0])
        if any(b[1] < a[1] or b[2] < a[2] for a, b in zip(rows, rows[1:])):
            reasons.append("time runs backward")

    steps, repairs, problem = scores_by_time(rows, final)
    if problem:
        reasons.append(problem)
    last_score = steps[-1][1:] if steps else rows[-1][1:3]
    if tuple(last_score) != tuple(final):
        reasons.append("final score mismatch")
    if {row[4] for row in rows} != set(range(1, periods + 1)):
        reasons.append("periods missing or extra")
    if longest_gap([row[0] for row in rows], seconds_played) > max_gap:
        reasons.append("gap with no plays")
    return steps, repairs, reasons


def time_doubt(rows, seconds_played):
    """Most seconds that any score's time could be off.

    rows are (elapsed, home, away, scoring, period). A score is in doubt if the clock
    didn't move from the play before (it may have happened any time until the clock next
    moves), or if the next play has an earlier time.
    """
    times = [row[0] for row in rows]
    worst = 0
    for i, row in enumerate(rows):
        if not row[3]:
            continue
        if i and times[i - 1] == times[i] and times[i] < seconds_played:
            worst = max(worst, min([t for t in times if t > times[i]] + [seconds_played]) - times[i])
        if i + 1 < len(rows):
            worst = max(worst, times[i] - times[i + 1])
    return worst


def check_scoring_plays(rows, final, overtime, overtime_score, periods, seconds_played, max_doubt):
    """Check a game using only its scoring plays. Returns (steps, repairs, reasons to exclude).

    Each score must follow from the one before, so a missing or wrong score is caught.
    rows are regulation only. An overtime game must be tied after regulation, and its last
    overtime score must be the final score.
    """
    if not rows:
        return None, [], ["no play-by-play"]
    steps = [(0, 0, 0)] + [row[:3] for row in rows if row[3]]
    reasons = []
    for (_, h1, a1), (_, h2, a2) in zip(steps, steps[1:]):
        gained = sorted((h2 - h1, a2 - a1))
        if gained[0] != 0 or gained[1] not in POINTS:
            reasons.append("scores don't add up")
            break
    if any(later[0] < earlier[0] for earlier, later in zip(steps, steps[1:])):
        reasons.append("time runs backward")
    last = steps[-1][1:]
    if overtime and last[0] != last[1]:
        reasons.append("not tied after regulation")
    if tuple(overtime_score or last if overtime else last) != tuple(final):
        reasons.append("final score mismatch")
    if not {1, 2, 3, 4} <= periods:
        reasons.append("periods missing or extra")
    if time_doubt(rows, seconds_played) > max_doubt:
        reasons.append("score time in doubt")
    return steps, [], reasons


def conference_table(season, is_major):
    """Share of each conference's games excluded. A game counts once for each team in it."""
    games, excluded = season["games"], season["excluded"]
    kept = pd.concat([games["winner_conference"], games["loser_conference"]]).value_counts()
    lost = pd.concat([excluded["home_conference"], excluded["away_conference"]]).value_counts()
    table = pd.DataFrame({"kept": kept, "excluded": lost}).fillna(0).astype(int)
    table["excluded_pct"] = 100 * table["excluded"] / (table["kept"] + table["excluded"])
    table.insert(0, "group", ["Major" if is_major(name) else "Other" for name in table.index])
    return table.rename_axis("conference").sort_values("excluded_pct", ascending=False).reset_index()
