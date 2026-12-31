"""Quality checks on one game's play-by-play. Nothing here is specific to a sport.

A game's rows are its plays in order. Each is
(elapsed seconds, home score, away score, points scored since the row before, period).
"""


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
