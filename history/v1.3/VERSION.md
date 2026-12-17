# v1.3: Ordinal LR and a threshold

*Dec 3-5, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

Same 3 features, but an **ordinal** logistic regression (`mord.LogisticAT`): one difficulty
score and 3 cut-points, so tiers stay in order. `pick_tier(probs, threshold)` turns the
probabilities into a tier, and the threshold is a cost knob (`scripts/train_ordinal.py`,
`scripts/tune_threshold.py`, threshold sweep).

## Data

The same 773 messages and splits.

## Results

Validation at threshold 0.45: under **0.250**, over 0.223.

## Why it moved on

Ordinal clearly beat multinomial (0.348 → 0.250). But 3 surface features can't see what a task needs.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v1.3), `v1.3/ordinal_features.joblib`.
