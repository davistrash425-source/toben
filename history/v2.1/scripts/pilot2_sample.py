"""Step 3d, pilot #2: a HARDER sample than pilot #1.

Written by Claude at David's request (2026-12-09).

- 30 borderline synthetic TRAIN messages: the ones the Stage 2 router is least
  sure about. To get honest confidences on train rows, each row is scored by a
  model fitted on the OTHER train rows (5-fold cross-validation), never by a
  model that saw that row. Then the 30 rows with the lowest top probability.
- 20 more real messages (10 first, 10 later) from data/raw/history_clean.jsonl.
- Skips every id quoted in data/FIELDS.md and every message of pilot #1.

Output: data/raw/pilot2/sample.jsonl (gitignored). Run from build/option-8:
    .venv\\Scripts\\python.exe scripts/pilot2_sample.py
"""
import json
import random
import re
import sys
import warnings
from pathlib import Path

import mord
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from router8.data import load_rows, rows_in_split  # noqa: E402
from router8.features import build_nv_class_table, build_nv_task_table, build_table  # noqa: E402

FEATURES = ROOT / "data" / "nvidia_features_and_task.jsonl"
HISTORY = ROOT / "data" / "raw" / "history_clean.jsonl"
FIELDS_MD = ROOT / "data" / "FIELDS.md"
PILOT1 = ROOT / "data" / "raw" / "pilot" / "sample.jsonl"
OUT = ROOT / "data" / "raw" / "pilot2" / "sample.jsonl"

SEED = 7
N_BORDER = 30
N_REAL_FIRST, N_REAL_LATER = 10, 10
FOLDS = 5
NOT_USER_TEXT = "This session is being continued from a previous conversation"


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def features(rows):
    a, y = build_nv_class_table(rows)
    b, _ = build_nv_task_table(rows)
    c, _ = build_table(rows)
    return np.hstack([a, b, c]), np.array(y)


def cross_val_top_prob(rows):
    """Top tier probability for each row, from a model that never saw that row."""
    X, y = features(rows)
    order = np.random.RandomState(SEED).permutation(len(rows))
    top = np.zeros(len(rows))
    for k in range(FOLDS):
        held = order[k::FOLDS]
        fit = np.setdiff1d(order, held)
        model = mord.LogisticAT()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model.fit(X[fit], y[fit])
        top[held] = model.predict_proba(X[held]).max(axis=1)
    return top


def main():
    rng = random.Random(SEED)
    cited = set(re.findall(r"\br\d{4}\b", FIELDS_MD.read_text(encoding="utf-8")))
    pilot1 = read_jsonl(PILOT1)
    pilot1_ids = {r["id"] for r in pilot1}
    pilot1_text = {r["message"] for r in pilot1}

    train = rows_in_split(load_rows(FEATURES), "train")
    top = cross_val_top_prob(train)
    ranked = sorted(zip(top, range(len(train))))
    sample = []
    for prob, i in ranked:
        r = train[i]
        if r["id"] in cited or r["id"] in pilot1_ids:
            continue
        sample.append({"id": r["id"], "source": "borderline", "message": r["message"],
                       "router_top_prob": round(float(prob), 3)})
        if len(sample) == N_BORDER:
            break

    history = [r for r in read_jsonl(HISTORY)
               if NOT_USER_TEXT not in r["message"] and r["message"] not in pilot1_text]
    firsts = [r for r in history if r["first"]]
    laters = [r for r in history if not r["first"]]
    picked = rng.sample(firsts, N_REAL_FIRST) + rng.sample(laters, N_REAL_LATER)
    for i, r in enumerate(picked):
        sample.append({"id": f"j{i:03d}", "source": "real", "message": r["message"]})

    rng.shuffle(sample)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for row in sample:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"skipped {len(cited)} ids cited in FIELDS.md and {len(pilot1_ids)} pilot #1 ids")
    print(f"borderline top-prob range: {sample and min(r.get('router_top_prob', 1) for r in sample):.2f}"
          f" to {max(r.get('router_top_prob', 0) for r in sample):.2f}")
    print(f"wrote {len(sample)} messages to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
