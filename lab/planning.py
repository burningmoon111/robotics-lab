import math
from functools import lru_cache

import matplotlib.pyplot as plt
import pandas as pd

from lab.planners import (
    arena,
    check_route,
    clear,
    goal,
    grid,
    length,
    maps,
    rrt,
    simplify,
    start,
)


def experiment(budget=1200, bias=0.1):
    log, examples = [], {}
    for name in maps:
        free, points = arena(name)
        assert start in free and goal in free
        for alg in ["Dijkstra", "A*", "RRT"]:
            for seed in range(30 if alg == "RRT" else 1):
                route, events, count = (
                    rrt(free, points, seed, budget, bias)
                    if alg == "RRT"
                    else grid(free, alg == "A*")
                )
                if route:
                    assert route[0] == start and route[-1] == goal
                    assert all(
                        clear(u, v, free) and clear(v, u, free)
                        for u, v in zip(route, route[1:])
                    )
                if seed == 0:
                    examples[name, alg] = (route, events, count)
                log.append(
                    [name, alg, seed, bool(route), length(route), count, len(events)]
                )
        d, a = [examples[name, k] for k in ("Dijkstra", "A*")]
        assert d[0] and math.isclose(length(d[0]), length(a[0]))
    return pd.DataFrame(
        log, columns=["Map", "Planner", "Seed", "Solved", "Distance", "Work", "Events"]
    ), examples


assert not clear((0, 0), (1, 1), {(0, 0), (1, 1)})
assert not grid({start, goal}, True)[0]
assert not rrt({start, goal}, [start, goal], 0, 10)[0]
df, runs = experiment()
stats = df.groupby(["Map", "Planner"], sort=False).agg(
    solved=("Solved", "sum"),
    runs=("Seed", "size"),
    median_distance=("Distance", "median"),
    median_work=("Work", "median"),
)
print(stats.round(2).to_string())
print(df[(df.Planner == "RRT") & (df.Seed == 0)].to_string(index=False))
# Attempts already recorded for each seed allow an exact prefix-budget comparison.
rr = df[df.Planner == "RRT"].copy()
budgets = [50, 100, 200, 400, 800, 1200]
curve = pd.DataFrame(
    {n: (rr.Solved & (rr.Work <= n)).groupby(rr.Map, sort=False).sum() for n in budgets}
)
print(curve.to_string())
df.to_csv("runs.csv", index=False)
curve.to_csv("success_by_budget.csv")
stats.to_csv("summary.csv")
# Probe whether steering toward the goal too often hurts in a maze.
sweep = []
free, points = arena("Slalom")
for bias in [0, 0.1, 0.3, 0.6, 0.9, 1.0]:
    for seed in range(30):
        route, _, used = rrt(free, points, seed, 400, bias)
        if route:
            assert all(clear(u, v, free) for u, v in zip(route, route[1:]))
        sweep.append((bias, seed, bool(route), used, length(route)))
study = pd.DataFrame(sweep, columns=["Bias", "Seed", "Solved", "Attempts", "Distance"])
study.to_csv("goal_bias.csv", index=False)
totals = study.groupby("Bias").Solved.sum()
assert totals.loc[0.1] == curve.loc["Slalom", 400]
print(totals.to_string())
import matplotlib.pyplot as plt

paper, ink, blue, teal, coral = "#F8F6EF", "#132031", "#1C56BC", "#007566", "#C94624"
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.9), facecolor=paper)
fig.subplots_adjust(left=0.065, right=0.96, top=0.75, bottom=0.19, wspace=0.3)
fig.text(
    0.06,
    0.88,
    "A larger budget helps. Too much goal bias can hurt.",
    fontsize=20,
    color=ink,
    weight="bold",
)
for ax in (a, b):
    ax.set_facecolor(paper)
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#DADDDC")
    ax.set_axisbelow(True)
    ax.set(ylim=(0, 33), yticks=[0, 10, 20, 30])
    ax.tick_params(length=0, pad=6, colors=ink)
for name, color, mark in zip(maps, [blue, teal, coral], ["o", "s", "^"]):
    a.plot(
        range(len(budgets)),
        curve.loc[name],
        color=color,
        label=name,
        marker=mark,
        lw=2.5,
    )
a.set(
    xticks=range(len(budgets)),
    xticklabels=budgets,
    xlabel="Attempt budget at 10% goal bias",
    ylabel="Solved runs out of 30",
)
a.legend(loc="lower right", frameon=False)
b.bar(range(6), totals, color=[teal, teal, teal, coral, coral, coral], width=0.64)
for i, n in enumerate(totals):
    b.text(i, n + 0.8, str(n), ha="center", weight="bold", color=ink)
b.set(
    xticks=range(6),
    xticklabels=[f"{p:.0%}" for p in totals.index],
    xlabel="Goal bias on Slalom at 400 attempts",
)
fig.savefig("sensitivity.png", dpi=145)
from matplotlib.font_manager import FontProperties, findfont
from PIL import Image, ImageDraw, ImageFont


@lru_cache(None)
def face(size, bold):
    return ImageFont.truetype(
        findfont(
            FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")
        ),
        size * 2,
    )


paper = "#F8F6EF"
ink = "#132031"
blue = "#1C56BC"
teal = "#007566"
coral = "#C94624"


def render(name, progress, compare=False):
    pic = Image.new("RGB", (2520, 1152), paper)
    pen = ImageDraw.Draw(pic)

    def text(x, y, msg, n=16, col=ink, strong=False, align="lt"):
        pen.text((x * 2, y * 2), msg, font=face(n, strong), fill=col, anchor=align)

    def rect(x, y, w, h, fill):
        pen.rectangle((2 * x, 2 * y, 2 * (x + w) - 1, 2 * (y + h) - 1), fill=fill)

    text(28, 22, "ROBOTICS    /    02      +      MOTION PLANNING", 14, teal, True)
    text(
        28,
        55,
        "Why aiming at the goal can backfire"
        if compare
        else {
            "Aisle": "A straight shot through the aisle",
            "Slalom": "Three ways through a slalom",
            "Trap": "When the goal is behind a wall",
        }[name],
        34,
        ink,
        True,
    )
    text(
        1228,
        28,
        "SLALOM    /    400 ATTEMPTS" if compare else "54 × 36    /    " + name.upper(),
        15,
        ink,
        True,
        "rt",
    )
    text(1228, 67, "S   Start      G   Goal", 16, ink, False, "rt")
    for k, title in enumerate(
        ["0% goal bias", "10% goal bias", "60% goal bias"]
        if compare
        else ["Dijkstra", "A*", "RRT"]
    ):
        color = [blue, teal, coral][k]
        route, events, work = bias_demo[k] if compare else runs[name, title]
        x0 = 28 + 410 * k
        y0 = 174

        def xy(p):
            return (2 * x0 + 14 * p[0] + 7, 2 * y0 + 14 * p[1] + 7)

        rect(x0, 119, 378, 3, color)
        text(x0, 135, title, 22, color, True)
        text(
            x0 + 378,
            141,
            ("RRT" if compare else ["GRID", "GRID", "TREE"][k]),
            13,
            color,
            True,
            "rt",
        )
        rect(x0, y0, 378, 252, ink)
        for a, b, c, d in maps[name]:
            rect(x0 + 7 * a, y0 + 7 * b, 7 * (c - a + 1), 7 * (d - b + 1), "#8899AC")
        for j, (p, q) in enumerate(events[: int(progress * len(events))]):
            a, b = xy(q)
            if compare or k == 2:
                pen.line([xy(p), xy(q)], fill="#89ACCE", width=3)
                pen.ellipse((a - 3, b - 3, a + 3, b + 3), fill="#BAD8E8")
            else:
                pen.rectangle(
                    (a - 6, b - 6, a + 5, b + 5), fill=["#23528A", "#155D60"][k]
                )
        if route and progress >= 1:
            pen.line([xy(q) for q in route], fill="#FFDE76", width=8, joint="curve")
        for p, s in [(start, "S"), (goal, "G")]:
            a, b = xy(p)
            pen.ellipse((a - 19, b - 19, a + 19, b + 19), fill="#F8F6EF")
            pen.text((a, b), s, font=face(12, True), fill=ink, anchor="mm")
        if compare:
            text(
                x0,
                448,
                f"{int(totals.iloc[[0, 1, 3][k]])} / 30 solved",
                23,
                color,
                True,
            )
            text(
                x0,
                485,
                "Example seed 0   /   " + ("solved" if route else "budget exhausted"),
                15,
            )
        else:
            text(
                x0,
                448,
                f"{work:,} " + ("cells expanded" if k < 2 else "samples drawn"),
                20,
                color,
                True,
            )
            text(x0, 485, f"Route length    {length(route):.2f} units", 16)
    rect(29, 521, 1200, 1, "#BCC2C7")
    text(
        29,
        538,
        "Search progress is normalized per panel. Playback speed does not measure runtime.",
        15,
        "#455673",
    )
    text(1228, 538, "RRT   /   SEED 0", 14, ink, True, "rt")
    return pic.resize((1260, 576), Image.Resampling.LANCZOS)


free, points = arena("Slalom")
bias_demo = [rrt(free, points, 0, 400, p) for p in [0, 0.1, 0.6]]


def movie(target, scenes, compare=False):
    frames = []
    for scene in scenes:
        for t in range(37):
            frames.append(render(scene, t / 36, compare))
    frames[0].save(
        target,
        save_all=True,
        append_images=frames[1:],
        loop=0,
        duration=[2100 if i % 37 == 36 else 85 for i in range(len(frames))],
    )
    print("Saved", target)


render("Slalom", 1).save("cover.png")
movie("planners.gif", list(maps))
movie("goal-bias.gif", ["Slalom"], True)
try_bias = 0.60
try_budget = 1200
tests = [rrt(free, points, i, try_budget, try_bias) for i in range(30)]
print("Slalom successes:", sum(bool(path) for path, _, _ in tests), "/ 30")
rows = []
for scene in maps:
    available, pool = arena(scene)
    for seed in range(30):
        raw, _, _ = rrt(available, pool, seed)
        if not raw:
            continue
        simple = simplify(raw, available)
        check_route(simple, available)
        assert length(simple) <= length(raw) + 1e-9
        rows.append(
            [
                scene,
                seed,
                length(raw),
                length(simple),
                len(raw),
                len(simple),
                100 * (1 - length(simple) / length(raw)),
            ]
        )
cuts = pd.DataFrame(
    rows, columns=["Map", "Seed", "Raw", "Shortened", "Before", "After", "SavedPct"]
)
print(
    cuts.groupby("Map", sort=False)
    .agg(
        Solved=("Seed", "size"),
        Raw=("Raw", "median"),
        Shortened=("Shortened", "median"),
        Median_saving_pct=("SavedPct", "median"),
    )
    .round(2)
)
cuts.to_csv("shortcuts.csv", index=False)
