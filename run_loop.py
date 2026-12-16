# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Manager agent: runs every text x noise condition through EN->FR->HE->EN and the judge.

Each step is one fresh `claude -p` call (clean context, "born and dies").
Every intermediate text goes to runs/log-<V>.jsonl, one row per loop to results/<V>.csv.

Usage: uv run run_loop.py --version A [--workers 4] [--texts t1 t2]
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import judge_tools
from noise import apply_noise

ROOT = Path(__file__).parent
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
SEED = 42
CHAIN = [("fr", "haiku"), ("he", "haiku"), ("en", "haiku")]
JUDGE_MODEL = "sonnet"
FIELDS = ["text", "noise", "level", "cosine_sim", "levenshtein_sim", "judge_score",
          "meaning_preserved", "input_tokens", "output_tokens", "cost_usd", "seconds"]
CLAUDE = shutil.which("claude")
log_lock, metrics_lock = threading.Lock(), threading.Lock()


def call_claude(model, system_prompt, text, retries=3):
    """One clean agent call. Returns (reply, input_tokens, output_tokens, cost_usd)."""
    cmd = [CLAUDE, "-p", "--model", model, "--system-prompt", system_prompt,
           "--output-format", "json", "--no-session-persistence"]
    for attempt in range(retries):
        proc = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8")
        try:
            data = json.loads(proc.stdout)
            if not data.get("is_error"):
                u = data.get("usage", {})
                tokens_in = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                             + u.get("cache_read_input_tokens", 0))
                return (data["result"].strip(), tokens_in, u.get("output_tokens", 0),
                        data.get("total_cost_usd", 0.0))
        except (json.JSONDecodeError, KeyError):
            pass
        time.sleep(5 * (attempt + 1))  # rate limit / transient error
    raise RuntimeError(f"claude failed: {proc.stderr[:300] or proc.stdout[:300]}")


def parse_judge(reply):
    match = re.search(r"\{.*\}", reply, re.DOTALL)
    try:
        return json.loads(match.group(0))
    except (AttributeError, json.JSONDecodeError):
        # broken JSON (e.g. unescaped quotes in "reason"): pull the key fields out directly
        score = re.search(r'"score"\s*:\s*(\d)', reply)
        kept = re.search(r'"meaning_preserved"\s*:\s*(true|false)', reply)
        return {"score": int(score.group(1)) if score else None,
                "meaning_preserved": kept.group(1) == "true" if kept else None,
                "parse_error": True}


def log(version, record):
    with log_lock, open(ROOT / "runs" / f"log-{version}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_one(version, prompts, text_path, kind, level):
    start = time.time()
    original = text_path.read_text(encoding="utf-8").strip()
    noisy = apply_noise(original, kind, level, SEED)
    record = {"text": text_path.stem, "noise": kind, "level": level, "seed": SEED,
              "original": original, "noisy": noisy}
    tok_in = tok_out = cost = 0
    current = noisy
    for lang, model in CHAIN:
        current, i, o, c = call_claude(model, prompts[lang], current)
        record[f"translator_{lang}"] = current
        tok_in, tok_out, cost = tok_in + i, tok_out + o, cost + c
    final = current
    with metrics_lock:  # one embedding model shared by all threads
        m = judge_tools.metrics(original, final)
    judge_input = (f"ORIGINAL:\n{original}\n\nFINAL:\n{final}\n\n"
                   f"judge_tools.py metrics: {json.dumps(m)}")
    reply, i, o, c = call_claude(JUDGE_MODEL, prompts["judge"], judge_input)
    verdict = parse_judge(reply)
    tok_in, tok_out, cost = tok_in + i, tok_out + o, cost + c
    record.update(final=final, metrics=m, judge=verdict, judge_raw=reply)
    log(version, record)
    return {"text": text_path.stem, "noise": kind, "level": level,
            "cosine_sim": m["cosine_sim"], "levenshtein_sim": m["levenshtein_sim"],
            "judge_score": verdict.get("score"), "meaning_preserved": verdict.get("meaning_preserved"),
            "input_tokens": tok_in, "output_tokens": tok_out, "cost_usd": round(cost, 5),
            "seconds": round(time.time() - start, 1)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--version", required=True, choices=["A", "B"])
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--texts", nargs="*", help="e.g. t1 t2 (default: all)")
    a = p.parse_args()
    if not CLAUDE:
        raise SystemExit("claude CLI not found on PATH")

    vdir = ROOT / "versions" / a.version
    prompts = {lang: (vdir / f"translator-{lang}.md").read_text(encoding="utf-8").strip()
               for lang, _ in CHAIN}
    prompts["judge"] = (ROOT / "versions" / "judge.md").read_text(encoding="utf-8").strip()
    texts = sorted((ROOT / "texts").glob("t*.txt"))
    if a.texts:
        texts = [t for t in texts if t.stem in a.texts]

    out = ROOT / "results" / f"{a.version}.csv"
    rows = list(csv.DictReader(out.open(encoding="utf-8"))) if out.exists() else []
    done = {(r["text"], r["noise"], float(r["level"])) for r in rows}  # resume support
    jobs = [(t, k, lv) for t in texts for k, lv in CONDITIONS if (t.stem, k, lv) not in done]
    total = len(jobs) + len(done)
    judge_tools.metrics("warm up", "warm up")  # load the model before the threads start

    started = time.time()
    with ThreadPoolExecutor(a.workers) as pool:
        futures = [pool.submit(run_one, a.version, prompts, t, k, lv) for t, k, lv in jobs]
        for fut in futures:
            row = fut.result()
            rows.append(row)
            ok = "OK" if row["meaning_preserved"] else "FAIL"
            print(f"[{len(rows):2}/{total}] {row['text']} {row['noise']:4} {row['level']:.1f} "
                  f"cos {row['cosine_sim']:.2f} judge {row['judge_score']} {ok}", flush=True)
            with out.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                w.writeheader()
                w.writerows(rows)

    tin = sum(int(r["input_tokens"]) for r in rows)
    tout = sum(int(r["output_tokens"]) for r in rows)
    cost = sum(float(r["cost_usd"]) for r in rows)
    mins, secs = divmod(int(time.time() - started), 60)
    print(f"saved results/{a.version}.csv - runs/log-{a.version}.jsonl")
    print(f"{4 * len(rows)} calls - {tin / 1000:.0f}k tokens in - {tout / 1000:.1f}k out - "
          f"${cost:.2f} - {mins}m{secs:02d}s")


if __name__ == "__main__":
    main()
