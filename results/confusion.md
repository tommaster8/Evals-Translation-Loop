# Confusion matrices vs labels

10 rows. Positive = meaning kept.
**Labels by: Claude (an LLM), at the student's request - NOT a human labeller, and not blind: it had already seen some judge outputs while debugging.**

| judge | TP | FP | FN | TN | acc | prec | rec |
|---|---|---|---|---|---|---|---|
| judge agent | 1 | 0 | 1 | 8 | 0.90 | 1.00 | 0.50 |
| cosine >= 0.85 | 2 | 4 | 0 | 4 | 0.60 | 0.33 | 1.00 |

- FP of **cosine >= 0.85**: id 13 (t3, char 0.4) - passed but the labeller said the meaning broke (cosine 0.86)
- FP of **cosine >= 0.85**: id 20 (t4, word 0.4) - passed but the labeller said the meaning broke (cosine 0.91)
- FP of **cosine >= 0.85**: id 18 (t4, char 0.4) - passed but the labeller said the meaning broke (cosine 0.88)
- FP of **cosine >= 0.85**: id 8 (t2, char 0.4) - passed but the labeller said the meaning broke (cosine 0.94)

**Agrees more with the labels: judge agent** (accuracy 0.90).
