"""Made-up games with known answers, plus checks on the clock and the quality rules."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lead_metric import score_control  # noqa: E402
import ranker  # noqa: E402, F401  (makes the NFL folder importable)
import cfb_loader  # noqa: E402
import game_report  # noqa: E402
import mbb_loader  # noqa: E402
import nfl_loader  # noqa: E402
import quality  # noqa: E402
from mbb_loader import SPORT, elapsed_seconds, game_length  # noqa: E402
from quality import scores_by_time  # noqa: E402

GAME = 40 * 60


# ---------------------------------------------------------------- the metric

def test_100_0_from_the_opening_second():
    result = score_control([0], [100], [0], 100, 0, GAME)
    assert result.control_total == 240_000
    assert result.avg_lead == 100


def test_winner_leads_by_20_throughout():
    result = score_control([0], [20], [0], 20, 0, GAME)
    assert result.control_total == 48_000
    assert result.avg_lead == result.avg_gap == 20


def test_winner_trails_by_10_then_leads_by_1_for_the_last_minute():
    result = score_control([0, 39 * 60], [0, 11], [10, 10], 11, 10, GAME)
    assert result.control_total == -23_340
    assert result.avg_lead == pytest.approx(-9.725)
    assert result.avg_gap == pytest.approx(9.775)


def test_overtime_divides_by_the_full_time_played():
    # Home leads by 10 all through regulation, is tied at the buzzer, then leads by 4 in overtime
    seconds = game_length(3)
    assert seconds == 45 * 60
    result = score_control([0, GAME], [10, 14], [0, 10], 14, 10, seconds)
    assert result.control_total == 10 * GAME + 4 * 300
    assert result.avg_lead == pytest.approx(25_200 / 2_700)


def test_swapping_home_and_away_changes_nothing():
    times, a, b = [0, 100, 900, 2000], [0, 3, 3, 9], [2, 2, 8, 8]
    one = score_control(times, a, b, 9, 8, GAME)
    two = score_control(times, b, a, 8, 9, GAME)
    assert (one.control_total, one.avg_lead) == (two.control_total, two.avg_lead)
    assert (one.winner, two.winner) == ("home", "away")


def test_last_score_at_a_shared_clock_time_counts():
    result = score_control([600, 600, 600], [1, 2, 5], [0, 0, 0], 5, 0, GAME)
    assert result.control_total == 5 * 1800


def test_time_before_the_first_score_counts_as_tied():
    assert score_control([2399], [2], [0], 2, 0, GAME).control_total == 2


@pytest.mark.parametrize("times, final, seconds", [
    ([0], (5, 5), GAME),        # tie
    ([10, 5], (2, 0), GAME),    # time runs backward
    ([2500], (2, 0), GAME),     # play after the end
])
def test_bad_input_is_rejected(times, final, seconds):
    n = len(times)
    with pytest.raises(ValueError):
        score_control(times, [2] * n, [0] * n, *final, seconds)


def test_lead_that_grows_steadily_to_100():
    # The lead is 1 for the first 24 seconds, then 2, and so on up to 100: the average of 1 to 100 is 50.5
    result = score_control(range(0, GAME, 24), range(1, 101), [0] * 100, 100, 0, GAME)
    assert result.avg_lead == result.avg_gap == 50.5


def test_gap_does_not_cancel_when_each_team_leads_for_half():
    # The winner trails by 5 for a half, then leads by 5 for a half: even on average, but never close
    result = score_control([0, 1200], [0, 10], [5, 5], 10, 5, GAME)
    assert result.avg_lead == 0
    assert result.avg_gap == 5


def test_gap_of_a_game_tied_until_the_last_second():
    result = score_control([2399], [2], [0], 2, 0, GAME)
    assert result.avg_gap == pytest.approx(2 / 2400)


def test_gap_is_the_same_for_a_winner_who_always_trails():
    ahead = score_control([0], [10], [0], 10, 0, GAME)
    behind = score_control([0, 2399], [0, 11], [10, 10], 11, 10, GAME)
    assert ahead.avg_gap == 10
    assert behind.avg_lead == pytest.approx(-(10 * 2399 - 1) / 2400)
    assert behind.avg_gap == pytest.approx((10 * 2399 + 1) / 2400)


# ---------------------------------------------------------------- made-up games through the whole pipeline

def play_made_up_game(sport, changes, final):
    """Run one made-up game through a sport's clock, quality checks and scoring, as ranker.py does.

    changes is {elapsed seconds: [scores, in order]}. There is also a play every 30 seconds.
    """
    length = GAME if sport == "mbb" else 3600
    period = 1200 if sport == "mbb" else 900
    plays, score = [(1, period, 0, 0, False)], (0, 0)  # period, seconds left, home, away, scored
    for t in range(0, length + 1, 30):
        number = min(t // period, length // period - 1) + 1
        left = number * period - t
        for new in changes.get(t, []):
            plays.append((number, left, *new, True))
            score = new
        plays.append((number, left, *score, False))

    loader = {"mbb": mbb_loader, "nfl": nfl_loader, "cfb": cfb_loader}[sport]
    extra = {}
    if sport == "mbb":
        before, rows = 0, []
        for number, left, home, away, _ in plays:
            rows.append((elapsed_seconds(number, left), home, away, home + away - before, number))
            before = home + away
    elif sport == "nfl":
        rows = nfl_loader.game_rows([(number, left, home, away, "REG") for number, left, home, away, _ in plays])
    else:
        rows, extra["overtime_score"], extra["quarters"] = cfb_loader.split_overtime(
            [(number, f"{left // 60}:{left % 60:02d}", home, away, scored) for number, left, home, away, scored in plays])
    game = {"game_id": 1, "date": "2025-01-01", "rows": rows, "periods": length // period, "overtime": False,
            "seconds_played": length, "neutral_site": False, "event": "", **extra}
    for side, points in zip(("home", "away"), final):
        game.update({side: side, f"{side}_score": points, f"{side}_conference": "", f"{side}_abbr": side, f"{side}_id": 0})
    made_up = SimpleNamespace(SPORT=loader.SPORT, load_season=lambda: ([game], {"in_scope": 1}))
    if hasattr(loader, "check"):
        made_up.check = loader.check
    season = ranker.score_season(made_up)
    assert season["excluded"].empty
    return season["games"].iloc[0]


@pytest.mark.parametrize("sport, total", [("mbb", 240_000), ("nfl", 360_000), ("cfb", 360_000)])
@pytest.mark.parametrize("winner", ["home", "away"])
def test_pipeline_100_0_for_the_whole_game(sport, total, winner):
    # Fourteen 7s and a 2, all in the opening second, because football scores must be possible ones
    scores = [(7 * n, 0) for n in range(1, 15)] + [(100, 0)]
    final = (100, 0)
    if winner == "away":
        scores, final = [score[::-1] for score in scores], final[::-1]
    game = play_made_up_game(sport, {0: scores}, final)
    assert (game.winner, game.final_margin, game.control_total) == (winner, 100, total)
    assert game.avg_lead == game.avg_gap == 100


@pytest.mark.parametrize("sport", ["mbb", "nfl", "cfb"])
def test_pipeline_each_team_leads_for_half(sport):
    # Away leads by 3 for the first half, home leads by 3 for the second
    half = (GAME if sport == "mbb" else 3600) // 2
    game = play_made_up_game(sport, {0: [(0, 3)], half: [(3, 3), (6, 3)]}, (6, 3))
    assert (game.winner, game.control_total, game.avg_lead, game.avg_gap) == ("home", 0, 0, 3)


# ---------------------------------------------------------------- the one-game report

def test_key_facts():
    # Behind 0-3, ties it, ahead 6-3, behind 6-10, then ahead for good with a minute left
    timeline = [(0, 0, 0), (300, 0, 3), (600, 3, 3), (900, 6, 3), (1200, 6, 10), (3540, 13, 10)]
    facts = game_report.key_facts(timeline, 3600)
    assert facts == {"led": 360, "tied": 600, "trailed": 2640, "biggest_lead": (3, 900), "biggest_deficit": (4, 1200),
                     "lead_changes": 3, "ties": 1, "ahead_for_good": 3540}


def test_key_facts_when_tied_after_regulation():
    facts = game_report.key_facts([(0, 0, 0), (300, 0, 7), (3000, 7, 7)], 3600)
    assert facts["ahead_for_good"] is None and facts["lead_changes"] == 0 and facts["ties"] == 1


@pytest.mark.parametrize("settings, elapsed, expected", [
    (SPORT, 0, "1st half 20:00"), (SPORT, 1200, "1st half 0:00"), (SPORT, 2399, "2nd half 0:01"),
    (nfl_loader.SPORT, 1275, "Q2 8:45"), (nfl_loader.SPORT, 3984, "overtime, 6:24 in"),
])
def test_report_clock(settings, elapsed, expected):
    assert game_report.clock(elapsed, settings) == expected


def test_the_three_rankings():
    # avg_lead and avg_gap for four wins: a blowout, a close game, a comeback and an ordinary win
    games = ranker.pd.DataFrame({"game_id": [1, 2, 3, 4], "avg_lead": [30, 0.5, -12, 8], "avg_gap": [30, 1, 13, 8],
                                 "rank_difference": [0, 0, 0, 0]}).sort_values("avg_lead", ascending=False)
    lists = ranker.rankings(games)
    assert [lists[name]["game_id"].iloc[0] for name in ("dominant", "hardest_fought", "how_did_they_win")] == [1, 2, 3]


def test_timelines_keep_only_score_changes():
    table = ranker.score_timelines({7: [(0, 0, 0), (30, 2, 0), (60, 2, 0), (90, 2, 3)]})
    assert table.to_numpy().tolist() == [["7", 0, 0, 0], ["7", 30, 2, 0], ["7", 90, 2, 3]]


# ---------------------------------------------------------------- the clock

@pytest.mark.parametrize("period, left, expected", [
    (1, 1200, 0), (1, 0, 1200), (2, 1200, 1200), (2, 0, 2400),
    (3, 300, 2400), (3, 0, 2700), (4, 300, 2700), (5, 0, 3300),
    (1, 1206, 0),  # one real game opens at 20:06
])
def test_elapsed_seconds(period, left, expected):
    assert elapsed_seconds(period, left) == expected


# ---------------------------------------------------------------- the quality rules

def check_game(rows, final, periods):
    return quality.check_game(rows, final, periods, game_length(periods), SPORT["max_gap"])


def full_game(changes, step=30, end=2400):
    """A game with a play every `step` seconds; `changes` is {elapsed: (home, away)}."""
    rows, score = [], (0, 0)
    for t in range(0, end + 1, step):
        new = changes.get(t, score)
        points = sum(new) - sum(score)
        rows.append((t, *new, points, 1 if t < 1200 else 2))
        score = new
    return rows


def test_clean_game_passes():
    assert check_game(full_game({60: (2, 0)}), (2, 0), 2)[2] == []


def test_final_score_mismatch():
    assert check_game(full_game({60: (2, 0)}), (4, 0), 2)[2] == ["final score mismatch"]


def test_missing_period():
    assert "periods missing or extra" in check_game(full_game({60: (2, 0)}), (2, 0), 3)[2]


def test_gap_limit_is_exclusive():
    rows = full_game({60: (2, 0)})
    at_limit = [r for r in rows if r[0] != 600]
    over = [r for r in rows if r[0] not in (600, 630)]
    assert check_game(at_limit, (2, 0), 2)[2] == []
    assert check_game(over, (2, 0), 2)[2] == ["gap with no plays"]


def test_gap_at_the_start_and_end_counts():
    rows = full_game({120: (2, 0)})
    assert "gap with no plays" in check_game(rows[3:], (2, 0), 2)[2]
    assert "gap with no plays" in check_game(rows[:-3], (2, 0), 2)[2]


def test_no_plays():
    assert check_game([], (2, 0), 2)[2] == ["no play-by-play"]


def test_out_of_order_plays_use_the_highest_score_when_the_next_play_confirms():
    # The Missouri-Georgia case: 28-32 is listed before 28-29, then Missouri scores to make 30-32
    rows = [(1240, 28, 29, 0, 2), (1244, 28, 32, 1, 2), (1244, 28, 29, 0, 2), (1258, 30, 32, 2, 2)]
    steps, repairs, problem = scores_by_time(rows, (30, 32))
    assert problem is None
    assert steps[1] == (1244, 28, 32)
    assert len(repairs) == 1


def test_removed_basket_keeps_the_last_score_when_the_next_play_confirms():
    rows = [(100, 5, 5, 0, 1), (110, 8, 5, 3, 1), (110, 7, 5, 0, 1), (130, 7, 7, 2, 1)]
    steps, _, problem = scores_by_time(rows, (7, 7))
    assert problem is None
    assert steps[1] == (110, 7, 5)


def test_unconfirmed_drop_is_excluded():
    rows = [(110, 8, 5, 3, 1), (110, 5, 5, 0, 1), (130, 6, 9, 2, 1)]
    assert scores_by_time(rows, (6, 9))[2] == "score goes down"


def test_swapped_teams_are_caught():
    # Early scores have home and away reversed, then flip: the final score alone would not show it
    rows = [(200, 5, 10, 2, 1), (248, 10, 5, 0, 1), (260, 12, 5, 2, 1)]
    assert scores_by_time(rows, (12, 5))[2] == "score goes down"


# ---------------------------------------------------------------- NFL

@pytest.mark.parametrize("quarter, left, kind, expected", [
    (1, 900, "REG", 0), (4, 0, "REG", 3600), (5, 600, "REG", 3600), (5, 216, "REG", 3984),
    (5, 900, "POST", 3600), (6, 900, "POST", 4500),
])
def test_nfl_elapsed_seconds(quarter, left, kind, expected):
    assert nfl_loader.elapsed_seconds(quarter, left, kind) == expected


def test_nfl_score_counts_from_the_end_of_the_play():
    # Touchdown on a play starting at 14:26, extra point and kickoff at 14:20
    plays = [(1, 900, 0, 0, "REG"), (1, 866, 6, 0, "REG"), (1, 860, 7, 0, "REG"), (1, 860, 7, 0, "REG")]
    rows = nfl_loader.game_rows(plays)
    assert [row[:3] for row in rows] == [(0, 0, 0), (34, 0, 0), (40, 6, 0), (40, 7, 0)]
    assert [row[3] for row in rows] == [0, 0, 6, 1]


def test_nfl_overtime_counts_only_the_seconds_played():
    # Tied until a field goal ends overtime with 3:36 left, after 384 seconds
    plays = [(q, 900, 0, 0, "REG") for q in (1, 2, 3, 4)]
    plays += [(5, 600, 0, 0, "REG"), (5, 226, 3, 0, "REG"), (5, 216, 3, 0, "REG")]
    rows = nfl_loader.game_rows(plays)
    assert rows[-1][0] == 3984
    result = score_control(*zip(*[row[:3] for row in rows]), 3, 0, rows[-1][0])
    assert result.control_total == 0 and result.winner == "home"


def test_nfl_rejects_a_score_on_the_last_row():
    with pytest.raises(ValueError):
        nfl_loader.game_rows([(1, 900, 0, 0, "REG"), (4, 0, 3, 0, "REG")])


# ---------------------------------------------------------------- college football

def cfb_check(plays, final):
    rows, overtime_score, quarters = cfb_loader.split_overtime(plays)
    return cfb_loader.check({"rows": rows, "home_score": final[0], "away_score": final[1], "quarters": quarters,
                             "overtime": max(quarters) > 4, "overtime_score": overtime_score})


CFB_GAME = [
    (1, "15:00", 0, 0, False), (1, "10:00", 7, 0, True), (1, "10:00", 7, 0, False), (2, "15:00", 7, 0, False),
    (2, "5:00", 7, 0, False), (2, "4:00", 7, 3, True), (3, "15:00", 7, 3, False), (3, "8:00", 7, 3, False),
    (4, "15:00", 7, 3, False), (4, "2:00", 7, 3, False), (4, "0:00", 7, 3, False),
]


def test_cfb_clean_game():
    steps, _, reasons = cfb_check(CFB_GAME, (7, 3))
    assert reasons == [] and steps == [(0, 0, 0), (300, 7, 0), (1560, 7, 3)]


def test_cfb_ignores_old_score_on_a_timeout():
    plays = CFB_GAME[:6] + [(2, "4:00", 7, 0, False)] + CFB_GAME[6:]
    steps, _, reasons = cfb_check(plays, (7, 3))
    assert reasons == [] and steps[-1] == (1560, 7, 3)


@pytest.mark.parametrize("score, final, reason", [
    ((7, 13), (7, 13), "scores don't add up"),   # 13 points at once: a score is missing
    ((8, 3), (8, 3), "scores don't add up"),     # both teams score on one play
    ((7, 3), (10, 3), "final score mismatch"),
])
def test_cfb_bad_scores_are_excluded(score, final, reason):
    plays = CFB_GAME[:5] + [(2, "4:00", *score, True)] + CFB_GAME[6:]
    assert reason in cfb_check(plays, final)[2]


@pytest.mark.parametrize("next_clock, excluded", [("3:00", False), ("2:59", True)])
def test_cfb_score_on_a_stuck_clock(next_clock, excluded):
    # The clock reads 4:00 on the play before the score too, and next moves 60 or 61 seconds later
    plays = CFB_GAME[:5] + [(2, "4:00", 7, 0, False), (2, "4:00", 7, 3, True), (2, next_clock, 7, 3, False)] + CFB_GAME[6:]
    assert cfb_check(plays, (7, 3))[2] == (["score time in doubt"] if excluded else [])


def test_cfb_overtime_uses_regulation_time_and_the_final_winner():
    plays = CFB_GAME[:9] + [(4, "2:00", 7, 7, True)]
    plays[5] = (2, "4:00", 7, 0, False)
    plays += [(5, "0:00", 7, 14, True)]
    steps, _, reasons = cfb_check(plays, (7, 14))
    assert reasons == [] and steps[-1] == (3480, 7, 7)
    result = score_control(*zip(*steps), 7, 14, 3600)
    assert result.winner == "away" and result.control_total == -7 * (3480 - 300)


def test_cfb_overtime_game_must_be_tied_after_regulation():
    assert "not tied after regulation" in cfb_check(CFB_GAME + [(5, "0:00", 13, 3, True)], (13, 3))[2]
