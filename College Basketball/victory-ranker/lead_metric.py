"""The control metric. Nothing here is specific to a sport.

margin(t)      winner's score minus loser's score at elapsed game time t
control_total  integral of margin(t) over the game, in point-seconds
avg_lead       control_total / seconds played
avg_gap        the same average, ignoring who is ahead: the mean of |margin(t)|

"Winner" always means the team that won the final result, so a winner who mostly
trailed gets a negative value. avg_gap is never negative: near 0, the score stayed
close all game. avg_lead can't show that, because a big lead for each team cancels out.
"""
from typing import NamedTuple, Sequence


class Control(NamedTuple):
    winner: str  # "home" or "away"
    control_total: int
    avg_lead: float
    avg_gap: float


def margin_steps(times: Sequence[int], home: Sequence[int], away: Sequence[int],
                 winner: str) -> list:
    """Return [(elapsed seconds, winner's margin), ...], starting from 0-0 at time 0.

    Plays must be in order. When several share a clock time, the last one counts.
    """
    if any(later < earlier for earlier, later in zip(times, times[1:])):
        raise ValueError("elapsed time runs backward")
    sign = 1 if winner == "home" else -1
    margin_at = {0: 0}
    for t, h, a in zip(times, home, away):
        margin_at[int(t)] = sign * (int(h) - int(a))
    return sorted(margin_at.items())


def score_control(times: Sequence[int], home: Sequence[int], away: Sequence[int],
                  final_home: int, final_away: int, seconds_played: int) -> Control:
    """Score one game.

    times            elapsed game seconds of each play, in order
    home, away       the score after each play
    final_home/away  the official result, used only to identify the winner
    seconds_played   length of the period being measured

    For a sport with untimed overtime, pass only the regulation plays and the
    regulation length, along with the true final score.
    """
    if final_home == final_away:
        raise ValueError("no winner: the final score is tied")
    if seconds_played <= 0:
        raise ValueError("seconds_played must be positive")
    if len(times) and (times[0] < 0 or max(times) > seconds_played):
        raise ValueError("a play falls outside the time played")

    winner = "home" if final_home > final_away else "away"
    steps = margin_steps(times, home, away, winner)
    ends = [t for t, _ in steps[1:]] + [seconds_played]
    held = [(margin, end - start) for (start, margin), end in zip(steps, ends)]
    total = sum(margin * seconds for margin, seconds in held)
    gap_total = sum(abs(margin) * seconds for margin, seconds in held)
    return Control(winner, total, total / seconds_played, gap_total / seconds_played)
