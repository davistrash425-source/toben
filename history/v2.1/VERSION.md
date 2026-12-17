# v2.1: Own encoder: DeBERTa → 11 fields → ordinal LR

*Dec 12-16, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

The full Option 8 design. A **DeBERTa-v3-small** encoder (141M parameters) with one head
per rubric field reads the message and scores 11 fields from 1 to 5: scope, ambiguity,
investigation, reasoning depth, planning, context needed, domain expertise, risk, hard to
verify, scale, difficulty. An ordinal LR turns the 11 expected scores into P(tier 1..4), and
toben picks the lowest tier whose chance of being too weak is at most 0.40.
Code: `router8/encoder.py`, `encoder_router.py`, `training.py`, `scripts/train_encoder.py`,
`scripts/train_tier_lr.py`, `scripts/export_app_model.py`; `app.py` is the Streamlit demo
from the MVP, `web/` the slides. Trained on a laptop CPU, ~55 ms per message.

## Data

A new dataset of 3,213 messages: the 773, 690 new hard and border-line ones, 993 public
prompts and 757 of David's own messages, all scored on 11 fields by Opus 5.5 with
`data/FIELDS.md`. See [DATA.md](../DATA.md).

## Results

Validation (486 messages, threshold 0.40): under **0.117**, over **0.107**, accuracy 0.776.
Using the labeller's own field scores instead of the encoder's would reach 0.916 accuracy:
the gap is what a better encoder could still win.

## Where it is now

This is the model toben 2.1.0 runs. Next versions will be v2.2 and up.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v2.1), the repo root at tag `v2.1` (`encoder_fp16.pt`, tokenizer, `config.json`, `tier_lr.joblib`).
