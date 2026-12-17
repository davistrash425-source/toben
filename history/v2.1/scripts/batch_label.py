"""Step 3g: label every message with the teacher, through the Batch API (half price).

Written by Claude at David's request (2026-12-09).

Each message gets TWO separate requests, so one can't be bent to match the other:
  fields-<id>  FIELDS.md rubric  -> standalone, task_type and the 11 scores
  tier-<id>    RUBRIC.md rubric  -> tier 1-4, or null for pointer / not standalone

Messages: all 773 synthetic (data/messages.jsonl, every split) + David's real
ones (data/raw/history_clean.jsonl). Real ids are "x" + the first 10 hex digits
of the message's SHA-1, so they stay the same if history_clean is rebuilt.
With --input=<jsonl> (path from build/option-8/), submit labels that file instead,
e.g. --input=data/raw/public/sample.jsonl for the 3.0c public messages.
Test-split labels are written to disk but never printed (they stay unopened
until Stage 6).

Everything goes to data/raw/batch/<run>/ (gitignored: it holds real messages).

Run from build/option-8:
    python scripts/batch_label.py submit --run=test20 --limit=20   # small test first
    python scripts/batch_label.py status --run=test20
    python scripts/batch_label.py fetch  --run=test20
    python scripts/batch_label.py submit --run=full                # everything
    python scripts/batch_label.py retry  --run=full                # resubmit failed rows only
"""
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, ValidationError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from pilot_label import Label, problems  # noqa: E402  (the FIELDS v2 output class)

RAW = ROOT / "data" / "raw"
MESSAGES = ROOT / "data" / "messages.jsonl"
HISTORY = RAW / "history_clean.jsonl"
FIELDS_MD = ROOT / "data" / "FIELDS.md"
RUBRIC_MD = ROOT / "data" / "RUBRIC.md"

MODEL = "claude-opus-5-5"     # teacher: agreed with Fable in both pilots, ~half the price
EFFORT = "high"
MAX_TOKENS = 16000

FIELDS_INSTRUCTIONS = (
    "You are labelling training data. Score the user's message with the field rubric "
    "below, exactly as it says. Return only the label in the output format of the "
    "rubric's last section.\n\n"
)
TIER_INSTRUCTIONS = (
    "You are labelling training data for a model router. Using the tier rubric below, give "
    "the tier of the cheapest model that would very likely do this message's task well in a "
    "coding agent. First decide `standalone` with the STANDALONE RULES, then `pointer` "
    "(true if the message only says WHERE the task is, not WHAT it is: rule 8b; a pointer "
    "message is still standalone=true). If standalone is false or pointer is true, tier is "
    "null; otherwise tier is 1 to 4.\n\n"
)


def standalone_rules():
    """The `standalone` section of FIELDS.md, so both calls use the same rule (v2.1)."""
    text = FIELDS_MD.read_text(encoding="utf-8")
    section = text[text.index("## `standalone`"):text.index("## `task_type`")]
    return "STANDALONE RULES (from the field rubric):\n\n" + section + "\nTIER RUBRIC:\n\n"


class TierLabel(BaseModel):
    standalone: bool
    pointer: bool
    tier: Optional[Literal[1, 2, 3, 4]]


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def all_messages():
    rows = [{"id": r["id"], "source": "synthetic", "split": r["split"], "message": r["message"]}
            for r in read_jsonl(MESSAGES)]
    for r in read_jsonl(HISTORY):
        digest = hashlib.sha1(r["message"].encode("utf-8")).hexdigest()[:10]
        rows.append({"id": "x" + digest, "source": "real", "split": None,
                     "first": r["first"], "message": r["message"]})
    return rows


def schema(model_class):
    from anthropic.lib._parse._transform import transform_schema
    return transform_schema(model_class)


def system_block(text):
    return [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]


def build_requests(rows):
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    fields_system = system_block(FIELDS_INSTRUCTIONS + FIELDS_MD.read_text(encoding="utf-8"))
    tier_system = system_block(TIER_INSTRUCTIONS + standalone_rules()
                               + RUBRIC_MD.read_text(encoding="utf-8"))
    fields_schema, tier_schema = schema(Label), schema(TierLabel)
    requests = []
    for row in rows:
        for kind, system, fmt in [("fields", fields_system, fields_schema),
                                  ("tier", tier_system, tier_schema)]:
            requests.append(Request(
                custom_id=f"{kind}-{row['id']}",
                params=MessageCreateParamsNonStreaming(
                    model=MODEL,
                    max_tokens=MAX_TOKENS,
                    system=system,
                    output_config={"effort": EFFORT,
                                   "format": {"type": "json_schema", "schema": fmt}},
                    messages=[{"role": "user",
                               "content": "Message to label:\n\n" + row["message"]}],
                ),
            ))
    return requests


def client():
    from dotenv import load_dotenv
    import anthropic
    load_dotenv(ROOT / ".env")
    return anthropic.Anthropic()


def submit(run_dir, rows):
    requests = build_requests(rows)
    batch = client().messages.batches.create(requests=requests)
    ids = read_jsonl(run_dir / "batches.jsonl") + [{"batch_id": batch.id, "requests": len(requests)}]
    write_jsonl(run_dir / "batches.jsonl", ids)
    print(f"submitted batch {batch.id}: {len(requests)} requests for {len(rows)} messages")


def cmd_submit(run_dir, limit, input_path=None):
    if (run_dir / "batches.jsonl").exists():
        sys.exit(f"{run_dir.name} already submitted; use status / fetch / retry")
    # --input=<jsonl> labels another message file (rows need id, source, split, message),
    # e.g. data/raw/public/sample.jsonl from step 3.0c.
    rows = read_jsonl(ROOT / input_path) if input_path else all_messages()
    if limit and input_path:
        rows = random.Random(3).sample(rows, limit)
    elif limit:
        # Small test: half synthetic train, half real, never the test split.
        rng = random.Random(3)
        synth = [r for r in rows if r["source"] == "synthetic" and r["split"] == "train"]
        real = [r for r in rows if r["source"] == "real"]
        rows = rng.sample(synth, limit // 2) + rng.sample(real, limit - limit // 2)
    run_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(run_dir / "messages.jsonl", rows)
    submit(run_dir, rows)


def cmd_status(run_dir):
    c = client()
    for b in read_jsonl(run_dir / "batches.jsonl"):
        batch = c.messages.batches.retrieve(b["batch_id"])
        n = batch.request_counts
        print(f"{batch.id}: {batch.processing_status} | processing {n.processing}, "
              f"succeeded {n.succeeded}, errored {n.errored}, expired {n.expired}, "
              f"canceled {n.canceled}")


def cmd_fetch(run_dir):
    c = client()
    rows = {r["id"]: r for r in read_jsonl(run_dir / "messages.jsonl")}
    fields, tiers, failed = {}, {}, []
    usage = {"input": 0, "cache_read": 0, "cache_write": 0, "output": 0}
    for b in read_jsonl(run_dir / "batches.jsonl"):
        batch = c.messages.batches.retrieve(b["batch_id"])
        if batch.processing_status != "ended":
            sys.exit(f"{batch.id} is still {batch.processing_status}; try again later")
        for result in c.messages.batches.results(b["batch_id"]):
            kind, msg_id = result.custom_id.split("-", 1)
            if result.result.type != "succeeded":
                failed.append({"custom_id": result.custom_id, "why": result.result.type})
                continue
            msg = result.result.message
            u = msg.usage
            usage["input"] += u.input_tokens
            usage["cache_read"] += u.cache_read_input_tokens or 0
            usage["cache_write"] += u.cache_creation_input_tokens or 0
            usage["output"] += u.output_tokens
            text = next((blk.text for blk in msg.content if blk.type == "text"), "")
            try:
                if kind == "fields":
                    label = Label.model_validate_json(text)
                    fields[msg_id] = {"id": msg_id, "label": label.model_dump(),
                                      "problems": problems(label)}
                else:
                    tiers[msg_id] = {"id": msg_id, **TierLabel.model_validate_json(text).model_dump()}
            except ValidationError:
                failed.append({"custom_id": result.custom_id,
                               "why": f"bad output (stop_reason={msg.stop_reason})"})
    # Later batches (retries) overwrite earlier failures for the same id.
    failed = [f for f in failed
              if f["custom_id"].split("-", 1)[1] not in
              (fields if f["custom_id"].startswith("fields") else tiers)]
    write_jsonl(run_dir / "labels_fields.jsonl", [fields[i] for i in rows if i in fields])
    write_jsonl(run_dir / "labels_tier.jsonl", [tiers[i] for i in rows if i in tiers])
    write_jsonl(run_dir / "failed.jsonl", failed)

    print(f"{len(rows)} messages: fields {len(fields)}, tier {len(tiers)}, failed {len(failed)}")
    print("tokens:", usage)
    bad = [f["id"] for f in fields.values() if f["problems"]]
    print(f"null-rule problems: {len(bad)} {bad[:10]}")
    # Summary without test-split rows (they stay unopened until Stage 6).
    open_ids = [i for i in rows if rows[i]["split"] != "test"]
    from collections import Counter
    print("tier counts (no test rows):",
          dict(Counter(tiers[i]["tier"] for i in open_ids if i in tiers)))
    print("standalone=false (no test rows):",
          sum(1 for i in open_ids if i in fields and not fields[i]["label"]["standalone"]))
    disagree = [i for i in open_ids if i in fields and i in tiers
                and fields[i]["label"]["standalone"] != tiers[i]["standalone"]]
    print(f"fields call vs tier call disagree on standalone: {len(disagree)} {disagree[:10]}")


def cmd_retry(run_dir):
    failed = read_jsonl(run_dir / "failed.jsonl")
    if not failed:
        sys.exit("nothing to retry (run fetch first)")
    rows = {r["id"]: r for r in read_jsonl(run_dir / "messages.jsonl")}
    ids = sorted({f["custom_id"].split("-", 1)[1] for f in failed})
    print(f"resubmitting both requests for {len(ids)} messages")
    submit(run_dir, [rows[i] for i in ids])


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("submit", "status", "fetch", "retry"):
        sys.exit(__doc__)
    opts = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--") and "=" in a)
    if "run" not in opts:
        sys.exit("give --run=<name>, for example --run=test20")
    run_dir = RAW / "batch" / opts["run"]
    cmd = sys.argv[1]
    if cmd == "submit":
        cmd_submit(run_dir, int(opts.get("limit", 0)), opts.get("input"))
    elif cmd == "status":
        cmd_status(run_dir)
    elif cmd == "fetch":
        cmd_fetch(run_dir)
    else:
        cmd_retry(run_dir)


if __name__ == "__main__":
    main()
