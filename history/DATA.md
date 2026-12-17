# The data

*Claude wrote this from the build notes and the data scripts in each version folder.*

A router is only as good as its labels, and most of the work on toben went into the data.
This is where every message came from, how it was labelled, and what you can download.

## The datasets, version by version

| Used by | Messages | Where they came from | Labels |
|---|---|---|---|
| v1.1 | 773 | Written by Claude: one file per tier plus 40 "contrast" groups (the same topic at different tiers). See `v1.1/data/raw/`. | Tier, by Claude following `v1.1/data/RUBRIC.md` |
| v1.2 to v1.7 | 773 | The same messages, with fixed train / val / test splits | The same tiers |
| v2.1 | 3,213 | Four sources, below | 11 field scores + tier, by Claude Opus 5.5 following `v2.1/data/FIELDS.md` and `RUBRIC.md` |

### The four sources behind v2.1

| Source | Rows | Published? | What it is |
|---|---|---|---|
| `synthetic` | 773 | yes | The original messages, kept with their original splits |
| `synthetic2` | 690 | yes | New messages aimed at the gaps: hard (tier 4) requests and messages near a tier border. Written by Fable 5.2, so the labeller (Opus 5.5) never labels its own text. `scripts/gen_synthetic.py` |
| `arena`, `devgpt` | 993 | yes | First prompts from two public datasets, filtered to English coding requests of 4 to 300 words. `scripts/public_sample.py` |
| `real` | 757 | **no** | David's own Claude Code messages, from his session logs. `scripts/extract_history.py`, `clean_history.py` |

David's own messages are what made v2.1 realistic: real requests are short, refer to files
and earlier turns, and are rarely tier 4. They are also private (paths, project names, maybe
keys), so they never left his computer, and the rubric only quotes them paraphrased. The v2.1
model on Hugging Face was trained with them; the text itself is not published anywhere.

## How the labels were made

1. **A rubric with 11 fields**: scope, ambiguity, investigation, reasoning depth, planning,
   context needed, domain expertise, risk, hard to verify, scale, difficulty, each scored
   1 to 5 with anchors. Plus `standalone` (can the message be judged alone?) and the task type.
2. **Pilots**: 30-message pilots labelled by two different models and by David, compared
   with Cohen's kappa field by field (`scripts/pilot_*.py`). Where they disagreed, the rubric
   was fixed (FIELDS.md went from v1 to v2.1).
3. **A self-consistency check**: one model labelled the same 100 messages twice. The
   disagreement between those runs is label noise, a ceiling on how well any encoder can copy
   the labeller (`scripts/selfcheck_sample.py`).
4. **The batch run**: Opus 5.5 scored every message (`scripts/batch_label.py`), and the two
   calls were merged (`scripts/merge_labels.py`).
5. **Splits**: near-duplicates of the original 773 were dropped, and messages were grouped
   (a contrast group or near-duplicates always share a split) before splitting into
   train / val / test (`scripts/split_new.py`).

## What you can download

[`data/labels.jsonl`](data/labels.jsonl): the 2,456 published rows of the v2.1 dataset
(everything except `real`), one JSON object per line:

- `id`, `source`, `split` (train 1,712 / val 372 / test 372), `group`
- `message`: the text. In 3 rows an email address or a public IP was replaced with
  `[email]` or `[ip]`.
- `task_type` and the 11 fields (1 to 5), `difficulty`, `tier` (1 to 4)
- `label_method`, and `origin` (where a public prompt came from)

## Credit and licences

- **LMArena, Arena Human Preference 140k** (`lmarena-ai/arena-human-preference-140k`),
  CC-BY-4.0. Only the first user prompt is used, never the model answers.
  https://huggingface.co/datasets/lmarena-ai/arena-human-preference-140k
- **DevGPT: Studying Developer-ChatGPT Conversations**, by Xiao, Treude, Hata and Matsumoto
  (MSR 2024 Mining Challenge), Zenodo record 8303722, CC-BY-4.0. Only the first prompt of
  each shared conversation is used. https://zenodo.org/records/8303722

Both were filtered, de-duplicated, sampled (about 500 each) and labelled as described above.
The labels are machine-made and were spot-checked, not hand-checked one by one.
