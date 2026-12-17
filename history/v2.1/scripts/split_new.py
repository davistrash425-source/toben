"""Step 3.0e: drop near-duplicates and give every new message a grouped split.

Usage:  python scripts/split_new.py [--threshold=0.85] [--seed=5] [--show-pairs]

Written by Claude at David's request (2026-12-09).

Input:  data/raw/labels_v1.jsonl (from merge_labels.py). The first 773 synthetic
        messages keep their frozen splits; everything else (real, arena, devgpt,
        synthetic2) gets a new split here.
Output: data/raw/dataset_v1.jsonl, the same rows with `group` and `split` filled
        in and the near-duplicates of the 773 removed (gitignored: real text).

1. Near-duplicates. Every message becomes a TF-IDF vector of character 3-5
   grams; two messages with cosine similarity >= --threshold are near-copies.
   - a new message that near-copies one of the 773 is dropped (the 773 are
     already in a split, so a copy could leak test answers into train);
   - two new messages that near-copy each other go in the same group.
2. Groups. Messages that share a source of similarity stay together, so the
   model is never tested on a twin of something it trained on:
   - real: same Claude Code session;
   - synthetic2: same generator call (10 messages with one domain and style);
   - arena / devgpt: one message each, unless joined by a near-copy.
3. Split. Per source, groups are shuffled (fixed seed) and dealt into test and
   val until each holds about 15% of that source's rows; the rest is train.
   So every source shows up in every split, in the same 70/15/15 shape as the 773.

Only counts are printed for the test split (it stays unopened until Stage 6).
--show-pairs prints a few near-duplicate pairs from train/val rows, to check
the threshold by eye.
"""
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SHARES = {"test": 0.15, "val": 0.15}


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def sha_id(prefix, text):
    return prefix + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def base_groups(rows):
    """Group label for each new row before near-copies are joined."""
    session = {}
    for r in read_jsonl(RAW / "history_clean.jsonl"):
        session.setdefault(sha_id("x", r["message"]), r["session"])
    call = {}
    for c in read_jsonl(RAW / "gen" / "calls.jsonl"):
        for text in c.get("messages", []):
            call.setdefault(sha_id("g", text.strip()), c["call"])
    groups = {}
    for r in rows:
        if r["source"] == "real":
            groups[r["id"]] = "session:" + session.get(r["id"], r["id"])
        elif r["source"] == "synthetic2":
            groups[r["id"]] = "call:" + call.get(r["id"], r["id"])
        else:
            groups[r["id"]] = r["id"]
    return groups


def similar_pairs(texts_a, texts_b, threshold):
    """(i, j, score) for every pair with cosine >= threshold. texts_b=None: within a."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
    vec.fit(texts_a + (texts_b or []))
    a = vec.transform(texts_a)
    b = a if texts_b is None else vec.transform(texts_b)
    sims = (a @ b.T).tocoo()          # rows are L2-normalised, so this is cosine
    pairs = []
    for i, j, s in zip(sims.row, sims.col, sims.data):
        if s >= threshold and (texts_b is not None or i < j):
            pairs.append((int(i), int(j), float(s)))
    return pairs


class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def main():
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    threshold = float(opts.get("threshold", 0.85))
    rng = random.Random(int(opts.get("seed", 5)))

    rows = read_jsonl(RAW / "labels_v1.jsonl")
    old = [r for r in rows if r["source"] == "synthetic"]
    new = [r for r in rows if r["source"] != "synthetic"]
    print(f"{len(old)} original rows (splits kept), {len(new)} new rows")

    # 1a. near-copies of the 773 -> drop
    hits = similar_pairs([r["message"] for r in new], [r["message"] for r in old], threshold)
    drop = {new[i]["id"] for i, _, _ in hits}
    print(f"near-copies of the original 773 (dropped): {len(drop)}",
          dict(Counter(r["source"] for r in new if r["id"] in drop)))
    new = [r for r in new if r["id"] not in drop]

    # 1b + 2. near-copies inside the new rows join groups
    groups = base_groups(new)
    uf = UnionFind()
    for r in new:
        uf.find(groups[r["id"]])
    pairs = similar_pairs([r["message"] for r in new], None, threshold)
    for i, j, _ in pairs:
        uf.union(groups[new[i]["id"]], groups[new[j]["id"]])
    for r in new:
        r["group"] = uf.find(groups[r["id"]])
    joined = sum(groups[new[i]["id"]] != groups[new[j]["id"]] for i, j, _ in pairs)
    print(f"near-copy pairs among new rows: {len(pairs)} ({joined} joined two groups)")

    # 3. per source, deal shuffled groups into test, val, then train
    members = defaultdict(list)
    for r in new:
        members[r["group"]].append(r)
    by_source = defaultdict(list)
    for g, rs in members.items():
        main_source = Counter(r["source"] for r in rs).most_common(1)[0][0]
        by_source[main_source].append(g)
    for source, gs in by_source.items():
        gs.sort()
        rng.shuffle(gs)
        total = sum(len(members[g]) for g in gs)
        filled = {"test": 0, "val": 0}
        for g in gs:
            split = next((s for s in ("test", "val") if filled[s] < SHARES[s] * total), "train")
            if split != "train":
                filled[split] += len(members[g])
            for r in members[g]:
                r["split"] = split

    out_rows = old + new
    path = RAW / "dataset_v1.jsonl"
    with open(path, "w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\nwrote {len(out_rows)} rows to {path.relative_to(ROOT)}\n")

    print(f"{'source':12s} {'train':>6s} {'val':>6s} {'test':>6s}  groups")
    for source in dict.fromkeys(r["source"] for r in out_rows):
        part = [r for r in out_rows if r["source"] == source]
        c = Counter(r["split"] for r in part)
        print(f"{source:12s} {c['train']:6d} {c['val']:6d} {c['test']:6d}  "
              f"{len({r['group'] for r in part})}")
    usable = [r for r in out_rows if r["tier"] is not None]
    for split in ("train", "val"):
        c = Counter(r["tier"] for r in usable if r["split"] == split)
        print(f"usable rows with a tier, {split}: {sum(c.values())}  tiers {dict(sorted(c.items()))}")
    print(f"usable rows with a tier, test: {sum(r['split'] == 'test' for r in usable)} "
          "(tiers not shown)")

    if "--show-pairs" in sys.argv:
        shown = 0
        for i, j, s in sorted(pairs, key=lambda p: p[2]):
            if new[i]["split"] != "test" and new[j]["split"] != "test" and shown < 8:
                print(f"\n{s:.2f}  {new[i]['message'][:100]!r}\n      {new[j]['message'][:100]!r}")
                shown += 1


if __name__ == "__main__":
    main()
