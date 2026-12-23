import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageFilter
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

parser = argparse.ArgumentParser()
parser.add_argument("--data", required=True, type=Path)
archive = ZipFile(parser.parse_args().data)


def read(name):
    return BytesIO(archive.read(name))


limits = {0: 20, 1: 30, 2: 50, 3: 60, 4: 70, 5: 80, 7: 100, 8: 120}
classes = list(limits.values())


def load(split):
    df = pd.read_csv(read(split + ".csv"))
    df = df[df.ClassId.isin(limits)].sort_values("Path").reset_index(drop=True)
    assert df.Path.is_unique

    def crop(row):
        with Image.open(read(row.Path)) as im:
            x, y, r, b = [int(row[k]) for k in ("Roi.X1", "Roi.Y1", "Roi.X2", "Roi.Y2")]
            return np.asarray(
                im.crop((x, y, r + 1, b + 1))
                .convert("L")
                .resize((32, 32), Image.Resampling.BILINEAR)
            )

    return (
        df,
        np.stack([crop(row) for _, row in df.iterrows()]),
        df.ClassId.map(limits).to_numpy(),
    )


train, X, y = load("Train")
test, T, truth = load("Test")
assert set(train.Path).isdisjoint(test.Path) and set(y) == set(truth) == set(classes)
print("Train:", X.shape, "Test:", T.shape)


def features(images):
    # Magnitude-weighted unsigned gradients in 4 x 4 pixel cells.
    parts = []
    for k in range(0, len(images), 256):
        a = images[k : k + 256].astype("float32")
        dy, dx = np.gradient(a, axis=(1, 2))
        mag = np.hypot(dx, dy)
        bins = np.floor(np.arctan2(dy, dx) * 9 / np.pi).astype(int) % 9
        cell = np.arange(64).reshape(8, 8).repeat(4, 0).repeat(4, 1)
        idx = (np.arange(len(a))[:, None, None] * 64 + cell) * 9 + bins
        h = np.bincount(
            idx.ravel(), weights=mag.ravel(), minlength=len(a) * 576
        ).reshape(-1, 64, 9)
        parts.append(
            (h / np.sqrt((h * h).sum(axis=2, keepdims=True) + 25)).reshape(len(a), -1)
        )
    return np.vstack(parts)


def change(batch, mode):
    if mode == "Clean":
        return batch
    if mode == "Dim":
        return (batch * 0.25).astype("uint8")

    def alter(a):
        im = Image.fromarray(a)
        if mode == "Blur":
            return im.filter(ImageFilter.GaussianBlur(1.4))
        side = int(mode.split()[0])
        return im.resize((side, side), Image.Resampling.BILINEAR).resize(
            (32, 32), Image.Resampling.BILINEAR
        )

    return np.stack([np.asarray(alter(a)) for a in batch])


def fit(a, b):
    return LinearSVC(
        C=0.05, dual=False, class_weight="balanced", max_iter=4000, random_state=7
    ).fit(a, b)


with threadpool_limits(limits=1):
    F = features(X)
    clf = fit(F, y)
    # Each original has one low-resolution partner. Keep class weights balanced.
    robust = fit(np.vstack([F, features(change(X, "12 px"))]), np.tile(y, 2))
    modes = ["Clean", "Dim", "Blur", "16 px", "12 px", "8 px"]
    results = []
    preds = {}
    for mode in modes:
        Z = features(change(T, mode))
        for title, model in [("Baseline", clf), ("Augmented", robust)]:
            p = model.predict(Z)
            preds[mode, title] = p
            results.append(
                [
                    mode,
                    title,
                    accuracy_score(truth, p),
                    f1_score(truth, p, average="macro"),
                ]
            )
scores = pd.DataFrame(results, columns=["Condition", "Model", "Accuracy", "MacroF1"])
scores.to_csv("scores.csv", index=False)
print(scores.round(4).to_string(index=False))
baseline = preds["12 px", "Baseline"]
assisted = preds["12 px", "Augmented"]
cm = confusion_matrix(truth, baseline, labels=classes)
np.fill_diagonal(cm, 0)
i, j = np.unravel_index(cm.argmax(), cm.shape)
print("Most frequent 12 px error:", classes[i], "to", classes[j], cm[i, j])
report = pd.DataFrame(
    {"File": test.Path, "Limit": truth, "Baseline12": baseline, "Augmented12": assisted}
)
report.to_csv("predictions.csv", index=False)
paper, ink, mint, amber = "#F7F5ED", "#122536", "#006E66", "#BB4628"
wide = scores.pivot(index="Condition", columns="Model", values="MacroF1").loc[modes]
fig = plt.figure(figsize=(12, 6.2), facecolor=paper)
fig.text(
    0.05, 0.88, "Can a smaller training image help?", size=23, weight="bold", color=ink
)
fig.text(
    0.05,
    0.81,
    "Macro F1 across eight speed limits   /   score on the same test signs",
    size=12,
    color=ink,
)
for j, mode in enumerate(modes):
    left = 0.052 + j * 0.155
    box = fig.add_axes([left, 0.52, 0.119, 0.23])
    ix = int(np.flatnonzero(truth == classes[i])[0])
    box.imshow(
        change(T[ix : ix + 1], mode)[0],
        cmap="gray",
        vmin=0,
        vmax=255,
        interpolation="nearest",
    )
    box.axis("off")
    fig.text(left + 0.059, 0.466, mode, ha="center", color=ink, size=13, weight="bold")
    for row, title in enumerate(["Baseline", "Augmented"]):
        val = wide.loc[mode, title]
        col = [amber, mint][row]
        bottom = 0.34 - 0.105 * row
        fig.add_artist(
            plt.Rectangle(
                (left, bottom), 0.119, 0.07, transform=fig.transFigure, color=col
            )
        )
        fig.text(
            left + 0.059,
            bottom + 0.035,
            f"{val:.3f}",
            color="white",
            weight="bold",
            ha="center",
            va="center",
            size=14,
        )
    diff = wide.loc[mode, "Augmented"] - wide.loc[mode, "Baseline"]
    fig.text(
        left + 0.059,
        0.16,
        f"{diff:+.3f}",
        ha="center",
        color=mint if diff > 0 else amber,
        weight="bold",
        size=13,
    )
fig.text(0.05, 0.063, "BASELINE", color=amber, weight="bold", size=11)
fig.text(0.19, 0.063, "WITH 12 PX TRAINING", color=mint, weight="bold", size=11)
fig.text(
    0.44,
    0.063,
    "Bottom row = change in macro F1. Images show one fixed test example.",
    color=ink,
    size=10,
)
fig.savefig("stress.png", dpi=125)


def inspect_errors(limit=50, predicted=30):
    selected = np.flatnonzero((truth == limit) & (baseline == predicted))
    if not len(selected):
        print("No matching errors. Try another pair.")
        return
    fig = plt.figure(figsize=(12, 5.2), facecolor=ink)
    fig.text(
        0.042,
        0.86,
        f"{limit} read as {predicted}   /   {len(selected)} errors",
        size=23,
        color=paper,
        weight="bold",
    )
    fig.text(
        0.043,
        0.77,
        "First matching test images in filename order. The lower row is the input after downsampling and resizing.",
        color="#CFDBE4",
        size=11,
    )
    for idx, k in enumerate(selected[:6]):
        x = 0.158 + 0.138 * idx
        for row, A in enumerate([T[k], change(T[k : k + 1], "12 px")[0]]):
            a = fig.add_axes([x, 0.44 - 0.292 * row, 0.11, 0.255])
            a.imshow(A, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
            a.axis("off")
        fig.text(
            x + 0.055,
            0.065,
            str(assisted[k]),
            ha="center",
            size=15,
            color="#6FE2BE" if assisted[k] == limit else "#FFA374",
            weight="bold",
        )
    for bottom, txt in zip([0.56, 0.275, 0.065], ["Original", "12 px", "New guess"]):
        fig.text(0.043, bottom, txt, color=paper, size=12, weight="bold")
    fig.savefig("errors.png", dpi=125)
    print(
        "Corrected on this subset:",
        int((assisted[selected] == limit).sum()),
        "of",
        len(selected),
    )


inspect_errors(50, 30)
