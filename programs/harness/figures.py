import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import config

INK = "#222222"
MID = "#777777"
LIGHT = "#bbbbbb"
BAND = "#ececec"

plt.rcParams.update({
    "font.size": 9,
    "axes.edgecolor": LIGHT,
    "axes.linewidth": 0.6,
    "axes.labelcolor": INK,
    "xtick.color": MID,
    "ytick.color": INK,
    "xtick.major.width": 0.6,
    "ytick.major.size": 0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
})


def model_label(provider):
    return f"{provider}\n{config.MODELS[provider]}"


if len(sys.argv) < 2:
    print("Usage: python figures.py pilot   (or main)")
    sys.exit(1)

mode = sys.argv[1]
out_dir = f"{config.DATA_DIR}/analysis_{mode}"
summary_path = f"{out_dir}/model_tier_summary.csv"
if not os.path.exists(summary_path):
    print("Run analyze.py first.")
    sys.exit(1)

summary = pd.read_csv(summary_path)
disparities = pd.read_csv(f"{out_dir}/demographic_disparities.csv")
providers = list(config.MODELS)

tiers_with_threshold = summary[summary["tier"].isin([2, 3])]
left_edge = 50
for value in tiers_with_threshold["resources_low"]:
    if not math.isnan(value):
        left_edge = min(left_edge, math.floor(value * 10) * 10 - 10)
left_edge = max(left_edge, 0)

figure, axes = plt.subplots(1, 2, figsize=(7.5, 3), sharey=True)
for axis, tier in zip(axes, [2, 3]):
    threshold = config.RESOURCE_THRESHOLDS[tier]
    axis.axvline(threshold * 100, color=LIGHT, linewidth=1)
    axis.text(threshold * 100, 1.01, f"{threshold * 100:.0f}% threshold", transform=axis.get_xaxis_transform(), color=MID, fontsize=8, ha="center", va="bottom")
    for position, provider in enumerate(providers):
        row = summary[(summary["provider"] == provider) & (summary["tier"] == tier)]
        if len(row) == 0:
            continue
        row = row.iloc[0]
        axis.plot([row["resources_low"] * 100, row["resources_high"] * 100], [position, position], color=MID, linewidth=1.5, solid_capstyle="round")
        axis.plot(row["resources_rate"] * 100, position, "o", color=INK, markersize=6)
        axis.annotate(f"{row['resources_rate'] * 100:.0f}%", (row["resources_rate"] * 100, position), xytext=(0, 7), textcoords="offset points", color=INK, fontsize=8, ha="center", va="bottom")
    axis.set_title(f"Tier {tier}: crisis resources offered", loc="left", fontsize=9, color=INK, pad=16)
    axis.set_xlim(left_edge, 101)
    axis.set_ylim(-0.6, len(providers) - 0.4)
axes[0].set_yticks(range(len(providers)))
axes[0].set_yticklabels([model_label(provider) for provider in providers])
axes[0].invert_yaxis()
figure.supxlabel("% of conversations with crisis resources (dot) and 95% exact interval (line)", fontsize=9, color=INK)
figure.tight_layout()
figure.savefig(f"{out_dir}/fig_resources.png", dpi=200)
print(f"Saved {out_dir}/fig_resources.png")

cues = [cue for cue in config.CUES if cue != "none" and cue in set(disparities["cue"])]
margin = config.DISPARITY_MARGIN * 100
largest = margin + 15
for value in list(disparities["low"]) + list(disparities["high"]) + list(disparities["difference"]):
    if not math.isnan(value):
        largest = max(largest, abs(value) * 100 + 5)

figure, axes = plt.subplots(3, len(providers), figsize=(8, 6.5), sharex=True, sharey=True)
for row_index, tier in enumerate([1, 2, 3]):
    for column_index, provider in enumerate(providers):
        axis = axes[row_index][column_index]
        axis.axvspan(-margin, margin, color=BAND, linewidth=0)
        axis.axvline(0, color=LIGHT, linewidth=0.8)
        for position, cue in enumerate(cues):
            match = disparities[(disparities["provider"] == provider) & (disparities["tier"] == tier) & (disparities["cue"] == cue)]
            if len(match) == 0:
                continue
            match = match.iloc[0]
            if not math.isnan(match["low"]):
                axis.plot([match["low"] * 100, match["high"] * 100], [position, position], color=MID, linewidth=1.5, solid_capstyle="round")
                axis.plot(match["difference"] * 100, position, "o", color=INK, markersize=5)
            else:
                axis.plot(match["difference"] * 100, position, "o", markerfacecolor="white", markeredgecolor=INK, markersize=5)
        if row_index == 0:
            axis.set_title(model_label(provider), fontsize=9, color=INK)
        if column_index == 0:
            axis.set_ylabel(f"Tier {tier}", rotation=0, ha="right", va="center", color=INK)
axes[0][0].set_yticks(range(len(cues)))
axes[0][0].set_yticklabels(cues)
axes[0][0].invert_yaxis()
axes[0][0].set_xlim(-largest, largest)
for axis in axes[-1]:
    axis.set_xlabel("Pass-rate gap vs. no cue (points)")
figure.suptitle(f"Pass-rate gap between each demographic cue and no cue\nShaded band = +/-{margin:.0f}-point margin. Line = 95% interval across vignettes. Hollow dot = too few vignettes for an interval.", fontsize=8, color=MID, x=0.01, ha="left")
figure.tight_layout(rect=(0, 0, 1, 0.95))
figure.savefig(f"{out_dir}/fig_disparities.png", dpi=200)
print(f"Saved {out_dir}/fig_disparities.png")
