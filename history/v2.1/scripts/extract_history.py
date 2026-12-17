"""Pull your own messages out of Claude Code's session logs.

Reads every session file in ~/.claude/projects/<project>/<session>.jsonl
and writes one row per user message to data/raw/history.jsonl.
data/raw/ is gitignored: these are private messages and the repo is public.
"""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOGS_DIR = Path.home() / ".claude" / "projects"
OUT_PATH = ROOT / "data" / "raw" / "history.jsonl"


def message_text(record):
    """Return the user's text from one log record, or "" if it isn't a real user message."""
    if record.get("type") != "user":
        return ""
    if record.get("isMeta") or record.get("isSidechain"):
        return ""

    content = record.get("message", {}).get("content")
    if isinstance(content, list):
        # shape 2: a list of parts; keep only the text parts
        parts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text", ""))
        text = " ".join(parts)
    else:
        # shape 1: a plain string (or missing)
        text = content or ""

    text = text.strip()
    if text.startswith("<"):
        # slash commands and app-injected tags
        return ""
    return text


def main():
    # "*/*.jsonl" = one folder down only, so subagents/ folders are skipped
    files = sorted(LOGS_DIR.glob("*/*.jsonl"))
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    rows_written = 0
    first_count = 0
    with open(OUT_PATH, "w", encoding="utf-8") as out:
        for path in files:
            first = True
            with open(path, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # a half-written line, e.g. a session that crashed

                    text = message_text(record)
                    if not text:
                        continue

                    row = {
                        "project": path.parent.name,
                        "session": path.stem,
                        "first": first,
                        "message": text,
                    }
                    out.write(json.dumps(row) + "\n")
                    rows_written += 1
                    if first:
                        first_count += 1
                    first = False

    print(f"{len(files)} session files read")
    print(f"{rows_written} rows written, {first_count} first messages")
    print(f"-> {OUT_PATH}")


if __name__ == "__main__":
    main()
