import argparse

import matplotlib.pyplot as plt

from lab.planners import (
    H,
    W,
    arena,
    check_route,
    goal,
    grid,
    length,
    maps,
    rrt,
    simplify,
    start,
)

parser = argparse.ArgumentParser()
parser.add_argument("--map", choices=list(maps), default="Slalom")
parser.add_argument("--seed", type=int, default=0)
parser.add_argument("--bias", type=float, default=0.1)
parser.add_argument("--budget", type=int, default=1200)
args = parser.parse_args()
scene, seed, bias, budget = args.map, args.seed, args.bias, args.budget
if not 0 <= bias <= 1 or budget < 1:
    parser.error("Use a positive budget and a bias from 0 to 1.")
paper, ink, blue, teal, coral = "#F8F6EF", "#132031", "#1C56BC", "#007566", "#C94624"
available, pool = arena(scene)
raw, branches, used = rrt(available, pool, seed, budget, bias)
simple = simplify(raw, available)
reference = grid(available, True)[0]
if simple:
    check_route(simple, available)
from matplotlib.patches import Rectangle

fig, axes = plt.subplots(1, 3, figsize=(13, 5), facecolor=paper)
fig.subplots_adjust(left=0.025, right=0.975, wspace=0.055, top=0.76, bottom=0.18)
fig.text(
    0.025, 0.9, "Can the robot skip a turn?", color=ink, fontsize=21, weight="bold"
)
fig.text(
    0.025,
    0.825,
    f"{scene}    /    seed {seed}    /    goal bias {bias:.0%}    /    {used} of {budget} RRT attempts used",
    color=teal,
    fontsize=12,
)
for panel, (ax, path, title, hue) in enumerate(
    zip(
        axes,
        [raw, simple, reference],
        ["RRT first solution", "Visible shortcuts", "A* grid reference"],
        [coral, teal, blue],
    )
):
    ax.set(
        xlim=(-0.5, W - 0.5), ylim=(H - 0.5, -0.5), aspect="equal", xticks=[], yticks=[]
    )
    ax.set_facecolor(ink)
    ax.spines[:].set_visible(False)
    ax.set_title(title, loc="left", color=hue, weight="bold", fontsize=13, pad=9)
    for a, b, c, d in maps[scene]:
        ax.add_patch(
            Rectangle((a - 0.5, b - 0.5), c - a + 1, d - b + 1, color="#8294AA", lw=0)
        )
    if panel == 0:
        for p, q in branches:
            ax.plot(*zip(p, q), color="#39536D", lw=0.8)
    if panel == 1 and raw:
        ax.plot(*zip(*raw), ls="--", lw=1.5, color="#EF9679")
    if path:
        ax.plot(
            *zip(*path),
            lw=2.6,
            color="#FFE178",
            marker="o" if panel < 2 else None,
            ms=4,
        )
    for xy, s in [(start, "S"), (goal, "G")]:
        ax.text(
            *xy,
            s,
            ha="center",
            va="center",
            weight="bold",
            color=ink,
            bbox=dict(boxstyle="circle,pad=.25", fc=paper, ec="none"),
        )
    caption = (
        f"{length(path):.2f} units   /   {len(path)} nodes"
        if path
        else ("No solution in budget" if panel == 0 else "No path to shorten")
    )
    ax.set_xlabel(caption, fontsize=12, color=hue, weight="bold", labelpad=12)
note = (
    f"{100 * (1 - length(simple) / length(raw)):.1f}% shorter than the first route. Dashed line: original RRT path."
    if raw
    else "Try a larger budget or lower bias. A failed search does not prove the goal is unreachable."
)
fig.text(0.025, 0.045, note, fontsize=12, color=ink)
fig.savefig("route-lab.png", dpi=130)
