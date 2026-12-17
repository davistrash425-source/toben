"""Clean the extracted history: remove duplicates, interruption markers, very short
replies and compaction summaries (summaries are written by Claude Code, not by David).

Reads data/raw/history.jsonl (from extract_history.py) and writes data/raw/history_clean.jsonl.
Both files stay in data/raw/, which is gitignored (private messages, public repo).
"""
from router8.data import load_rows
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
IN_PATH = ROOT / "data" / "raw" / "history.jsonl"
OUT_PATH = ROOT / "data" / "raw" / "history_clean.jsonl"
MIN_WORDS = 4
NOT_USER_TEXT = "This session is being continued from a previous conversation"


def main():
    rows = load_rows(IN_PATH)
    print(f"{len(rows)} rows read")

    # 1. exact duplicates: keep the first copy of each message
    seen = set()
    unique = []
    for row in rows:
        if row["message"] in seen:
            continue
        seen.add(row["message"])
        unique.append(row)
    print(f"{len(unique)} after removing duplicates")

    # 2. markers such as "[Request interrupted by user]"
    no_markers = []
    for row in unique:
        if not row["message"].startswith("["):
            no_markers.append(row)
    print(f"{len(no_markers)} after dropping [markers]")

    # 3. very short replies ("check it", "yes do it")
    kept = []
    for row in no_markers:
        if len(row["message"].split()) >= MIN_WORDS:
            kept.append(row)
    print(f"{len(kept)} with at least {MIN_WORDS} words")

    # 4. compaction summaries (written by Claude Code, not by David)
    final = []
    for row in kept:
        if NOT_USER_TEXT not in row["message"]:
            final.append(row)
    print(f"{len(final)} after dropping compaction summaries")

    first_count = sum(1 for row in final if row["first"])
    print(f"{first_count} of them are first messages")

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        for row in final:
            f.write(json.dumps(row) + "\n")
    print(f"-> {OUT_PATH}")


if __name__ == "__main__":
    main()
