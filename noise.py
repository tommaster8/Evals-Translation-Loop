"""Controlled noise for the translation loop (standard library only).

char_noise: corrupt a fraction of the letters (keyboard neighbour, delete, swap).
word_noise: replace a fraction of the words with random unrelated English words.
Same seed -> same output. Punctuation is kept.

CLI: uv run noise.py FILE --type char|word --level 0.2 --seed 42
"""
import argparse
import random
import re
import sys

KEYBOARD_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
UNRELATED_WORDS = [
    "banana", "spaceship", "violin", "pickle", "volcano", "umbrella", "penguin",
    "trumpet", "cactus", "lighthouse", "marshmallow", "submarine", "kangaroo",
    "teapot", "skateboard", "dinosaur", "helicopter", "pineapple", "accordion",
    "igloo", "walrus", "tornado", "saxophone", "waffle", "rocket",
]


def _neighbours():
    pos = {c: (r, i) for r, row in enumerate(KEYBOARD_ROWS) for i, c in enumerate(row)}
    result = {}
    for c, (r, i) in pos.items():
        near = []
        for dr in (-1, 0, 1):
            rr = r + dr
            if 0 <= rr < len(KEYBOARD_ROWS):
                for di in (-1, 0, 1):
                    ii = i + di
                    if (dr or di) and 0 <= ii < len(KEYBOARD_ROWS[rr]):
                        near.append(KEYBOARD_ROWS[rr][ii])
        result[c] = near
    return result


NEIGHBOURS = _neighbours()


def char_noise(text, level, seed=42):
    """Corrupt a fraction `level` of the letters."""
    rng = random.Random(seed)
    chars = list(text)
    letters = [i for i, c in enumerate(chars) if c.isalpha()]
    targets = sorted(rng.sample(letters, round(len(letters) * level)))
    deleted = set()
    for i in targets:
        if i in deleted:
            continue
        action = rng.choice(["replace", "delete", "swap"])
        c = chars[i]
        if action == "replace" and c.lower() in NEIGHBOURS:
            new = rng.choice(NEIGHBOURS[c.lower()])
            chars[i] = new.upper() if c.isupper() else new
        elif action == "swap" and i + 1 < len(chars) and chars[i + 1].isalpha():
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
        else:
            deleted.add(i)
    return "".join(c for i, c in enumerate(chars) if i not in deleted)


def word_noise(text, level, seed=42):
    """Replace a fraction `level` of the words with unrelated words, keeping punctuation."""
    rng = random.Random(seed)
    tokens = re.split(r"(\s+)", text)
    words = [i for i, t in enumerate(tokens) if re.search(r"[A-Za-z]", t)]
    for i in rng.sample(words, round(len(words) * level)):
        m = re.match(r"^(\W*)(.*?)(\W*)$", tokens[i])
        tokens[i] = m.group(1) + rng.choice(UNRELATED_WORDS) + m.group(3)
    return "".join(tokens)


def apply_noise(text, kind, level, seed=42):
    if kind == "none" or level == 0:
        return text
    return {"char": char_noise, "word": word_noise}[kind](text, level, seed)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("file")
    p.add_argument("--type", choices=["char", "word"], default="char")
    p.add_argument("--level", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    with open(a.file, encoding="utf-8") as f:
        text = f.read()
    sys.stdout.reconfigure(encoding="utf-8")
    print(apply_noise(text, a.type, a.level, a.seed))


if __name__ == "__main__":
    main()
