"""Tables and charts shared by the NFL penalty and best-and-worst notebooks.

In the penalty notebooks, drives are compared by a "group" column with three values: no penalty, declined only, and accepted.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.ticker import FuncFormatter, PercentFormatter
from PIL import Image

from nfl_data import FOLDER

TD_COLOR, FG_COLOR = "#257de0", "#00b894"
NONE, DECLINED, ACCEPTED = GROUPS = ["No penalty", "Declined only", "Accepted"]
COLORS = {NONE: "#257de0", DECLINED: "#00b894", ACCEPTED: "#f47230"}
UP, DOWN = "#257de0", "#ec4647"
DIVERGING = LinearSegmentedColormap.from_list("gap", [DOWN, "#efefef", UP])
source_note = ""


def set_source(text):
    """The note printed under every chart."""
    global source_note
    source_note = text


def margin(rate, count):
    """95% range for a rate (Wilson interval), as low and high."""
    z = 1.96
    center = (rate + z**2 / (2 * count)) / (1 + z**2 / count)
    half = z * np.sqrt(rate * (1 - rate) / count + z**2 / (4 * count**2)) / (1 + z**2 / count)
    return center - half, center + half


def rates(data, by):
    """How often each group of drives or plays ended in a score."""
    table = data.groupby(by, observed=True).agg(
        count=("scored", "size"), td=("td", "mean"), fg=("fg", "mean"), scored=("scored", "mean"), points=("points", "mean"))
    table["low"], table["high"] = margin(table["scored"], table["count"])
    return table


def show_rates(table, unit="Drives"):
    names = {"count": unit, "td": "Touchdown", "fg": "Field goal", "scored": "Any score", "points": "Points per drive",
             "low": "95% low", "high": "95% high", "snaps": "Plays per drive"}
    formats = {unit: "{:,.0f}", "Points per drive": "{:.2f}", "Plays per drive": "{:.1f}"}
    formats.update({name: "{:.1%}" for name in ["Touchdown", "Field goal", "Any score", "95% low", "95% high"]})
    table = table.rename(columns=names)
    return table.style.format({name: style for name, style in formats.items() if name in table})


def compare(data, by):
    """Scoring rates by group, and the change from drives with no penalty with its 95% range."""
    table = rates(data, ["group", by])
    clean = table.loc[NONE]
    result = pd.DataFrame({f"{NONE}: drives": clean["count"], f"{NONE}: scored": clean["scored"]})
    for group in [ACCEPTED, DECLINED]:
        flagged = table.loc[group].reindex(clean.index)
        change = flagged["scored"] - clean["scored"]
        error = 1.96 * np.sqrt(flagged["scored"] * (1 - flagged["scored"]) / flagged["count"]
                               + clean["scored"] * (1 - clean["scored"]) / clean["count"])
        result[f"{group}: drives"], result[f"{group}: scored"] = flagged["count"], flagged["scored"]
        result[f"{group}: change"], result[f"{group}: low"], result[f"{group}: high"] = change, change - error, change + error
    return result


def show_compare(result):
    formats = {}
    for column in result:
        kind = column.split(": ")[1]
        formats[column] = "{:,.0f}" if kind == "drives" else "{:.1%}" if kind.startswith(("scored", "share")) else "{:+.1%}"
    return result.style.format(formats, na_rep="")


def finish(fig, top=1):
    """Add the source note, tidy the spacing and show the chart."""
    fig.patch.set_facecolor("white")
    fig.text(0.99, 0.005, source_note, ha="right", color="0.45", fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, top))
    plt.show()


def draw_outcomes(ax, table, title, limit, unit="drives"):
    """Touchdown and field goal rates stacked, with the total and its 95% range."""
    rows = np.arange(len(table))
    ax.barh(rows, table["td"], height=0.55, color=TD_COLOR, edgecolor="white", lw=1.5, label="Touchdown")
    ax.barh(rows, table["fg"], left=table["td"], height=0.55, color=FG_COLOR, edgecolor="white", lw=1.5, label="Field goal")
    ax.hlines(rows, table["low"], table["high"], color="0.2", lw=1.5, label="95% range")
    for row, (_, line) in enumerate(table.iterrows()):
        ax.text(line["high"] + limit * 0.015, row, f"{line['scored']:.0%}", va="center", fontsize=11, fontweight="bold", color="0.2")
        ax.text(limit * 0.995, row, f"{line['count']:,.0f} {unit}", va="center", ha="right", fontsize=9, color="0.45")
    ax.set_yticks(rows)
    ax.set_yticklabels(table.index, fontsize=11)
    ax.set_ylim(len(table) - 0.5, -0.5)
    ax.set_xticks([tick for tick in np.arange(0, 1.01, 0.2 if limit > 0.6 else 0.1) if tick <= limit])  # never past 100%
    ax.set_xlim(0, limit)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_title(title, loc="left", fontsize=12)
    ax.tick_params(axis="y", length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)


def plot_outcomes(table, title):
    """One stacked chart."""
    fig, ax = plt.subplots(figsize=(11, 1.9 + 0.62 * len(table)), dpi=100)
    draw_outcomes(ax, table, "", table["high"].max() + 0.14)
    ax.set_title(title, loc="left", fontsize=14, pad=28)
    ax.legend(loc="lower left", frameon=False, fontsize=10, bbox_to_anchor=(-0.01, 1), ncol=3)
    finish(fig)


def plot_split(data, by, title):
    """A stacked chart for each penalty group, side by side."""
    table = rates(data, ["group", by])
    order = table.loc[NONE].index
    limit = table["high"].max() + 0.3
    fig, axes = plt.subplots(1, 3, figsize=(17, 2 + 0.6 * len(order)), dpi=90)
    for ax, group in zip(axes, GROUPS):
        draw_outcomes(ax, table.loc[group].reindex(order).dropna(), group, limit)
        if ax is not axes[0]:
            ax.set_yticklabels([])
    fig.suptitle(title, x=0.01, ha="left", fontsize=14)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=3, frameon=False, fontsize=10)
    finish(fig, top=0.97)


def plot_lines(data, by, title, xlabel):
    """Scoring rate over time for each penalty group, with 95% ranges shaded."""
    table = rates(data, ["group", by])
    fig, ax = plt.subplots(figsize=(12, 5.5), dpi=100)
    for group in GROUPS:
        line = table.loc[group]
        ax.fill_between(line.index, line["low"], line["high"], color=COLORS[group], alpha=0.12, lw=0)
        ax.plot(line.index, line["scored"], color=COLORS[group], lw=2, marker="o", ms=6, label=group)
    ax.set_xticks(table.loc[NONE].index)
    ax.set_ylim(0, None)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y", color="0.92", lw=1)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel(xlabel, fontsize=11)
    ax.set_title(title, loc="left", fontsize=14, pad=28)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1), ncol=3, frameon=False, fontsize=10)
    finish(fig)


def against_usual(events, usual, by):
    """How often drives scored after each kind of event, compared with other plays on the same downs.

    usual is the scoring rate after other plays, by down. An event seen mostly on 3rd down is compared mostly
    with other 3rd-down plays.
    """
    data = events.assign(usual=events["down"].map(usual).astype(float))
    data["gap"] = data["scored"] - data["usual"]
    groups = data.groupby(by, observed=True)
    table = groups.agg(count=("gap", "size"), td=("td", "mean"), fg=("fg", "mean"), scored=("scored", "mean"),
                       usual=("usual", "mean"), change=("gap", "mean"))
    error = 1.96 * groups["gap"].std() / np.sqrt(table["count"])
    table["low"], table["high"] = table["change"] - error, table["change"] + error
    return table


def show_against_usual(table, baseline="Other plays, same downs"):
    names = {"count": "Times", "td": "Touchdown", "fg": "Field goal", "scored": "Any score",
             "usual": baseline, "change": "Change", "low": "95% low", "high": "95% high"}
    formats = {name: "{:.1%}" for name in ["Touchdown", "Field goal", "Any score", baseline]}
    formats.update({name: "{:+.1%}" for name in ["Change", "95% low", "95% high"]}, Times="{:,.0f}")
    return table.rename(columns=names).style.format(formats)


def percent_change(value, _=None):
    return f"{value:+.0%}" if abs(value) > 1e-9 else "0%"


def plot_changes(table, title, baseline="other plays"):
    """Change in scoring for each kind of event, with 95% ranges."""
    table = table.sort_values("change")
    rows = np.arange(len(table))
    colors = np.where(table["low"] > 0, UP, np.where(table["high"] < 0, DOWN, "0.6"))
    fig, ax = plt.subplots(figsize=(11, 1.6 + 0.36 * len(table)), dpi=100)
    ax.axvline(0, color="0.6", lw=1, zorder=0)
    ax.hlines(rows, table["low"], table["high"], color=colors, lw=3, alpha=0.4)
    ax.scatter(table["change"], rows, color=colors, s=55, zorder=3)
    for row, (_, line) in enumerate(table.iterrows()):
        ax.text(1.05, row, f"{line['change']:+.0%}", transform=ax.get_yaxis_transform(), ha="center", va="center", fontsize=10, color="0.2")
        ax.text(1.14, row, f"{line['count']:,.0f}", transform=ax.get_yaxis_transform(), ha="center", va="center", fontsize=10, color="0.45")
    for x, name in [(1.05, "Change"), (1.14, "Times")]:
        ax.text(x, len(table) - 0.3, name, transform=ax.get_yaxis_transform(), ha="center", fontsize=10, fontweight="bold", color="0.25")
    ax.set_yticks(rows)
    ax.set_yticklabels(table.index, fontsize=10)
    ax.set_ylim(-0.6, len(table) - 0.4)
    ax.xaxis.set_major_formatter(FuncFormatter(percent_change))
    ax.set_xlabel(f"Change in how often the drive scores, compared with {baseline} on the same downs", fontsize=10)
    ax.grid(axis="x", color="0.93", lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_title(title, loc="left", fontsize=14, pad=22)
    finish(fig)


def plot_down_distance(events, others, title, fewest=30):
    """Change in scoring by down and distance, for accepted and declined penalties."""
    usual = others.groupby(["down", "distance"], observed=True)["scored"].mean()
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.8), dpi=95)
    panels = {}
    for outcome in ["accepted", "declined"]:
        cells = events[events["outcome"] == outcome].groupby(["down", "distance"], observed=True)["scored"].agg(["mean", "size"])
        cells = cells[cells["size"] >= fewest]
        change = (cells["mean"] - usual).unstack().reindex(columns=others["distance"].cat.categories)
        panels[outcome] = change, cells["size"].unstack().reindex_like(change)
    limit = max(np.nanmax(np.abs(change.to_numpy(dtype=float))) for change, _ in panels.values())
    for ax, (outcome, (change, counts)) in zip(axes, panels.items()):
        values = change.to_numpy(dtype=float)
        ax.pcolormesh(np.ma.masked_invalid(values), cmap=DIVERGING, vmin=-limit, vmax=limit, edgecolor="white", lw=2)
        for (row, column), value in np.ndenumerate(values):
            if not np.isnan(value):
                ax.text(column + 0.5, row + 0.5, f"{value:+.0%}\n{counts.iloc[row, column]:,.0f} times", ha="center", va="center",
                        fontsize=10, color="0.1")
        ax.set_xticks(np.arange(values.shape[1]) + 0.5)
        ax.set_xticklabels([name.replace(" ", "\n") for name in change.columns], fontsize=10)
        ax.set_yticks(np.arange(values.shape[0]) + 0.5)
        ax.set_yticklabels(change.index, fontsize=11)
        ax.invert_yaxis()
        ax.tick_params(length=0)
        ax.spines[:].set_visible(False)
        ax.set_title(outcome.capitalize(), loc="left", fontsize=12)
    fig.suptitle(title, x=0.01, ha="left", fontsize=14)
    finish(fig, top=0.97)


LOGO_PIXELS = 100


def load_logos():
    files = pd.read_csv(FOLDER / "admin" / "team_logos.csv").set_index("nflverse_abbr")["logo_file"]
    images = {}
    for team, file in files.items():
        with Image.open(FOLDER / "admin" / file) as image:
            images[team] = np.asarray(image.convert("RGBA").resize((LOGO_PIXELS, LOGO_PIXELS), Image.Resampling.LANCZOS))
    return images


def plot_teams(data, team_column, title, xlabel):
    """Each team's scoring rate with no penalty and with an accepted one, for a single season."""
    logos = load_logos()
    table = compare(data, team_column).dropna(subset=[f"{ACCEPTED}: scored"]).sort_values(f"{ACCEPTED}: scored")
    low, high = margin(table[f"{ACCEPTED}: scored"], table[f"{ACCEPTED}: drives"])
    rows = np.arange(len(table))
    fig, ax = plt.subplots(figsize=(12, 12), dpi=95)
    ax.hlines(rows, low, high, color=COLORS[ACCEPTED], lw=6, alpha=0.2, zorder=1)
    for group, label in [(NONE, NONE), (ACCEPTED, "Accepted penalty, with 95% range")]:
        ax.scatter(table[f"{group}: scored"], rows, color=COLORS[group], s=60, zorder=3, label=label)
    for row, (team, line) in enumerate(table.iterrows()):
        logo = OffsetImage(logos[team], zoom=19 / LOGO_PIXELS, interpolation="hanning", resample=True)
        ax.add_artist(AnnotationBbox(logo, (0, row), xybox=(-14, 0), xycoords=ax.get_yaxis_transform(),
                                     boxcoords="offset points", frameon=False, pad=0))
        for x, text in [(1.04, f"{line[f'{ACCEPTED}: scored']:.0%}"), (1.12, f"{line[f'{ACCEPTED}: change']:+.0%}"),
                        (1.2, f"{line[f'{ACCEPTED}: drives']:.0f}")]:
            ax.text(x, row, text, transform=ax.get_yaxis_transform(), ha="center", va="center", fontsize=10, color="0.25")
    for x, name in [(1.04, "Penalty"), (1.12, "Change"), (1.2, "Drives")]:
        ax.text(x, len(table) - 0.2, name, transform=ax.get_yaxis_transform(), ha="center", fontsize=10, fontweight="bold", color="0.25")
    ax.set_yticks([])
    ax.set_ylim(-0.7, len(table) - 0.4)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xlabel(xlabel, fontsize=11)
    ax.grid(axis="x", color="0.93", lw=1)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_title(title, loc="left", fontsize=14, pad=44)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.02), ncol=2, frameon=False, fontsize=10)
    fig.patch.set_facecolor("white")
    fig.text(0.99, 0.005, source_note, ha="right", color="0.45", fontsize=9)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.subplots_adjust(left=0.05)  # room for the logos
    plt.show()


def plot_team_grid(values, title, good=1):
    """One square for each team in each season. good=-1 makes low values blue."""
    grid = values.unstack("season")
    numbers = grid.to_numpy(dtype=float)
    limit = np.nanmax(np.abs(numbers))
    fig, ax = plt.subplots(figsize=(12, 13), dpi=90)
    ax.pcolormesh(np.ma.masked_invalid(numbers * good), cmap=DIVERGING, vmin=-limit, vmax=limit, edgecolor="white", lw=1.5)
    for (row, column), value in np.ndenumerate(numbers):
        if not np.isnan(value):
            ax.text(column + 0.5, row + 0.5, f"{value:+.0%}", ha="center", va="center", fontsize=9.5, color="0.1")
    ax.set_xticks(np.arange(numbers.shape[1]) + 0.5)
    ax.set_xticklabels(grid.columns, fontsize=11)
    ax.xaxis.tick_top()
    ax.set_yticks(np.arange(len(grid)) + 0.5)
    ax.set_yticklabels(grid.index, fontsize=10)
    ax.invert_yaxis()
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    fig.suptitle(title, x=0.01, ha="left", fontsize=14)
    finish(fig, top=0.99)
