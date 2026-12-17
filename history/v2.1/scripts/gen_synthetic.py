"""Step 3.0d: generate targeted synthetic first messages to fill the gaps.

Usage:  python scripts/gen_synthetic.py [--limit=N] [--only=call,call] [--dry-run]

Written by Claude at David's request (2026-12-09).

Why: after 3g and 3.0c the data has few hard messages (real use gave 7 tier-4
rows, the public sets 28) and few messages near the tier borders. This script
asks a generator model for ~700 new first messages aimed at those gaps.

Generator = Fable 5.2, a different model from the teacher (Opus 5.5), so the
teacher never labels text it wrote itself. The generator's intended tier is kept
as `intended_tier`, but the TRAINING label still comes from the teacher (run the
output through batch_label.py like every other source); a mismatch between the
two is a useful check, the same way orig_tier was for the first 773.

Each call asks for 10 messages for one cell: a target (below), a domain and a
writing style, picked with a fixed seed so the plan is the same every run.
The calls are logged to data/raw/gen/calls.jsonl, so a stopped run resumes
where it left off. --limit=N runs only the first N calls (a cheap test).

Output: data/synthetic2.jsonl  (synthetic text, nothing private, may be committed)
  {id: "g"+sha1[:10], source: "synthetic2", split: null, message, target,
   intended_tier, domain, style, label_method}
"""
import hashlib
import json
import random
import re
import sys
from pathlib import Path

from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
LOG = RAW / "gen" / "calls.jsonl"
OUT = ROOT / "data" / "synthetic2.jsonl"
RUBRIC_MD = ROOT / "data" / "RUBRIC.md"

MODEL = "claude-fable-5-2"
EFFORT = "medium"
MAX_TOKENS = 16000
PER_CALL = 10
SEED = 21

# target name -> (intended tier, number of calls, what to write)
TARGETS = {
    "t4_build": (4, 10, "Tier 4: a new system, platform or full app from scratch, open-ended "
                 "or high-stakes (rules 5, 18)."),
    "t4_migrate": (4, 6, "Tier 4: a large migration or rewrite (framework, language, monolith "
                   "to services, cloud move, database engine) of a big existing system."),
    "t4_design": (4, 6, "Tier 4: architecture, distributed-systems or security-model design "
                  "at a stated large size or for many teams (rules 7, 19)."),
    "t4_plan": (4, 4, "Tier 4: a roadmap, product or business strategy, research plan, or the "
                "legal/compliance design for a regulated product (non-coding tier 4)."),
    "t3_multi": (3, 6, "Tier 3: a multi-file feature or schema change with migrations inside "
                 "an existing app, including new subsystems built inside the app (rule 18)."),
    "t3_debug": (3, 6, "Tier 3: a bug with an unclear cause: intermittent, only in production, "
                 "under load, race condition, memory leak, flaky test (rule 2)."),
    "t3_review": (3, 4, "Tier 3: reviewing, auditing or improving performance of an existing "
                  "codebase or large PR; or non-coding work needing the whole project or "
                  "professional judgement (rules 11, 12, 13, 15)."),
    "t3_plan": (3, 4, "Tier 3: planning or comparing designs for one feature in this project, "
                "with trade-offs (rules 3, 6)."),
    "b23": (None, 9, "Borderline between tier 2 and tier 3: write a mix where some are just "
            "tier 2 (cause known, one or two files) and some just tier 3 (cause unclear, "
            "several files), worded so the difference is subtle (rules 2, 4, 8a)."),
    "b34": (None, 9, "Borderline between tier 3 and tier 4: write a mix where some are just "
            "tier 3 (a big part inside an existing app, a bug under load) and some just tier 4 "
            "(a stand-alone platform, a stated large size, a whole-app plan) (rules 6, 18, 19, 20)."),
    "trap_low": (None, 5, "Traps: hard-sounding topics with a small scope, which stay tier 1 "
                 "or 2 (rules 1, 3, 7, 9): explaining an advanced concept, a one-line fix in a "
                 "security or distributed-systems file, a long pasted log with a simple question."),
}

DOMAINS = ["a B2B SaaS web app", "an online store", "payments and fintech", "healthcare records",
           "data pipelines and analytics", "machine learning and LLM apps", "a mobile app",
           "cloud infrastructure and DevOps", "a multiplayer game", "embedded and IoT devices",
           "developer tools and CLIs", "identity and security", "an education platform",
           "scientific computing", "internal business tools", "an open-source library",
           "logistics and delivery", "a media streaming service"]

STYLES = ["short and terse, one sentence, no punctuation niceties",
          "detailed, with concrete constraints and numbers",
          "casual, lowercase, a few typos, like a real chat message",
          "includes a short pasted error, log or code snippet",
          "a numbered list of requirements",
          "phrased as a question asking how to approach it"]

INSTRUCTIONS = (
    "You write synthetic training data for a model router. The router reads the FIRST "
    "message a developer sends to a coding agent (Claude Code, Codex, OpenCode) and picks the "
    "cheapest model tier that would very likely do the task well. The tier rubric is below.\n\n"
    "Write exactly {n} different first messages for the target, domain and style the user "
    "gives. Rules:\n"
    "- Each is a realistic first message: it makes sense without any earlier chat, may mention "
    "files or folders in the user's repo, and never says which tier it is.\n"
    "- Write in English. Vary length (from about 8 to 150 words), wording, programming language "
    "or stack, and the exact task. "
    "Do not start them all the same way.\n"
    "- Invent product and company names; never use real companies' private systems or real "
    "people's names.\n\n"
)


class Generated(BaseModel):
    messages: list[str]


def plan_calls():
    rng = random.Random(SEED)
    calls = []
    for target, (tier, n_calls, _) in TARGETS.items():
        for i in range(n_calls):
            calls.append({"call": f"{target}-{i:02d}", "target": target, "intended_tier": tier,
                          "domain": rng.choice(DOMAINS), "style": rng.choice(STYLES)})
    return calls


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def norm(text):
    return re.sub(r"\s+", " ", text.strip().lower())


def run_calls(calls):
    from dotenv import load_dotenv
    import anthropic
    load_dotenv(ROOT / ".env")
    client = anthropic.Anthropic()
    system = [{"type": "text", "cache_control": {"type": "ephemeral"},
               "text": INSTRUCTIONS.format(n=PER_CALL) + RUBRIC_MD.read_text(encoding="utf-8")}]
    LOG.parent.mkdir(parents=True, exist_ok=True)
    for n, call in enumerate(calls, 1):
        user = (f"Target: {TARGETS[call['target']][2]}\nDomain: {call['domain']}\n"
                f"Style: {call['style']}")
        try:
            response = client.messages.parse(
                model=MODEL, max_tokens=MAX_TOKENS, system=system,
                output_config={"effort": EFFORT}, output_format=Generated,
                messages=[{"role": "user", "content": user}])
        except anthropic.APIError as e:
            print(f"[{n}/{len(calls)}] {call['call']} API error, stopping: {e}")
            return
        row = {**call, "usage": response.usage.model_dump(include={
            "input_tokens", "output_tokens", "cache_read_input_tokens",
            "cache_creation_input_tokens"})}
        if response.stop_reason == "refusal" or response.parsed_output is None:
            row["error"] = f"stop_reason={response.stop_reason}"
        else:
            row["messages"] = response.parsed_output.messages
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"[{n}/{len(calls)}] {call['call']}: {len(row.get('messages', []))} messages"
              + (f" ({row['error']})" if "error" in row else ""))


def build_output():
    seen = {norm(r["message"]) for r in read_jsonl(ROOT / "data" / "messages.jsonl")}
    rows, dupes = [], 0
    for call in read_jsonl(LOG):
        for text in call.get("messages", []):
            text = text.strip()
            if not text or norm(text) in seen:
                dupes += 1
                continue
            seen.add(norm(text))
            rows.append({"id": "g" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10],
                         "source": "synthetic2", "split": None, "message": text,
                         "target": call["target"], "intended_tier": call["intended_tier"],
                         "domain": call["domain"], "style": call["style"],
                         "label_method": f"{MODEL}-gen"})
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    calls = read_jsonl(LOG)
    used = {k: sum(c.get("usage", {}).get(k) or 0 for c in calls)
            for k in ["input_tokens", "cache_read_input_tokens",
                      "cache_creation_input_tokens", "output_tokens"]}
    print(f"wrote {len(rows)} messages to {OUT.relative_to(ROOT)} "
          f"({dupes} duplicates dropped); tokens so far: {used}")


def main():
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    calls = plan_calls()
    if "limit" in opts:
        calls = calls[:int(opts["limit"])]
    if "only" in opts:  # e.g. --only=t4_build-00,b34-00 for a cheap test
        calls = [c for c in calls if c["call"] in opts["only"].split(",")]
    done = {c["call"] for c in read_jsonl(LOG) if "messages" in c}
    todo = [c for c in calls if c["call"] not in done]
    print(f"{len(calls)} calls planned ({len(calls) * PER_CALL} messages), {len(todo)} to run")
    if "--dry-run" in sys.argv:
        for c in todo[:5]:
            print(c)
        return
    run_calls(todo)
    build_output()


if __name__ == "__main__":
    main()
