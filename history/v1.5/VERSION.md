# v1.5: NVIDIA + hand-made features

*Dec 6, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

Both sets together: 6 NVIDIA scores + 3 hand-made features into one ordinal LR
(`scripts/train_ordinal_combined.py`). `route()` now runs both models.

## Data

The same 773 messages.

## Results

Validation at 0.40: under **0.161**, over 0.232.

## Why it moved on

A big drop in under-routing. Almost every remaining miss was a tier-4 message sent lower.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v1.5), `v1.5/ordinal_combined.joblib`.
