# v1.4: Features from NVIDIA's prompt classifier

*Dec 6, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

Instead of training an encoder yet, borrow one: `nvidia/prompt-task-and-complexity-classifier`
(DeBERTa-v3-base) scores 6 complexity dimensions per message (creativity, reasoning,
contextual knowledge, few-shots, domain knowledge, constraints). Those 6 numbers feed the
ordinal LR (`router8/nvidia_features.py`, `scripts/build_nvidia_features.py`,
`scripts/train_ordinal_nvidia.py`).

## Data

The same 773 messages; NVIDIA scores cached in `data/nvidia_features.jsonl`.

## Results

Validation at 0.45: under **0.241**, over 0.259: about the same as the 3 hand-made features.

## Why it moved on

NVIDIA alone wasn't better, but it saw different things than the hand-made features.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v1.4), `v1.4/ordinal_nvidia_features.joblib`.
