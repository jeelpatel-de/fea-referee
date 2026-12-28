"""Make the pictures in the README."""
import json

import matplotlib.pyplot as plt
import numpy as np

from mistakes import MISTAKES, SURPRISES
from parts import PARTS
from plots import BLUES, draw_part
from simulate import Setup, simulate

INK, GREY, PAPER = "#0b0b0b", "#52514e", "#fcfcfb"


def puzzle():
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4), facecolor=PAPER)
    for ax, name, support in zip(axes, "AB", ("glued", "correct")):
        numbers, mesh, stress = simulate(Setup("Plate with a hole", 30, 100, 5, support=support, pieces=24), True)
        picture = draw_part(ax, "Plate with a hole", mesh, stress, 340)
        ax.set_title(f"Simulation {name}\nhighest stress {numbers['max_stress']:.0f} MPa, limit 300 MPa",
                     fontsize=15, loc="left", color=INK)
        ax.text(0, -61, "says: " + ("SAFE" if numbers["max_stress"] < 300 else "NOT SAFE"),
                ha="center", fontsize=16, weight="bold", color=INK)
    fig.text(.03, .93, "Same steel plate, same load. One simulation is wrong. Which one?",
             fontsize=19, weight="bold", color=INK)
    fig.subplots_adjust(top=.77, bottom=.2, left=.03, right=.97, wspace=.06)
    bar = fig.colorbar(picture, cax=fig.add_axes([.3, .11, .4, .025]), orientation="horizontal")
    bar.set_label("stress (MPa)", color=GREY)
    bar.outline.set_visible(False)
    fig.savefig("results/puzzle.png", dpi=130)


def three_parts():
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.9), facecolor=PAPER)
    for ax, (part, size, load) in zip(axes, [("Plate with a hole", 30, 80), ("Stepped bar", 10, 100),
                                             ("L-bracket", 12, 7)]):
        numbers, mesh, stress = simulate(Setup(part, size, load, 5, pieces=24), True)
        draw_part(ax, part, mesh, stress, numbers["max_stress"])
        ax.set_title(part, fontsize=14, color=INK)
    fig.suptitle("The three parts. Dark blue = high stress", x=.02, ha="left", fontsize=16, weight="bold", color=INK)
    fig.tight_layout()
    fig.savefig("results/parts.png", dpi=130)


def scorecard():
    scores = json.load(open("results/scores.json"))
    rows = ["Correct", *MISTAKES, *SURPRISES]
    values = np.array([[scores[p][r]["caught"] if r in scores[p] else np.nan for p in PARTS] for r in rows])
    fig, ax = plt.subplots(figsize=(9.5, 8), facecolor=PAPER)
    ax.pcolormesh(np.ma.masked_invalid(values), cmap=BLUES, vmin=0, vmax=1, edgecolors=PAPER, linewidth=3)
    for i, row in enumerate(values):
        for j, v in enumerate(row):
            ax.text(j + .5, i + .5, "not possible" if np.isnan(v) else f"{v:.0%}", ha="center", va="center",
                    fontsize=11 if np.isnan(v) else 13, color=GREY if np.isnan(v) else "white" if v > .5 else INK)
    ax.set_xticks(np.arange(len(PARTS)) + .5, PARTS, fontsize=12)
    ax.set_yticks(np.arange(len(rows)) + .5, rows, fontsize=12)
    ax.xaxis.tick_top()
    ax.invert_yaxis()
    ax.tick_params(length=0, colors=INK)
    ax.spines[:].set_visible(False)
    fig.suptitle("How often the referee says STOP (60 new designs per box)", x=.02, ha="left",
                 fontsize=16, weight="bold", color=INK)
    fig.text(.02, .02, "The first row is correct, so 0% is best. The last two rows are mistakes the referee was not designed for.",
             fontsize=10.5, color=GREY)
    fig.tight_layout(rect=(0, .04, 1, .98))
    fig.savefig("results/scorecard.png", dpi=130)


def ai_answers():
    rows = [r for r in json.load(open("ai_test/scores.json")) if r["answer"].startswith("gemini")]
    tasks = {"plate": "Plate with a hole", "bar": "Stepped bar", "bracket": "L-bracket"}
    fig, ax = plt.subplots(figsize=(10, 4.6), facecolor=PAPER)
    ax.set_facecolor(PAPER)
    ax.axvspan(-5, 5, color="#e4e3df", lw=0)
    ax.text(0, -.62, "right (within 5%)", ha="center", fontsize=11, color=GREY)
    for i, short in enumerate(tasks):
        for row in rows:
            _, name, number = row["answer"].split("-")
            if name == short:
                ax.scatter(100 * row["off"], i + .13 * (int(number) - 3), s=130, linewidth=2, edgecolor="#184f95",
                           facecolor="#184f95" if row["failed"] else PAPER, zorder=3)
    ax.scatter([], [], s=130, facecolor="#184f95", edgecolor="#184f95", label="referee says STOP")
    ax.scatter([], [], s=130, facecolor=PAPER, edgecolor="#184f95", linewidth=2, label="referee finds no problem")
    ax.legend(loc="lower right", frameon=False, fontsize=11)
    ax.set_yticks(range(3), tasks.values(), fontsize=13, color=INK)
    ax.set_ylim(2.5, -.8)
    ax.set_xlim(-40, 70)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f}%" if x else "0%")
    ax.set_xlabel("highest stress reported by the AI, compared with the correct value", fontsize=11.5, color=GREY)
    ax.tick_params(length=0, colors=INK)
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", color="#e4e3df", zorder=0)
    fig.suptitle("Same AI, same three questions, five tries each", x=.02, ha="left", fontsize=16, weight="bold", color=INK)
    fig.tight_layout()
    fig.savefig("results/ai_answers.png", dpi=130)


if __name__ == "__main__":
    puzzle()
    three_parts()
    scorecard()
    ai_answers()
