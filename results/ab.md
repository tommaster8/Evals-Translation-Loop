# A/B test: version B vs version A

H0: version B is not better than version A
pairs: 20 (4 texts x 5 noise conditions)
test: paired permutation, 10,000 sign flips, seed 0, one-sided

| metric | mean A | mean B | diff (B-A) | p | effect size |
|---|---|---|---|---|---|
| judge_score | 1.850 | 2.800 | +0.950 | 0.003 | 0.72 |
| cosine_sim | 0.724 | 0.776 | +0.051 | 0.238 | 0.18 |

Conclusion: on judge_score we reject H0 (p<0.05); on cosine_sim we cannot reject H0 (p>0.05): the difference may be chance.

Effect size = mean difference / SD of the differences. Not rejecting H0 means 'no proven improvement', not 'B is worse'.
