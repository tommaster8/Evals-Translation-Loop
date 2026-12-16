# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "matplotlib"]
# ///
"""Judging the judges: two confusion matrices against the human labels.

Joins results/human.csv (human_kept = yes/no) with results/A.csv by id.
Positive = meaning kept. Judges: (1) judge agent meaning_preserved, (2) cosine_sim >= 0.85.
Writes results/confusion.md and results/confusion.png.

Usage: uv run confusion.py         (score the labelled sheet)
       uv run confusion.py --sheet (create the blind labelling sheet)
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).parent
RES = ROOT / "results"
COSINE_THRESHOLD = 0.85
SHEET_ROWS = 10
# who filled human_kept; shown in confusion.md so the labels are never mistaken for human ones
LABELLED_BY = ("Claude (an LLM), at the student's request - NOT a human labeller, "
               "and not blind: it had already seen some judge outputs while debugging")


def load_a():
    a = pd.read_csv(RES / "A.csv")
    a["id"] = range(1, len(a) + 1)
    return a


def make_sheet():
    """Blind sheet: original + final only, no scores. At least 4 rows from 40% noise."""
    import json
    finals = {}
    for line in (ROOT / "runs" / "log-A.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        finals[(r["text"], r["noise"], float(r["level"]))] = (r["original"], r["final"])
    a = load_a()
    heavy = a[a["level"] == 0.4].sample(4, random_state=1)
    rest = a.drop(heavy.index).sample(SHEET_ROWS - 4, random_state=1)
    picked = pd.concat([heavy, rest]).sample(frac=1, random_state=1)
    rows = [{"id": r.id, "original": finals[(r.text, r.noise, float(r.level))][0],
             "final": finals[(r.text, r.noise, float(r.level))][1], "human_kept": ""}
            for r in picked.itertuples()]
    pd.DataFrame(rows).to_csv(RES / "human.csv", index=False, encoding="utf-8-sig")
    print(f"wrote results/human.csv ({len(rows)} rows) - fill human_kept with yes/no")


def matrix(pred, truth):
    tp = int((pred & truth).sum())
    fp = int((pred & ~truth).sum())
    fn = int((~pred & truth).sum())
    tn = int((~pred & ~truth).sum())
    n = tp + fp + fn + tn
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "acc": (tp + tn) / n,
            "prec": tp / (tp + fp) if tp + fp else float("nan"),
            "rec": tp / (tp + fn) if tp + fn else float("nan")}


def score():
    human = pd.read_csv(RES / "human.csv", encoding="utf-8-sig")
    if human["human_kept"].isna().any():
        sys.exit("human.csv still has empty human_kept cells - label every row yes/no first")
    df = human[["id", "human_kept"]].merge(load_a(), on="id")
    truth = df["human_kept"].str.strip().str.lower().eq("yes")
    judges = {
        "judge agent": df["meaning_preserved"].astype(str).str.lower().eq("true"),
        f"cosine >= {COSINE_THRESHOLD}": df["cosine_sim"] >= COSINE_THRESHOLD,
    }
    results = {name: matrix(pred, truth) for name, pred in judges.items()}

    lines = ["# Confusion matrices vs labels", "",
             f"{len(df)} rows. Positive = meaning kept.",
             f"**Labels by: {LABELLED_BY}.**", "",
             "| judge | TP | FP | FN | TN | acc | prec | rec |", "|---|---|---|---|---|---|---|---|"]
    for name, m in results.items():
        lines.append(f"| {name} | {m['TP']} | {m['FP']} | {m['FN']} | {m['TN']} | "
                     f"{m['acc']:.2f} | {m['prec']:.2f} | {m['rec']:.2f} |")
    lines.append("")
    for name, pred in judges.items():
        fps = df[pred & ~truth]
        for r in fps.itertuples():
            lines.append(f"- FP of **{name}**: id {r.id} ({r.text}, {r.noise} {r.level}) - "
                         f"passed but the labeller said the meaning broke (cosine {r.cosine_sim:.2f})")
    best = max(results, key=lambda k: results[k]["acc"])
    lines += ["", f"**Agrees more with the labels: {best}** (accuracy {results[best]['acc']:.2f})."]
    (RES / "confusion.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, (name, m) in zip(axes, results.items()):
        grid = [[m["TP"], m["FN"]], [m["FP"], m["TN"]]]
        ax.imshow(grid, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, grid[i][j], ha="center", va="center", fontsize=16)
        ax.set_xticks([0, 1], ["judge: kept", "judge: broken"])
        ax.set_yticks([0, 1], ["human: kept", "human: broken"])
        ax.set_title(f"{name}\nacc {m['acc']:.2f}")
    fig.tight_layout()
    fig.savefig(RES / "confusion.png", dpi=150)


if __name__ == "__main__":
    make_sheet() if "--sheet" in sys.argv else score()
