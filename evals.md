# Evals: the EN→FR→HE→EN translation loop

## 1. Setup
- **Agents** ([.claude/agents](.claude/agents)): `translator-fr`, `translator-he`, `translator-en` (haiku, one fresh `claude -p` call per step, clean context) and `judge` (sonnet; sees only ORIGINAL + FINAL + metrics).
- **Prompts:** version A = one line ([versions/A](versions/A)); version B = role + silent checklist of names/numbers/dates/negations + strict format ([versions/B](versions/B)).
- **Test set** ([texts](texts)), field: psychology, fictitious names: t1 academic abstract, t2 news item, t3 idiom-rich paragraph, t4 factual text (2 names, numbers, a date, "never" / "did not").
- **Noise grid** ([noise.py](noise.py), seed 42, applied before translator-fr only): none, char 20%, char 40%, word 20%, word 40% → 4 × 5 = 20 loops per version.

## 2. Results
| | judge score (1-5) | meaning kept | cosine | levenshtein |
|---|---|---|---|---|
| **A** | 1.85 | 5/20 | 0.72 | 0.58 |
| **B** | 2.80 | 10/20 | 0.78 | 0.68 |

- Sensitivity: [noise-A.png](results/noise-A.png), [noise-B.png](results/noise-B.png). **Word noise hurts much more than char noise**: translators repair typos, but random words get translated faithfully ("120 kettles", "Cactus Trumpet University"). At word 40% even cosine collapses.
- The metrics **disagree on char noise**: cosine *rises* (0.69 → 0.91 in A) while the judge score *falls* (0.55 → 0.35). Cosine is blind to swapped names and changed numbers (t4 char 40%: Noa Bar → "Nak Bar", 10 → 12 years, cosine 0.88).
- A/B ([ab.md](results/ab.md)): judge score A 1.85 → B 2.80, **p = 0.003**, effect size 0.72 → we reject H0. Cosine +0.05, p = 0.24 → may be chance.
- Judges vs labels ([confusion.md](results/confusion.md), 10 rows, 4+ from 40% noise): judge agent acc **0.90** (prec 1.00, rec 0.50); cosine ≥ 0.85 acc **0.60** (prec 0.33). Cosine passed 4 broken outputs (FP), e.g. t2 char 40% at cosine 0.94 with a changed name and an invented claim. **Caveat:** the labels in [human.csv](results/human.csv) were made by Claude at the student's request, not by humans, and not blind, so this is a judge-vs-LLM check, not a human one.
- Raw data: [A.csv](results/A.csv), [B.csv](results/B.csv), every intermediate text in [runs/log-A.jsonl](runs/log-A.jsonl) / [log-B.jsonl](runs/log-B.jsonl); context-leak test in [t1-loop.md](runs/t1-loop.md).

## 3. When does each metric lie?
- **Levenshtein** punishes good paraphrases ("reduction" → "decrease") and rewards character overlap even when the meaning flipped (R3 test: 0.76 for "approved" vs "did not approve").
- **Cosine** says "similar" when the topic is the same but names, numbers or a "not" changed (t4 word 40%: cosine 0.91, but surname changed, 10 → 3 years, the "never claimed" caveat lost).
- **Judge agent** is the strictest and catches invented text ("You are Haiku 5.5." leaked into a clean t4 run), but it is itself a model: same input can get a different score, and its JSON broke once (fixed with a fallback parser).

## 4. 10/90 audit (cost from the CSVs; judge share measured on 4 sample calls, $0.064/call)
Costs are Claude Code's estimate at API list prices; the runs actually went through a Claude Pro subscription (no API billing), so read them as relative weights.

| | calls | input tokens | cost |
|---|---|---|---|
| **Product**: version A translators | 60 | ~2.24M | ~$0.20 |
| **Testing**: A judge | 20 | ~0.74M | ~$1.29 |
| **Testing**: version B (translators + judge) | 80 | 3.09M | $1.54 |
| **Testing**: B loops lost to a crash + re-run (est.) | ~36 | — | ~$0.69 |
| **Testing**: judge-cost measurement | 4 | 0.15M | $0.26 |

Product ≈ **5%**, testing ≈ **95%** of the money. Even sharper than 10/90, because one sonnet judge call costs ~10× a haiku translation.

## 5. Limits
Only 4 texts, 1 seed (no error bars), 10 labels made by an LLM instead of humans, one judge model, one repeat per condition. The clean t1 run collapsed once (Hebrew output unrelated to the source), so a single run can be an outlier. The judge cost split is an estimate from 4 calls.

## 6. Next steps (bonus / homework)
More texts (incl. a Hebrew source), noise 0-50% in steps of 10, seeds 42/43/44 for error bars, 40+ labels from two labellers (Cohen's kappa), a cosine-threshold sweep, a second A/B (e.g. haiku vs sonnet judge), and logging translator vs judge cost per call.
