# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib", "pandas"]
# ///
"""Sensitivity plot: score vs noise level, one panel per noise type, one line per metric.

Usage: uv run plot.py [--version A]  -> results/noise-<V>.png
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).parent
METRICS = [("cosine_sim", "cosine_sim"), ("levenshtein_sim", "levenshtein_sim"),
           ("judge_norm", "judge_score / 5")]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--version", default="A")
    a = p.parse_args()
    df = pd.read_csv(ROOT / "results" / f"{a.version}.csv")
    df["judge_norm"] = df["judge_score"] / 5

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, kind in zip(axes, ["char", "word"]):
        # the clean run (level 0) is the starting point of both panels
        sub = df[(df["noise"] == kind) | (df["level"] == 0)]
        means = sub.groupby("level")[[m for m, _ in METRICS]].mean()
        for col, label in METRICS:
            ax.plot(means.index * 100, means[col], marker="o", label=label)
        ax.set_title(f"{kind} noise")
        ax.set_xlabel("noise level (%)")
        ax.set_xticks([0, 20, 40])
        ax.set_ylim(0, 1.05)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("score (0-1, mean over texts)")
    axes[1].legend(loc="lower left")
    fig.suptitle(f"Translation loop EN→FR→HE→EN: where does the agent break? (version {a.version})")
    fig.tight_layout()
    out = ROOT / "results" / f"noise-{a.version}.png"
    fig.savefig(out, dpi=150)
    print(f"saved {out.relative_to(ROOT)}")
    print(df.groupby(["noise", "level"])[[m for m, _ in METRICS]].mean().round(3).to_string())


if __name__ == "__main__":
    main()
