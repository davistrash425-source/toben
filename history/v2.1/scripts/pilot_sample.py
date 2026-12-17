"""Step 3d, part 1: pick the 30 pilot messages.

Written by Claude at David's request (2026-12-09).

20 synthetic messages from the TRAIN split (5 per tier, so every tier is
covered) and 10 of David's real messages from data/raw/history_clean.jsonl.
The tier is NOT written to the sample: the labellers must not see it.

Output: data/raw/pilot/sample.jsonl  (inside data/raw/, so it is gitignored:
it holds real messages and the repo is public).

Run from build/option-8:
    .venv\\Scripts\\python.exe scripts/pilot_sample.py
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MESSAGES = ROOT / "data" / "messages.jsonl"
HISTORY = ROOT / "data" / "raw" / "history_clean.jsonl"
OUT = ROOT / "data" / "raw" / "pilot" / "sample.jsonl"

SEED = 42            # same seed -> same 30 messages every run
PER_TIER = 5         # synthetic: 5 per tier x 4 tiers = 20
N_REAL = 10          # real messages from David's history

# Compaction summaries are written by Claude Code, not by David.
NOT_USER_TEXT = "This session is being continued from a previous conversation"


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    rng = random.Random(SEED)
    sample = []

    # 1. Synthetic, train split only (val and test stay untouched).
    train = [r for r in read_jsonl(MESSAGES) if r["split"] == "train"]
    for tier in [1, 2, 3, 4]:
        rows = [r for r in train if r["tier"] == tier]
        for r in rng.sample(rows, PER_TIER):
            sample.append({"id": r["id"], "source": "synthetic", "message": r["message"]})

    # 2. Real: half first messages, half later ones (later ones test `standalone`).
    history = [r for r in read_jsonl(HISTORY) if NOT_USER_TEXT not in r["message"]]
    firsts = [r for r in history if r["first"]]
    laters = [r for r in history if not r["first"]]
    picked = rng.sample(firsts, N_REAL // 2) + rng.sample(laters, N_REAL - N_REAL // 2)
    for i, r in enumerate(picked):
        sample.append({"id": f"h{i:03d}", "source": "real", "message": r["message"]})

    # Shuffle so the labellers don't see all tier-1 messages in a row.
    rng.shuffle(sample)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for row in sample:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(sample)} messages to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
