"""Step 3d, part 3: how much do the two labellers agree, field by field?

Written by Claude at David's request (2026-12-09). Uses David's own
cohen_kappa / weighted_kappa from router8/metrics.py.

Run from build/option-8 after both labelling runs:
    .venv\\Scripts\\python.exe scripts/pilot_kappa.py claude-opus-5-5 claude-fable-5-2

Add --dir=pilot2 for pilot #2.

Prints:
- agreement on `standalone` and `task_type` (plain kappa: categories, no order);
- weighted kappa per score field, on messages BOTH labellers scored;
- every disagreement of 2 or more points, so you can read the message and see
  which reading of the rubric each model took.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from router8.metrics import accuracy, weighted_kappa  # noqa: E402

PILOT = ROOT / "data" / "raw" / next(
    (a.split("=", 1)[1] for a in sys.argv if a.startswith("--dir=")), "pilot")
SCORE_FIELDS = ["scope", "ambiguity", "investigation", "reasoning_depth", "planning",
                "context_needed", "domain_expertise", "risk", "hard_to_verify",
                "scale", "difficulty"]


def read_labels(model):
    path = PILOT / f"labels_{model}.jsonl"
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return {r["id"]: r["label"] for r in rows if "label" in r}


def verdict(k):
    if k >= 0.8:
        return "great"
    if k >= 0.6:
        return "usable"
    return "UNCLEAR, fix this field"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit("usage: pilot_kappa.py <model_a> <model_b> [--dir=pilot2]")
    name_a, name_b = args
    a, b = read_labels(name_a), read_labels(name_b)
    messages = {}
    with open(PILOT / "sample.jsonl", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            messages[row["id"]] = row["message"]

    both = sorted(set(a) & set(b))
    print(f"{len(both)} messages labelled by both ({name_a} vs {name_b})\n")

    # Labels with no order: simple agreement rate.
    for field in ["standalone", "task_type"]:
        same = accuracy([a[i][field] for i in both], [b[i][field] for i in both])
        print(f"{field:17s} agree {same:.0%}")
        for i in both:
            if a[i][field] != b[i][field]:
                print(f"    {i}: {a[i][field]} vs {b[i][field]}  | {messages[i][:70]!r}")

    # Ordered scores: weighted kappa on rows both models scored.
    scored = [i for i in both if a[i]["scope"] is not None and b[i]["scope"] is not None]
    print(f"\nweighted kappa on the {len(scored)} messages both models scored:")
    print(f"{'field':17s} {'kappa':>6s}  {'exact':>5s}  verdict")
    big_gaps = []
    for field in SCORE_FIELDS:
        sa = [a[i][field] for i in scored]
        sb = [b[i][field] for i in scored]
        k = weighted_kappa(sa, sb)
        print(f"{field:17s} {k:6.2f}  {accuracy(sa, sb):5.0%}  {verdict(k)}")
        for i, x, y in zip(scored, sa, sb):
            if abs(x - y) >= 2:
                big_gaps.append((field, i, x, y))

    print(f"\ndisagreements of 2+ points ({name_a} vs {name_b}):")
    for field, i, x, y in big_gaps:
        print(f"  {field:17s} {i}: {x} vs {y}  | {messages[i][:70]!r}")
    if not big_gaps:
        print("  none")


if __name__ == "__main__":
    main()
