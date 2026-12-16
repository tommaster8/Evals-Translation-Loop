# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "numpy"]
# ///
"""A/B test: is version B better than version A?

Pairs results/A.csv and results/B.csv by (text, noise, level).
H0: B is not better than A. Paired permutation test (10,000 random sign flips,
seed 0, one-sided p) on judge_score and cosine_sim. Writes results/ab.md.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
KEYS = ["text", "noise", "level"]
N_PERM = 10_000


def permutation_test(diff, rng):
    observed = diff.mean()
    signs = rng.choice([-1, 1], size=(N_PERM, len(diff)))
    null = (signs * diff).mean(axis=1)
    p = (np.sum(null >= observed) + 1) / (N_PERM + 1)
    sd = diff.std(ddof=1)
    effect = observed / sd if sd > 0 else 0.0
    return observed, p, effect


def main():
    a = pd.read_csv(ROOT / "results" / "A.csv")
    b = pd.read_csv(ROOT / "results" / "B.csv")
    pairs = a.merge(b, on=KEYS, suffixes=("_A", "_B"))
    rng = np.random.default_rng(0)

    lines = ["# A/B test: version B vs version A", "",
             "H0: version B is not better than version A",
             f"pairs: {len(pairs)} ({pairs['text'].nunique()} texts x "
             f"{len(pairs) // pairs['text'].nunique()} noise conditions)",
             f"test: paired permutation, {N_PERM:,} sign flips, seed 0, one-sided", "",
             "| metric | mean A | mean B | diff (B-A) | p | effect size |",
             "|---|---|---|---|---|---|"]
    results = {}
    for metric in ["judge_score", "cosine_sim"]:
        diff = (pairs[f"{metric}_B"] - pairs[f"{metric}_A"]).to_numpy(dtype=float)
        mean_diff, p, effect = permutation_test(diff, rng)
        results[metric] = p
        lines.append(f"| {metric} | {pairs[f'{metric}_A'].mean():.3f} | "
                     f"{pairs[f'{metric}_B'].mean():.3f} | {mean_diff:+.3f} | {p:.3f} | {effect:.2f} |")

    def verdict(metric):
        if results[metric] < 0.05:
            return f"on {metric} we reject H0 (p<0.05)"
        return f"on {metric} we cannot reject H0 (p>0.05): the difference may be chance"

    lines += ["", f"Conclusion: {verdict('judge_score')}; {verdict('cosine_sim')}.", "",
              "Effect size = mean difference / SD of the differences. "
              "Not rejecting H0 means 'no proven improvement', not 'B is worse'."]
    text = "\n".join(lines) + "\n"
    (ROOT / "results" / "ab.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
