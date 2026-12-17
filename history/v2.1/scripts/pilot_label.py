"""Step 3d, part 2: one model scores the 30 pilot messages with FIELDS v2.

Written by Claude at David's request (2026-12-09).

Run it once per labeller, from build/option-8:
    .venv\\Scripts\\python.exe scripts/pilot_label.py claude-opus-5-5
    .venv\\Scripts\\python.exe scripts/pilot_label.py claude-fable-5-2
For pilot #2 add --dir=pilot2 (default folder: data/raw/pilot).
Add --tag=run1 to name the output labels_<model>_run1.jsonl (for running one model twice, step 3f).
Add --dry-run to check everything without calling the API (costs nothing).

How it works:
- The whole of data/FIELDS.md is the system prompt, marked for prompt caching,
  so after the first message the rubric is read from the cache (~10x cheaper).
- Structured outputs (`messages.parse` + the `Label` class) force every reply
  into exactly the FIELDS v2 shape, so nothing has to be parsed by hand.
- Results are appended to data/raw/pilot/labels_<model>.jsonl one row at a
  time. If the run stops halfway, run it again: done messages are skipped.
- The labeller never sees the tier.
"""
import json
import sys
import time
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
FIELDS_MD = ROOT / "data" / "FIELDS.md"
RAW = ROOT / "data" / "raw"

EFFORT = "high"        # same effort for both labellers, so the comparison is fair
MAX_TOKENS = 16000     # cap on thinking + answer; a label itself is ~100 tokens

SCORE_FIELDS = ["scope", "ambiguity", "investigation", "reasoning_depth", "planning",
                "context_needed", "domain_expertise", "risk", "hard_to_verify",
                "scale", "difficulty"]

Score = Optional[Literal[1, 2, 3, 4, 5]]          # 1-5, or null


class Label(BaseModel):
    """The FIELDS v2 output format. Keys in the order FIELDS.md gives."""
    standalone: bool
    task_type: Literal["question", "edit", "build", "fix", "refactor", "test", "review",
                       "plan", "write", "research", "ops", "pointer", "other"]
    scope: Score
    ambiguity: Score
    investigation: Score
    reasoning_depth: Score
    planning: Score
    context_needed: Score
    domain_expertise: Score
    risk: Score
    hard_to_verify: Score
    scale: Score
    difficulty: Score


INSTRUCTIONS = (
    "You are labelling training data. Score the user's message with the field rubric "
    "below, exactly as it says. Return only the label in the output format of the "
    "rubric's last section.\n\n"
)


def problems(label):
    """Rule checks that structured outputs can't enforce. Returns a list of strings."""
    found = []
    scores = [getattr(label, f) for f in SCORE_FIELDS]
    no_scores = (not label.standalone) or label.task_type == "pointer"
    if no_scores and any(s is not None for s in scores):
        found.append("should have all scores null")
    if not no_scores and any(s is None for s in scores):
        found.append("has null scores but should be scored")
    return found


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry_run = "--dry-run" in sys.argv
    folder = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--dir=")), "pilot")
    OUT_DIR = RAW / folder
    SAMPLE = OUT_DIR / "sample.jsonl"
    if len(args) != 1:
        sys.exit("usage: pilot_label.py <model> [--dir=pilot2] [--tag=run1] [--dry-run]")
    model = args[0]

    sample = read_jsonl(SAMPLE)
    if not sample:
        sys.exit("no sample found: run scripts/pilot_sample.py first")
    tag = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--tag=")), "")
    out_path = OUT_DIR / (f"labels_{model}_{tag}.jsonl" if tag else f"labels_{model}.jsonl")
    done = {r["id"] for r in read_jsonl(out_path)}
    todo = [r for r in sample if r["id"] not in done]

    system = [{
        "type": "text",
        "text": INSTRUCTIONS + FIELDS_MD.read_text(encoding="utf-8"),
        "cache_control": {"type": "ephemeral"},     # cache the rubric
    }]
    print(f"model {model}: {len(sample)} messages, {len(done)} already done, {len(todo)} to go")
    print(f"system prompt: {len(system[0]['text']):,} characters")
    if dry_run:
        print("dry run: no API calls made. Label fields:", list(Label.model_fields))
        return

    from dotenv import load_dotenv
    import anthropic
    load_dotenv(ROOT / ".env")
    client = anthropic.Anthropic()

    totals = {"input": 0, "cache_read": 0, "cache_write": 0, "output": 0}
    with open(out_path, "a", encoding="utf-8") as out:
        for n, row in enumerate(todo, 1):
            start = time.time()
            try:
                response = client.messages.parse(
                    model=model,
                    max_tokens=MAX_TOKENS,
                    system=system,
                    output_config={"effort": EFFORT},
                    output_format=Label,
                    messages=[{"role": "user", "content": "Message to label:\n\n" + row["message"]}],
                )
            except anthropic.APIStatusError as e:
                print(f"[{n}/{len(todo)}] {row['id']} API error {e.status_code}: {e.message}")
                continue                      # not saved, so a rerun retries it

            usage = response.usage
            totals["input"] += usage.input_tokens
            totals["cache_read"] += usage.cache_read_input_tokens or 0
            totals["cache_write"] += usage.cache_creation_input_tokens or 0
            totals["output"] += usage.output_tokens

            result = {"id": row["id"], "source": row["source"], "model": response.model}
            if response.stop_reason == "refusal" or response.parsed_output is None:
                result["error"] = f"no label (stop_reason={response.stop_reason})"
                print(f"[{n}/{len(todo)}] {row['id']} NO LABEL: {response.stop_reason}")
            else:
                label = response.parsed_output
                result["label"] = label.model_dump()
                result["problems"] = problems(label)
                note = f"  PROBLEMS: {result['problems']}" if result["problems"] else ""
                print(f"[{n}/{len(todo)}] {row['id']} {label.task_type} "
                      f"scope={label.scope} ({time.time() - start:.0f}s){note}")
            out.write(json.dumps(result) + "\n")
            out.flush()                       # saved now, even if the run crashes later

    print("tokens:", totals)
    print(f"labels in {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
