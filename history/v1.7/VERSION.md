# v1.7: Better hand-made features (last NVIDIA version)

*Dec 9, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

The hand-made features are replaced: log of the word count, has a question, and **scope
words** (words that signal a big job). "Has a code block" was dropped: it never fired.
18 NVIDIA features + these 3, threshold 0.36 (`scripts/train_scope_features.py`,
`router8/features.py`).

## Data

The same 773 messages.

## Results

Validation at 0.36: under **0.116**, over 0.250. Ties v1.6 at its best threshold; cross-validation on train favoured the new features.

## Why it moved on

The NVIDIA route was close to its limit, and its scores mean what NVIDIA trained them to
mean, not what this router needs. Next: label a bigger, realistic dataset with a rubric
written for this problem, and train an encoder on it.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v1.7), `v1.7/nv_task_scope.joblib`.
