# Evals: a translation loop that tests itself

Class exercise for the lecture "How do you know an agent is good?" (Dr. Yoram Segal).
Three translator agents (EN→FR→HE→EN), each in a clean context, plus a separate judge agent.
We inject controlled noise, score every loop with three judges, check the judges against
human labels and run an A/B test between two prompt versions.

**Summary and conclusions: [evals.md](evals.md)**

## Results
![noise sensitivity, version A](results/noise-A.png)
![noise sensitivity, version B](results/noise-B.png)

A/B test ([results/ab.md](results/ab.md)): judge score A 1.85 → B 2.80, p = 0.003.

![A/B test](results/screenshots/ab-test.png)

Judges vs labels ([results/confusion.md](results/confusion.md)); labels made by Claude, not humans:

![confusion matrices](results/confusion.png)

### Runs (manager agent console output)
![run A](results/screenshots/run-A.png)
![run B](results/screenshots/run-B.png)

## Run it
```bash
uv run noise.py texts/t4.txt --type word --level 0.2 --seed 42
uv run judge_tools.py texts/t1.txt texts/t2.txt
uv run run_loop.py --version A      # 20 loops, ~80 claude -p calls, resumes if interrupted
uv run run_loop.py --version B
uv run plot.py --version A
uv run confusion.py --sheet         # blind labelling sheet -> results/human.csv
uv run confusion.py                 # after labelling
uv run ab_test.py
```

## Files
```
.claude/agents/   translator-fr|he|en.md, judge.md
versions/         A/, B/ (prompt bodies used by run_loop.py), judge.md
texts/            t1..t4.txt
noise.py  judge_tools.py  run_loop.py  plot.py  confusion.py  ab_test.py
runs/             t1-loop.md, log-A.jsonl, log-B.jsonl, console output
results/          A.csv, B.csv, noise-A.png, noise-B.png, human.csv, ab.md, confusion.md/.png
evals.md
```
