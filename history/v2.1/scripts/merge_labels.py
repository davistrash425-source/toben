"""Merge the two batch label files into one labelled dataset (step 3g, last part).

Usage:  python scripts/merge_labels.py [--runs=full,public,synth2]

Reads data/raw/batch/<run>/{messages,labels_fields,labels_tier}.jsonl for each
run (full = synthetic + David's real messages, public = step 3.0c, synth2 = step 3.0d) and writes
data/raw/labels_v1.jsonl (gitignored: it holds David's real message text).

Rule agreed with David (2026-12-09): the fields call decides `standalone`.
A message gets a tier only when the fields call says standalone and the tier
call gave a tier (not a pointer, not null). Messages with no label from either
call (refusals) are left out.

The summary never prints test-split rows (they stay unopened until Stage 6).
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SCORES = ["scope", "ambiguity", "investigation", "reasoning_depth", "planning",
          "context_needed", "domain_expertise", "risk", "hard_to_verify", "scale",
          "difficulty"]


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def merge(messages, fields, tiers, originals):
    rows, skipped, overridden = [], [], []
    for m in messages:
        f, t = fields.get(m["id"]), tiers.get(m["id"])
        if f is None or t is None:
            skipped.append(m["id"])
            continue
        label = f["label"]
        standalone = label["standalone"]
        if standalone != t["standalone"]:
            overridden.append(m["id"])
        tier = t["tier"] if standalone and not t["pointer"] else None
        orig = originals.get(m["id"], {})
        rows.append({
            "id": m["id"],
            "source": m["source"],
            "split": m["split"],
            "group": orig.get("group", m["id"]),
            "message": m["message"],
            "standalone": standalone,
            "pointer": bool(standalone and t["pointer"]),
            "task_type": label["task_type"],
            **{k: label[k] for k in SCORES},
            "tier": tier,
            # first 773: their original rubric tier; synth2: the generator's intended tier
            "orig_tier": orig.get("tier", m.get("intended_tier")),
            "target": m.get("target"),  # synth2 only: which gap it was written for
            "label_method": "opus-5.5-batch-v2.1",
            "origin": m.get("origin"),  # public rows: where it came from (attribution)
        })
    return rows, skipped, overridden


def main():
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    messages, fields, tiers = [], {}, {}
    for run in opts.get("runs", "full,public,synth2").split(","):
        run_dir = RAW / "batch" / run
        messages += read_jsonl(run_dir / "messages.jsonl")
        fields |= {r["id"]: r for r in read_jsonl(run_dir / "labels_fields.jsonl")}
        tiers |= {r["id"]: r for r in read_jsonl(run_dir / "labels_tier.jsonl")}
    originals = {r["id"]: r for r in read_jsonl(ROOT / "data" / "messages.jsonl")}

    rows, skipped, overridden = merge(messages, fields, tiers, originals)
    out = RAW / "labels_v1.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    open_rows = [r for r in rows if r["split"] != "test"]
    print(f"wrote {len(rows)} rows to {out.relative_to(ROOT)}; skipped {len(skipped)} {skipped}")
    print(f"standalone taken from fields call over tier call: {len(overridden)} rows")
    for source in dict.fromkeys(r["source"] for r in rows):
        part = [r for r in open_rows if r["source"] == source]
        print(f"\n{source} (no test rows): {len(part)}")
        print("  standalone:", sum(r["standalone"] for r in part),
              " pointer:", sum(r["pointer"] for r in part))
        print("  tiers:", dict(sorted(Counter(r["tier"] for r in part).items(),
                                      key=lambda kv: (kv[0] is None, kv[0] or 0))))


if __name__ == "__main__":
    main()
