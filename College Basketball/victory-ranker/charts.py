"""Lead and score charts for one game, and the margin vs. average lead scatter."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator
from PIL import Image

# Notebooks change some chart settings when the first figure opens, which would blur the text on the first chart.
# Opening and closing a blank figure gets that out of the way.
plt.close(plt.figure())

INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
AHEAD, BEHIND = "#257de0", "#e0403a"  # winner leading, winner trailing
DOTS = "#b8b8b8"
LOSER = "#8a8a8a"
STYLE = {"font.size": 11, "axes.edgecolor": MUTED, "axes.labelcolor": MUTED, "xtick.color": MUTED,
         "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
         "figure.facecolor": "white"}


def score_lines(game, steps):
    """Return (minutes, winner's score, loser's score), ending when the clock does."""
    score_at = {0: (0, 0), **{t: (won, lost) for t, won, lost in steps}}
    won, lost = np.array([*score_at.values(), list(score_at.values())[-1]]).T
    return np.array([*score_at, game.seconds_played]) / 60, won, lost


def timed_overtime(game, sport):
    return game.overtime and game.seconds_played / 60 > sport["regulation_minutes"]


def push_apart(low, high, limits, needed):
    """Points to move each of two labels so that they sit at least `needed` points apart."""
    height = 5.2 * 72 * 0.68  # of the plot area, set by subplots_adjust
    return max(0, needed - (high - low) / (limits[1] - limits[0]) * height) / 2


def finish_chart(fig, ax, game, heading, sport):
    """The parts the lead and score charts share: time axis, title and credit."""
    minutes, regulation = game.seconds_played / 60, sport["regulation_minutes"]
    extra = timed_overtime(game, sport)
    lines_at = [*sport["breaks"], *([regulation] if extra else [])]
    ax.set_xlabel(f"Minutes played (vertical line{'s' if len(lines_at) > 1 else ''}: {sport['breaks_label']}"
                  + (" and overtime)" if extra else ")"))
    for minute in lines_at:
        ax.axvline(minute, color=MUTED, lw=0.8, alpha=0.5, zorder=0)
    ax.set_xticks([*range(0, regulation + 1, 10), *range(regulation + 5, int(minutes) + 1, 5)])
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    overtime = " (OT)" if game.overtime else ""
    fig.text(0.02, 0.965, heading, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 0.905, f"{game.winner} {game.final_score} {game.loser}{overtime}, "
             f"{pd.Timestamp(game.date):%b %d, %Y}. Blue: the winner led. Red: it trailed.",
             fontsize=10.5, color=MUTED, va="top")
    fig.text(0.02, 0.015, sport["credit"], fontsize=8.5, color=MUTED)


def lead_chart(game, steps, heading, sport):
    """The winner's lead through the game. Blue area minus red area is control_total."""
    times, won, lost = score_lines(game, steps)
    margins, minutes = won - lost, times[-1]
    final = game.final_margin  # after an untimed overtime, this is not the last margin on the clock

    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(10, 5.2))
        low, high = min(margins.min(), 0), max(margins.max(), final)
        pad = (high - low) * 0.12
        ax.set(xlim=(0, minutes), ylim=(low - pad, high + pad), ylabel=f"{game.winner} lead")
        for color, base, height in ((AHEAD, 0, high + pad), (BEHIND, low - pad, pad - low)):
            half = Rectangle((0, base), minutes, height, transform=ax.transData)
            area = ax.fill_between(times, margins, 0, step="post", color=color, alpha=0.25, lw=0)
            line, = ax.step(times, margins, where="post", color=color, lw=2)
            area.set_clip_path(half)  # must be set after drawing, or matplotlib replaces it
            line.set_clip_path(half)
        ax.axhline(0, color=INK, lw=1.2, zorder=3)
        ax.axhline(game.avg_lead, color=INK, lw=1.2, ls=(0, (5, 4)), zorder=3)
        if final != margins[-1]:
            ax.plot([minutes, minutes], [margins[-1], final], color=AHEAD, lw=1.5, ls=":", clip_on=False)
        ax.plot(minutes, final, "o", color=AHEAD, ms=6, zorder=4, clip_on=False)
        shift = push_apart(*sorted((game.avg_lead, final)), ax.get_ylim(), 28)
        for value, text in ((game.avg_lead, f"Average lead\n{game.avg_lead:+.1f}"),
                            (final, f"Final margin\n{final:+d}"
                             + (" in overtime" if game.overtime and not timed_overtime(game, sport) else ""))):
            ax.annotate(text, (minutes, value), xytext=(9, shift if value == max(game.avg_lead, final) else -shift),
                        textcoords="offset points", va="center", fontsize=10, annotation_clip=False)
        finish_chart(fig, ax, game, heading, sport)
        fig.subplots_adjust(left=0.08, right=0.86, top=0.83, bottom=0.15)
    return fig


def score_chart(game, steps, heading, sport):
    """Both teams' scores through the game. The shaded area is the same one the lead chart shows."""
    times, won, lost = score_lines(game, steps)
    minutes = times[-1]
    finals = [int(score) for score in game.final_score.split("-")]
    names = []

    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(10, 5.2))
        ax.set(xlim=(0, minutes), ylim=(0, finals[0] * 1.08), ylabel="Points")
        ax.yaxis.set_major_locator(MaxNLocator("auto", steps=[1, 2, 5, 10], integer=True))
        ax.fill_between(times, lost, np.maximum(won, lost), step="post", color=AHEAD, alpha=0.25, lw=0)
        ax.fill_between(times, lost, np.minimum(won, lost), step="post", color=BEHIND, alpha=0.25, lw=0)
        apart = push_apart(finals[1], finals[0], ax.get_ylim(), 15)
        for name, scores, final, color, shift in ((game.loser, lost, finals[1], LOSER, -apart),
                                                  (game.winner, won, finals[0], INK, apart)):
            ax.step(times, scores, where="post", color=color, lw=2, zorder=3)
            if final != scores[-1]:  # points from an untimed overtime
                ax.plot([minutes, minutes], [scores[-1], final], color=color, lw=1.5, ls=":", clip_on=False)
            ax.plot(minutes, final, "o", color=color, ms=6, zorder=4, clip_on=False)
            names.append(ax.annotate(f"{name} {final}", (minutes, final), xytext=(9, shift), va="center",
                                     textcoords="offset points", fontsize=10, annotation_clip=False,
                                     fontweight="bold" if name == game.winner else "normal"))
        finish_chart(fig, ax, game, heading, sport)
        # Leave room for the longer name
        renderer = fig.canvas.get_renderer()
        widest = max(name.get_window_extent(renderer).width for name in names) / fig.bbox.width
        fig.subplots_adjust(left=0.08, right=min(0.80, 0.98 - widest), top=0.83, bottom=0.15)
    return fig


def spread_out(points, gap_x, gap_y, limits, steps=2000):
    """Nudge labels apart, in pixels, until none overlap, keeping them inside `limits`."""
    points = points.astype(float).copy()
    x0, y0, x1, y1 = limits
    for _ in range(steps):
        moved = False
        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                dx, dy = points[j] - points[i]
                if abs(dx) < gap_x - 0.01 and abs(dy) < gap_y - 0.01:
                    moved = True
                    axis = 0 if gap_x - abs(dx) < gap_y - abs(dy) else 1  # the smaller push
                    distance, gap = (dx, gap_x) if axis == 0 else (dy, gap_y)
                    push = (1 if distance >= 0 else -1) * (gap - abs(distance)) / 2
                    points[i, axis] -= push
                    points[j, axis] += push
        points[:, 0] = points[:, 0].clip(x0 + gap_x / 2, x1 - gap_x / 2)
        points[:, 1] = points[:, 1].clip(y0 + gap_y / 2, y1 - gap_y / 2)
        if not moved:
            break
    return points


def label_wins(ax, wins, color, offsets, logo_files, admin):
    """Label each win with its winner, joined to its dot by a thin line.

    offsets (in points) has one entry per win, or a few used in turn for wins with the
    same final margin.
    logo_files is None for abbreviations.
    """
    unit = ax.figure.dpi / 72
    true = ax.transData.transform(wins[["final_margin", "avg_lead"]].to_numpy(float))
    turn = (np.arange(len(wins)) if len(offsets) == len(wins)
            else wins.groupby("final_margin").cumcount().to_numpy() % len(offsets))
    gap = (31, 31) if logo_files is not None else (38, 15)
    spots = spread_out(true + np.array(offsets)[turn] * unit, gap[0] * unit, gap[1] * unit, ax.bbox.extents)
    ax.scatter(wins["final_margin"], wins["avg_lead"], s=30, color=color, zorder=4, lw=0.8, edgecolor="white")
    for game, (x, y) in zip(wins.itertuples(), ax.transData.inverted().transform(spots)):
        ax.plot([game.final_margin, x], [game.avg_lead, y], color=MUTED, lw=0.7, zorder=3)
        path = None
        if logo_files is not None and game.winner_id in logo_files:
            path = admin / logo_files[game.winner_id]
        if path is not None and path.exists():
            with Image.open(path) as image:
                small = np.asarray(image.convert("RGBA").resize((120, 120), Image.LANCZOS))
            mark = AnnotationBbox(OffsetImage(small, zoom=28 / 120), (x, y), frameon=False, pad=0)
            mark.set_zorder(5)
            ax.add_artist(mark)
        else:
            ax.text(x, y, game.winner_abbr, ha="center", va="center", fontsize=9, fontweight="bold", zorder=5,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1, "alpha": 0.9})


def scatter(games, lists, use_logos, sport):
    """Final margin vs. average lead, labeling the top 10 of the two main lists."""
    dominant, comebacks = lists["dominant"].head(10), lists["how_did_they_win"].head(10)
    rest = games[~games["game_id"].isin([*dominant["game_id"], *comebacks["game_id"]])]
    layout, admin = sport["scatter"], sport["logos"]
    logo_files = None
    if use_logos:
        logo_files = pd.read_csv(admin / "team_logos.csv").set_index("espn_id")["logo_file"].to_dict()

    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(11, 9))
        fig.subplots_adjust(left=0.07, right=0.98, top=0.875, bottom=0.085)
        right = games["final_margin"].max() + 5
        ax.set(xlim=(0, right), ylim=(layout["floor"], games["avg_lead"].max() + 6), xlabel="Final margin (points)",
               ylabel="Average lead over the whole game (points)")
        ax.scatter(rest["final_margin"], rest["avg_lead"], s=9, color=DOTS, alpha=0.45, lw=0, zorder=1)
        ax.scatter(comebacks["final_margin"], comebacks["avg_lead"], s=16, color=BEHIND, lw=0, zorder=4)
        ax.axhline(0, color=INK, lw=1, zorder=2)
        ax.plot([0, right], [0, right / 2], color=MUTED, lw=1, ls=(0, (5, 4)), zorder=2)
        ax.text(right * 0.985, layout["note_y"], "Dashed line: a lead built at a steady pace\naverages half the final margin",
                ha="right", va="top", fontsize=10, color=MUTED)
        ax.grid(color=GRID, lw=0.8)
        ax.set_axisbelow(True)

        # The lowest average leads are bunched together, so they get a close-up
        zoom = ax.inset_axes([0.27, 0.035, 0.715, 0.335])
        zoom.set(xlim=layout["zoom_x"], ylim=layout["zoom_y"])
        zoom.set_title("Close-up: the 10 lowest average leads", fontsize=10.5, loc="left", color=INK)
        zoom.scatter(rest["final_margin"], rest["avg_lead"], s=14, color=DOTS, alpha=0.6, lw=0, zorder=1)
        zoom.set_xticks(layout["zoom_xticks"])
        zoom.set_yticks(layout["zoom_yticks"])
        zoom.tick_params(labelsize=9)
        zoom.grid(color=GRID, lw=0.8)
        zoom.set_axisbelow(True)
        for side in ("top", "right"):
            zoom.spines[side].set_visible(True)
        ax.indicate_inset_zoom(zoom, edgecolor=MUTED, alpha=0.6)

        fig.text(0.02, 0.98, "The final score can hide who controlled the game", fontsize=15, fontweight="bold",
                 va="top")
        fig.text(0.02, 0.945, f"{len(games):,} {sport['title']}. Each dot is a win. Labels show the "
                 "winner for the 10 highest (blue)\nand 10 lowest (red) average leads.",
                 fontsize=10.5, color=MUTED, va="top")
        fig.text(0.02, 0.012, sport["credit"], fontsize=8.5, color=MUTED)
        fig.canvas.draw()
        label_wins(ax, dominant, AHEAD, layout["dominant_labels"], logo_files, admin)
        label_wins(zoom, comebacks, BEHIND, layout["zoom_labels"], logo_files, admin)
    return fig


def game_charts(season, lists):
    """A lead chart and a score chart for the top game of each list."""
    headings = {
        "dominant": "Most dominant win of the season",
        "how_did_they_win": "How did they win that?",
        "disagreements": "Biggest gap between average lead and final margin",
        "hardest_fought": "Hardest-fought win of the season",
    }
    figures = {}
    for name, heading in headings.items():
        game = next(lists[name].itertuples())
        if name == "hardest_fought":
            heading += f": an average gap of {game.avg_gap:.1f} points"
        for kind, draw in (("lead", lead_chart), ("scores", score_chart)):
            figures[f"{kind}_{name}"] = draw(game, season["steps"][game.game_id], heading, season["sport"])
    return figures


def save_all(season, lists):
    """Save every chart. The logo version is for local use: .gitignore keeps it out of the repo."""
    sport = season["sport"]
    sport["output"].mkdir(parents=True, exist_ok=True)
    figures = game_charts(season, lists)
    figures["scatter_abbreviations"] = scatter(season["games"], lists, False, sport)
    if (sport["logos"] / "logos").exists():
        figures["scatter_logos"] = scatter(season["games"], lists, True, sport)
    for name, figure in figures.items():
        figure.savefig(sport["output"] / f"{name}.png", dpi=160)
        plt.close(figure)
