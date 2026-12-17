# v1.6: 21 features: add task types

*Dec 9, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

The NVIDIA model also gives the probability of 12 task types (open QA, code generation,
rewrite…). Adding them gives 21 features: 6 complexity, 12 task types, 3 hand-made
(`scripts/build_nvidia_features_and_task.py`, `scripts/exp_tasks_as_features.py`).
Also tried and dropped: putting `"Prompt: "` before each message. `RESULTS_STAGE2.md` in
v2.1's folder has the full write-up of this stage.

## Data

The same 773 messages.

## Results

Validation at 0.40: under **0.125**, over 0.241, accuracy 0.634. Tier-4 misses went from
13 of 23 to 9. Confidence was roughly calibrated, slightly under-confident.

## Why it moved on

The baseline any trained encoder now has to beat.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v1.6), `v1.6/nv_features_task_hand.joblib`.
