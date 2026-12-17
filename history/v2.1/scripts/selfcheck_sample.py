"""Step 3f: pick 100 messages for the self-consistency check.

Written by Claude at David's request (2026-12-09).

One model labels these 100 twice (scripts/pilot_label.py with --tag=run1 and
--tag=run2); scripts/pilot_kappa.py then compares the two runs. Disagreement
between two runs of the SAME model is label noise: a ceiling on how well the
encoder can ever copy the teacher.

60 synthetic TRAIN messages (15 per tier) + 40 real ones (20 first, 20 later).
Skips the ids quoted in data/FIELDS.md and the messages of pilots #1 and #2,
so nothing here could be copied from the rubric or tuned on.

Output: data/raw/selfcheck/sample.jsonl (gitignored). Run from build/option-8:
    .venv\\Scripts\\python.exe scripts/selfcheck_sample.py
"""
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
MESSAGES = ROOT / "data" / "messages.jsonl"
HISTORY = RAW / "history_clean.jsonl"
FIELDS_MD = ROOT / "data" / "FIELDS.md"
OUT = RAW / "selfcheck" / "sample.jsonl"

SEED = 11
PER_TIER = 15
N_REAL_FIRST, N_REAL_LATER = 20, 20
NOT_USER_TEXT = "This session is being continued from a previous conversation"


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    rng = random.Random(SEED)
    used = [r for d in ["pilot", "pilot2"] for r in read_jsonl(RAW / d / "sample.jsonl")]
    skip_ids = set(re.findall(r"\br\d{4}\b", FIELDS_MD.read_text(encoding="utf-8")))
    skip_ids |= {r["id"] for r in used}
    skip_text = {r["message"] for r in used}

    sample = []
    train = [r for r in read_jsonl(MESSAGES) if r["split"] == "train" and r["id"] not in skip_ids]
    for tier in [1, 2, 3, 4]:
        rows = [r for r in train if r["tier"] == tier]
        for r in rng.sample(rows, PER_TIER):
            sample.append({"id": r["id"], "source": "synthetic", "message": r["message"]})

    history = [r for r in read_jsonl(HISTORY)
               if NOT_USER_TEXT not in r["message"] and r["message"] not in skip_text]
    firsts = [r for r in history if r["first"]]
    laters = [r for r in history if not r["first"]]
    picked = rng.sample(firsts, N_REAL_FIRST) + rng.sample(laters, N_REAL_LATER)
    for i, r in enumerate(picked):
        sample.append({"id": f"s{i:03d}", "source": "real", "message": r["message"]})

    rng.shuffle(sample)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for row in sample:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"skipped {len(skip_ids)} ids (rubric examples + pilots); wrote {len(sample)} to "
          f"{OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
