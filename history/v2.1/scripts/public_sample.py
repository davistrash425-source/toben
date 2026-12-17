"""Step 3.0c: sample coding requests from two public datasets.

Usage:  python scripts/public_sample.py [--per-source=500] [--seed=7]

Sources (licences checked 2026-12-09; both need attribution in the README):
  arena   lmarena-ai/arena-human-preference-140k  user prompts CC-BY-4.0
          Downloads 2 of its 7 parquet shards (~460 MB) from Hugging Face.
  devgpt  DevGPT (Zenodo record 8303722)           CC-BY-4.0
          Expects data/raw/public/DevGPT.zip (386 MB) to be downloaded already:
          https://zenodo.org/records/8303722/files/DevGPT.zip

Only the FIRST user message of each conversation is kept (the router runs on
the first message). Filters, with a count printed after each stage:
  1. English only (arena: language tag; devgpt: mostly ASCII letters)
  2. 4 to 300 words and at most 2,000 characters (keeps labelling cheap)
  3. looks like a coding request (keyword check; arena also needs is_code)
  4. not a duplicate (inside the source, and against the 773 synthetic
     messages and David's real messages, after lowercasing and squashing spaces)
Then a random sample of --per-source messages per source.

Output: data/raw/public/sample.jsonl  (gitignored: prompts can hold personal info)
  {id, source, split: null, message, origin}
ids are "a"/"d" + the first 10 hex digits of sha1(message).
"""
import hashlib
import json
import random
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT_DIR = RAW / "public"
ARENA_REPO = "lmarena-ai/arena-human-preference-140k"
ARENA_SHARDS = ["data/train-00000-of-00007.parquet", "data/train-00001-of-00007.parquet"]
DEVGPT_ZIP = OUT_DIR / "DevGPT.zip"
DEVGPT_SNAPSHOT = "snapshot_20230831/"  # snapshots are cumulative; the last one has them all

CODE_WORDS = re.compile(
    r"\b(code|function|class|method|bug|error|exception|stack ?trace|compile|python|"
    r"javascript|typescript|java|c\+\+|c#|rust|golang|go code|sql|query|database|api|"
    r"endpoint|script|regex|git|docker|kubernetes|deploy|server|frontend|backend|react|"
    r"vue|angular|node|npm|pip|library|package|module|import|variable|loop|array|"
    r"string|json|yaml|html|css|test|unit test|refactor|repo|repository|debug|linux|"
    r"bash|shell|terminal|command line|cli|algorithm|implement|program|app|website|"
    r"framework|django|flask|fastapi|spring|dataframe|pandas|numpy|async|thread)\b",
    re.IGNORECASE)


def norm(text):
    return re.sub(r"\s+", " ", text.strip().lower())


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def looks_english(text):
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum(c.isascii() for c in letters) / len(letters) > 0.95


def right_size(text):
    return 4 <= len(text.split()) <= 300 and len(text) <= 2000


def arena_rows():
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download
    rows = []
    for shard in ARENA_SHARDS:
        path = hf_hub_download(ARENA_REPO, shard, repo_type="dataset",
                               local_dir=OUT_DIR / "arena")
        table = pq.read_table(path, columns=["id", "conversation_a", "is_code", "language"])
        for r in table.to_pylist():
            first = r["conversation_a"][0] if r["conversation_a"] else None
            if not first or first["role"] != "user":
                continue
            text = " ".join(c["text"] for c in first["content"] if c.get("text"))
            rows.append({"text": text.strip(), "origin": f"arena:{r['id']}",
                         "english": r["language"] == "en", "is_code": bool(r["is_code"])})
    return rows


def devgpt_rows():
    if not DEVGPT_ZIP.exists():
        sys.exit(f"missing {DEVGPT_ZIP}; download it from Zenodo record 8303722 first")
    rows = []
    with zipfile.ZipFile(DEVGPT_ZIP) as z:
        for name in z.namelist():
            if not (name.startswith(DEVGPT_SNAPSHOT) and name.endswith("_sharings.json")):
                continue
            for src in json.loads(z.read(name))["Sources"]:
                for sharing in src.get("ChatgptSharing") or []:
                    convs = sharing.get("Conversations") or []
                    if not convs or not convs[0].get("Prompt"):
                        continue
                    text = convs[0]["Prompt"].strip()
                    rows.append({"text": text, "origin": f"devgpt:{sharing.get('URL')}",
                                 "english": looks_english(text), "is_code": True})
    return rows


def filter_rows(name, rows, seen):
    print(f"\n{name}: {len(rows)} first messages")
    rows = [r for r in rows if r["english"]]
    print(f"  english:          {len(rows)}")
    rows = [r for r in rows if right_size(r["text"])]
    print(f"  4-300 words:      {len(rows)}")
    rows = [r for r in rows if r["is_code"] and CODE_WORDS.search(r["text"])]
    print(f"  coding request:   {len(rows)}")
    kept = []
    for r in rows:
        key = norm(r["text"])
        if key not in seen:
            seen.add(key)
            kept.append(r)
    print(f"  not a duplicate:  {len(kept)}")
    return kept


def main():
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    per_source = int(opts.get("per-source", 500))
    rng = random.Random(int(opts.get("seed", 7)))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    seen = {norm(r["message"]) for r in read_jsonl(ROOT / "data" / "messages.jsonl")}
    seen |= {norm(r["message"]) for r in read_jsonl(RAW / "history_clean.jsonl")}

    out = []
    for name, prefix, loader in [("arena", "a", arena_rows), ("devgpt", "d", devgpt_rows)]:
        kept = filter_rows(name, loader(), seen)
        picked = rng.sample(kept, min(per_source, len(kept)))
        print(f"  sampled:          {len(picked)}")
        for r in picked:
            digest = hashlib.sha1(r["text"].encode("utf-8")).hexdigest()[:10]
            out.append({"id": prefix + digest, "source": name, "split": None,
                        "message": r["text"], "origin": r["origin"]})

    path = OUT_DIR / "sample.jsonl"
    with open(path, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    words = Counter(min(len(r["message"].split()) // 50 * 50, 250) for r in out)
    print(f"\nwrote {len(out)} rows to {path.relative_to(ROOT)}")
    print("length (words, bucket start):", dict(sorted(words.items())))


if __name__ == "__main__":
    main()
