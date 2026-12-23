from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import TimeSeriesSplit

folder = Path(__file__).resolve().parents[1] / "data" / "wall"
features = {}
for k in (24, 4, 2):
    df = pd.read_csv(folder / f"sensor_readings_{k}.data", header=None)
    assert df.shape == (5456, k + 1) and not df.isna().any().any()
    if k == 24:
        y = df.iloc[:, -1].to_numpy()
    assert np.array_equal(y, df.iloc[:, -1])
    features[k] = df.iloc[:, :-1].to_numpy()
labels = np.unique(y)
print(pd.Series(y).value_counts().to_string())
print("Adjacent actions match:", round(np.mean(y[1:] == y[:-1]), 3))
import math
from io import BytesIO

from PIL import Image, ImageDraw

X = features[24]
pivot = int(np.flatnonzero(y[1:] != y[:-1])[0] + 1)
start = max(0, pivot - 18)
colors = ["#16697A", "#B44822", "#5944A6", "#97600A"]


def frame(t):
    im = Image.new("RGB", (760, 370), "#FAF8F1")
    d = ImageDraw.Draw(im)

    def label(x, y, text, size=16, col="#11223B"):
        from matplotlib import font_manager as fm
        from PIL import ImageFont

        face = fm.findfont(fm.FontProperties(weight="bold" if size > 20 else "normal"))
        d.text((x, y), text, fill=col, font=ImageFont.truetype(face, size))

    for r in [40, 65, 90, 115, 140]:
        d.ellipse((190 - r, 180 - r, 190 + r, 180 + r), outline="#d8e2ea")
    for j, v in enumerate(X[t]):
        a = j * math.pi / 12

        def pt(r):
            return (190 + r * math.sin(a), 180 - r * math.cos(a))

        d.line([pt(15), pt(15 + 25 * v)], fill="#00796F", width=5)
        if j % 3 == 0:
            u, w = pt(158)
            label(u - 13, w - 8, f"US{j + 1}", 13)
    label(392, 44, "SCITOS G5   /   SENSOR REPLAY", 16)
    label(392, 80, y[t], 29, colors[list(labels).index(y[t])])
    label(392, 133, f"Row {t}    |    {(t - start) / 9:.2f} s", 17)
    for j, name in enumerate(["Front", "Left"]):
        v = features[2][t, j]
        label(392, 185 + j * 54, f"{name}   {v:.3f}")
        d.rectangle((392, 210 + j * 54, 692, 218 + j * 54), fill="#dae5eb")
        d.rectangle((392, 210 + j * 54, 392 + 60 * v, 218 + j * 54), fill="#00796F")
    label(392, 314, "Recorded commands   /   9 Hz", 15)
    return im


frames = [frame(t) for t in range(start, start + 54)]
gif = BytesIO()
frames[0].save(
    gif, format="GIF", save_all=True, append_images=frames[1:], duration=110, loop=0
)
Path("sensor-replay.gif").write_bytes(gif.getvalue())
splits = list(TimeSeriesSplit(n_splits=4, gap=90).split(y))
records, preds = [], {}
for name, k in [("Majority", 24), ("Raw 24", 24), ("Four arcs", 4), ("Two arcs", 2)]:
    preds[name] = []
    X = features[k]
    for fold, (tr, te) in enumerate(splits, 1):
        model = (
            DummyClassifier(strategy="most_frequent")
            if name == "Majority"
            else RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=2)
        )
        p = model.fit(X[tr], y[tr]).predict(X[te])
        preds[name].extend(p)
        records.append(
            [
                name,
                fold,
                accuracy_score(y[te], p),
                f1_score(y[te], p, labels=labels, average="macro", zero_division=0),
            ]
        )
scores = pd.DataFrame(records, columns=["Input", "Block", "Accuracy", "Macro F1"])
summary = scores.groupby("Input", sort=False)[["Accuracy", "Macro F1"]].mean()
print(summary.round(4).to_string())
print(
    scores.pivot(index="Input", columns="Block", values="Macro F1").round(4).to_string()
)
winner = "Two arcs"
truth = np.concatenate([y[te] for _, te in splits])
cm = confusion_matrix(truth, preds[winner], labels=labels)


def chart(title, subtitle, height=4.6):
    fig = plt.figure(figsize=(11, height), facecolor=paper)
    fig.text(
        0.05,
        1 - 0.24 / height,
        title,
        fontsize=19,
        fontweight="bold",
        va="top",
        color=ink,
    )
    fig.text(0.05, 1 - 0.65 / height, subtitle, fontsize=11, va="top", color="#455673")
    return fig


paper, ink, green, red, slate = "#FAF8F1", "#11223B", "#00796F", "#C94527", "#526580"
plt.rcParams.update(
    {
        "axes.facecolor": paper,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "xtick.color": slate,
        "ytick.color": slate,
        "axes.labelcolor": ink,
        "text.color": ink,
        "figure.dpi": 110,
    }
)
short = ["Forward", "Hard R", "Soft L", "Soft R"]
fig = chart(
    "All 13 errors involved a gentle left turn",
    "Random forest   /   two distances   /   pooled predictions from four future blocks",
)
ax = fig.add_axes([0.06, 0.08, 0.55, 0.66])
ax.axis("off")
for i in range(4):
    ax.text(-0.65, i, short[i], ha="right", va="center", weight="bold")
    ax.text(i, -0.72, short[i], ha="center", fontsize=10)
    for j in range(4):
        ok = i == j
        ax.add_patch(
            plt.Rectangle(
                (j - 0.47, i - 0.46),
                0.94,
                0.92,
                color=green if ok else "#FFD7C7" if cm[i, j] else "#EBEAE6",
            )
        )
        ax.text(
            j,
            i,
            f"{cm[i, j]:,}" if cm[i, j] else "–",
            color="white" if ok else red if cm[i, j] else "#9FA8AC",
            weight="bold",
            ha="center",
            va="center",
            fontsize=14,
        )
ax.set(xlim=(-1.7, 3.5), ylim=(3.65, -1.08))
fig.text(0.65, 0.64, "11", fontsize=35, color=red, weight="bold")
fig.text(0.65, 0.54, "slight left turns predicted\nas straight ahead", fontsize=12)
fig.text(0.65, 0.36, "2", fontsize=35, color=red, weight="bold")
fig.text(0.65, 0.26, "forward actions predicted\nas slight left turns", fontsize=12)
fig.text(
    0.65, 0.12, "Rows = recorded   /   columns = predicted", fontsize=9, color=slate
)
plt.savefig("figure-9.png", dpi=130, bbox_inches="tight")
plt.close()
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

forest = RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=2)
cases = [
    ("Front only", forest, [0]),
    ("Left only", forest, [1]),
    (
        "Both / linear",
        make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        [0, 1],
    ),
    ("Both / tree", DecisionTreeClassifier(max_depth=3, random_state=42), [0, 1]),
    ("Both / forest", forest, [0, 1]),
]
rows = []
for title, est, cols in cases:
    Z = features[2][:, cols]
    for k, (tr, te) in enumerate(splits, 1):
        pred = clone(est).fit(Z[tr], y[tr]).predict(Z[te])
        rows.append(
            [
                title,
                k,
                f1_score(y[te], pred, average="macro", labels=labels, zero_division=0),
            ]
        )
table = pd.DataFrame(rows, columns=["Model", "Block", "F1"]).pivot(
    index="Model", columns="Block", values="F1"
)
avg = table.mean(axis=1).sort_values()
print(avg.round(4).to_string())
for name in ["Front only", "Left only"]:
    print(name, "loss vs both:", round(avg["Both / forest"] - avg[name], 4))
fig = chart(
    "Both distances matter more than model complexity",
    "Mean macro F1   /   four chronological validation blocks   /   higher is better",
)
ax = fig.add_axes([0.25, 0.11, 0.63, 0.64])
for i, (name, value) in enumerate(avg.items()):
    color = green if name.startswith("Both") else red
    ax.barh(i, 1, color="#E5E6E3", height=0.42)
    ax.barh(i, value, color=color, height=0.42)
    ax.text(
        1.03, i, f"{value:.3f}", color=color, va="center", weight="bold", fontsize=13
    )
ax.set(
    yticks=range(5), yticklabels=avg.index, xlim=(0, 1), xticks=[0, 0.25, 0.5, 0.75, 1]
)
ax.tick_params(length=0, pad=9, labelsize=11)
plt.savefig("figure-11.png", dpi=130, bbox_inches="tight")
plt.close()
summary.to_csv("robot-scores.csv")
table.to_csv("robot-ablation.csv")
from sklearn.tree import DecisionTreeClassifier, export_text

for tr, te in splits:
    tree = DecisionTreeClassifier(max_depth=3, random_state=42)
    tree.fit(features[2][tr], y[tr])
    p = tree.predict(features[2][te])
    print(
        "Test starts at row",
        te[0],
        "Macro F1",
        round(f1_score(y[te], p, average="macro"), 4),
    )
print(export_text(tree, feature_names=["front", "left"], decimals=4))
from matplotlib.colors import ListedColormap
from sklearn.metrics import f1_score
from sklearn.tree import DecisionTreeClassifier

tests = []
for block, (tr, te) in enumerate(splits, 1):
    tree = DecisionTreeClassifier(max_depth=3, random_state=42).fit(
        features[2][tr], y[tr]
    )
    for seed in range(10):
        e = np.random.default_rng(100 * block + seed).normal(size=(len(te), 2))
        for sigma in [0, 0.01, 0.025, 0.05, 0.1, 0.2]:
            noisy = np.clip(features[2][te] + sigma * e, 0, 5)
            pred = tree.predict(noisy)
            tests.append(
                [
                    block,
                    seed,
                    sigma,
                    f1_score(
                        y[te], pred, labels=labels, average="macro", zero_division=0
                    ),
                ]
            )
noise = pd.DataFrame(tests, columns=["Block", "Seed", "Sigma", "F1"])
noise.to_csv("noise.csv", index=False)
means = noise.groupby(["Sigma", "Block"]).F1.mean().unstack()
print(means.mean(axis=1).round(4))
fig = chart(
    "Small range errors can flip the command",
    "Left: decision regions for the last fitted tree.   Right: mean macro F1 with noisy inputs, averaged over 10 seeds.",
    5.5,
)
ax = fig.add_axes([0.09, 0.19, 0.35, 0.6])
bx = fig.add_axes([0.56, 0.19, 0.37, 0.6])
grid = np.linspace(0, 2, 300)
u, v = np.meshgrid(grid, grid)
zone = np.searchsorted(labels, tree.predict(np.c_[u.ravel(), v.ravel()])).reshape(
    u.shape
)
ax.pcolormesh(
    u,
    v,
    zone,
    cmap=ListedColormap([green, "#2C4260", "#C2EAE2", "#FFD4B4"]),
    shading="auto",
)
for x0, y0, name, col in [
    (0.45, 1, "Hard right", "white"),
    (1.45, 1.45, "Slight left", ink),
    (1.45, 0.7, "Forward", "white"),
    (1.45, 0.25, "Slight right", ink),
]:
    ax.text(x0, y0, name, color=col, weight="bold", ha="center", va="center")
ax.set(
    xlabel="Front distance (m)",
    ylabel="Left distance (m)",
    xticks=[0, 0.9, 2],
    yticks=[0, 0.5, 0.9, 2],
)
xx = means.index * 100
yy = means.mean(axis=1)
bx.plot(xx, means, color="#BCC5CB", lw=1)
bx.plot(xx, yy, "o-", color=red, lw=2.6)
for i in [0, 3, 5]:
    bx.annotate(
        f"{yy.iloc[i]:.3f}",
        (xx[i], yy.iloc[i]),
        xytext=(0, 12),
        textcoords="offset points",
        color=red,
        weight="bold",
        ha="center",
    )
bx.set(
    xlabel="Noise standard deviation (cm)",
    ylabel="Macro F1",
    ylim=(0.49, 1.08),
    xticks=[0, 5, 10, 15, 20],
)
bx.grid(axis="y", alpha=0.2)
plt.savefig("figure-15.png", dpi=130, bbox_inches="tight")
plt.close()
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--pillar", type=float, default=3.4)
pillar_x = parser.parse_args().pillar
if not 1.5 <= pillar_x <= 6:
    parser.error("Use a pillar coordinate from 1.5 to 6.")
# Kinematics in SI units. Coordinates increase east and north.
W, H, R, dt = 7.0, 4.5, 0.18, 0.1
layouts = {"Room": None, "Pillar": (pillar_x, 3.2, pillar_x + 0.8, 4.05)}


def scan(x, y, h, box):
    angles = h + np.deg2rad(np.arange(-30, 121, 15))
    dx, dy = np.cos(angles), np.sin(angles)
    dx[np.abs(dx) < 1e-10] = 1e-10
    dy[np.abs(dy) < 1e-10] = 1e-10
    r = np.minimum(
        np.where(dx > 0, (W - x) / dx, -x / dx), np.where(dy > 0, (H - y) / dy, -y / dy)
    )
    if box:
        l, b, u, t = box
        ax, bx = (l - x) / dx, (u - x) / dx
        ay, by = (b - y) / dy, (t - y) / dy
        enter = np.maximum(np.minimum(ax, bx), np.minimum(ay, by))
        leave = np.minimum(np.maximum(ax, bx), np.maximum(ay, by))
        r = np.where((leave >= enter) & (enter > 0), np.minimum(r, enter), r)
    return np.minimum(r, 5), dx, dy


def clearance(x, y, box):
    gap = min(x, W - x, y, H - y)
    if box:
        l, b, u, t = box
        gap = min(gap, math.hypot(max(l - x, 0, x - u), max(b - y, 0, y - t)))
    return gap - R


motion = {
    "Move-Forward": (0.45, 0),
    "Sharp-Right-Turn": (0.12, -1.1),
    "Slight-Right-Turn": (0.32, -0.42),
    "Slight-Left-Turn": (0.32, 0.42),
}


def trial(box, offset, fault="Clean"):
    x, y0, h = 1.0, H - offset, 0.0
    history = []
    for step in range(600):
        r, dx, dy = scan(x, y0, h, box)
        f, s = r[:5].min(), r[-5:].min()
        obs = [5 if fault == "Front lost" else f, 5 if fault == "Left lost" else s]
        action = tree.predict([obs])[0]
        history.append((x, y0, h, r, dx, dy, action, s))
        v, w = motion[action]
        travel = v * dt * np.sinc(w * dt / (2 * np.pi))
        x += travel * math.cos(h + w * dt / 2)
        y0 += travel * math.sin(h + w * dt / 2)
        h += w * dt
        if clearance(x, y0, box) <= 0:
            return history, True
    return history, False


logs, results = {}, []
for scene, box in layouts.items():
    for fault in ["Clean", "Front lost", "Left lost"]:
        for offset in [0.4, 0.55, 0.7, 0.85, 1.0]:
            hist, hit = trial(box, offset, fault)
            logs[scene, fault, offset] = hist
            results.append(
                [
                    scene,
                    fault,
                    offset,
                    hit,
                    len(hist) * dt,
                    np.mean([0.45 <= p[-1] <= 0.95 for p in hist]),
                ]
            )
runs = pd.DataFrame(
    results, columns=["Scene", "Mode", "Start", "Hit", "Seconds", "InBand"]
)
print(
    runs.groupby(["Scene", "Mode"])
    .agg(
        contacts=("Hit", "sum"),
        mean_seconds=("Seconds", "mean"),
        tracking_share=("InBand", "mean"),
    )
    .round(3)
)
runs.to_csv("trials.csv", index=False)
fig = chart(
    "A clear room hid the left sensor failure",
    "Each mark is one 60-second simulation. Circles completed the run. Crosses indicate contact.",
    4.2,
)
for i, scene in enumerate(layouts):
    ax = fig.add_axes([0.175 + i * 0.445, 0.18, 0.32, 0.49])
    mat = runs[runs.Scene == scene].pivot(index="Mode", columns="Start", values="Hit")
    for row, col in np.ndindex(mat.shape):
        hit = mat.iloc[row, col]
        ax.scatter(
            col, row, s=270, color=red if hit else green, marker="X" if hit else "o"
        )
    ax.set(
        xticks=range(5),
        xticklabels=mat.columns,
        yticks=range(3),
        yticklabels=mat.index if i == 0 else [],
        xlabel="Starting offset (m)",
        xlim=(-0.5, 4.5),
        ylim=(2.5, -0.5),
    )
    ax.set_title(["Empty room", "Room with pillar"][i], weight="bold", pad=12)
    ax.tick_params(length=0, pad=6)
plt.savefig("figure-20.png", dpi=130, bbox_inches="tight")
plt.close()
from matplotlib import font_manager
from PIL import ImageFont


def canvas(w, h, bg, scale=2):
    im = Image.new("RGB", (scale * w, scale * h), bg)
    pen = ImageDraw.Draw(im)

    def line(points, ink, width=1):
        pen.line(
            [(round(x * scale), round(y * scale)) for x, y in points],
            fill=ink,
            width=scale * width,
            joint="curve",
        )

    def rect(x, y, w, h, ink, r=0):
        pen.rounded_rectangle(
            (scale * x, scale * y, scale * (x + w), scale * (y + h)),
            radius=r * scale,
            fill=ink,
        )

    def dot(x, y, r, ink):
        pen.ellipse(
            ((x - r) * scale, (y - r) * scale, (x + r) * scale, (y + r) * scale),
            fill=ink,
        )

    def txt(x, y, msg, size=16, ink="#15243C", bold=False, anchor="lt"):
        font = font_manager.findfont(
            font_manager.FontProperties(
                family="DejaVu Sans", weight="bold" if bold else "normal"
            )
        )
        pen.text(
            (scale * x, scale * y),
            msg,
            fill=ink,
            font=ImageFont.truetype(font, size * scale),
            anchor=anchor,
        )

    return im, line, rect, dot, txt


navy, sea, fire, cream, ice = "#11223B", "#13D6BC", "#FF684B", "#FAF8F1", "#D6E3EC"


def panel(j, hero=False):
    im, line, rect, dot, txt = canvas(1120, 480, navy)
    for x in range(0, 1121, 24):
        for y0 in range(0, 481, 24):
            dot(x, y0, 0.7, "#31445B")
    if hero:
        rect(0, 0, 525, 480, cream)
        rect(38, 40, 26, 5, fire)
        txt(38, 64, "ROBOTICS     /     EXPERIMENT  01", 15, navy, True)
        txt(35, 121, "One pillar.", 54, navy, True)
        txt(35, 186, "Five crashes.", 54, navy, True)
        txt(38, 272, "With the left range stuck at 5 m,", 22)
        txt(38, 305, "the same controller hit an obstacle", 22)
        txt(38, 338, "from every starting offset.", 22)
        txt(38, 422, "SIMULATION    /    5 STARTS PER LAYOUT", 15, "#516378", True)
        txt(565, 38, "Same start   /   two sensor states", 21, cream, True)
    else:
        txt(31, 23, "The same start, two different outcomes", 26, cream, True)
        txt(1080, 27, f"{j / 10:04.1f} s   /   SIMULATION", 17, ice, True, "rt")
    for k, mode in enumerate(["Clean", "Left lost"]):
        X = 565 if hero else 33 + 563 * k
        Y = 89 if hero else 100
        unit = 71

        def point(a, b):
            return X + unit * a, Y + unit * (H - b)

        if k == 0 or not hero:
            rect(X - 2, Y - 2, 501, 324, "#8095AA", 6)
            rect(X, Y, 497, 320, "#182F49", 4)
            for i in range(1, 14):
                line([point(i / 2, 0), point(i / 2, H)], "#203A55")
            for i in range(1, 9):
                line([point(0, i / 2), point(W, i / 2)], "#203A55")
            l, b, u, q = layouts["Pillar"]
            rect(*point(l, q), (u - l) * unit, (q - b) * unit, "#F9CE80", 3)
        ink = [sea, fire][k]
        seq = logs["Pillar", mode, 0.7]
        stop = j >= len(seq)
        t = min(j, len(seq) - 1)
        a, b, h, r, dx, dy, action, s = seq[t]
        x, y0 = point(a, b)
        if not hero:
            txt(
                X,
                67,
                ["01   All ranges available", "02   Left range stuck at 5 m"][k],
                17,
                ink,
                True,
            )
            if not stop:
                for n in [0, 2, 4] if k else [0, 2, 4, 6, 8, 10]:
                    line(
                        [(x, y0), point(a + r[n] * dx[n], b + r[n] * dy[n])], "#50738A"
                    )
        if t:
            line([point(z[0], z[1]) for z in seq[: t + 1]], ink, 4)
        dot(*point(1, H - 0.7), 5, cream)
        if stop:
            dot(x, y0, 19, fire)
            dot(x, y0, 15, navy)
            for sign in [-1, 1]:
                line([(x - 6, y0 + sign * 6), (x + 6, y0 - sign * 6)], fire, 4)
        else:
            dot(x, y0, 14, cream)
            dot(x, y0, 11, ink)
            line([(x, y0), (x + 13 * math.cos(h), y0 - 13 * math.sin(h))], navy, 4)
        if hero:
            txt(
                X + 249 * k,
                434,
                ["●  Normal sensing", "×  Left range lost"][k],
                17,
                ink,
                True,
            )
        else:
            txt(
                X,
                443,
                f"Contact at {len(seq) * dt:.1f} s"
                if stop
                else action.replace("-", " "),
                17,
                ink,
                True,
            )
    return im.resize((1120, 480), Image.Resampling.LANCZOS)


if pillar_x == 3.4:
    panel(420, True).save("cover.png")
clip = [panel(t) for t in range(0, 600, 4)]
clip[0].save(
    "navigation.gif", save_all=True, append_images=clip[1:], duration=130, loop=0
)
