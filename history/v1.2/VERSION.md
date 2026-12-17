# v1.2: Option 8 begins: multinomial LR on hand-made features

*Dec 3, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

A fresh start on the Option 8 design, built in stages to learn each part. Stage 2's
baseline: 3 hand-made features (word count, has a code block, has a question mark) and a
plain multinomial logistic regression (`scripts/train_lr.py`, `router8/`).

## Data

The same 773 messages and splits as v1.1 (`data/messages.jsonl`).

## Results

Validation: under **0.348**, over 0.107, accuracy 0.545. "Always tier 1" gets under 0.696.

## Why it moved on

Plain LR treats the tiers as unrelated labels, and there's no way to trade cost for safety.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v1.2), `v1.2/lr_features.joblib`.
