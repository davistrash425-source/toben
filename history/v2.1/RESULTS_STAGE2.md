# Stage 2 results: cheap baseline router

**Claude:** Claude wrote this whole file on 2026-12-09 at David's request, from the outputs of his scripts (all rerun that day). David reviews and edits it.\

## 1. Setup

- **Data:** 773 coding-assistant messages with tier labels 1 to 4 (`data/messages.jsonl`, labelled by Claude following `data/RUBRIC.md`). Split: train 549, val 112, test 112. **The test split has not been opened**; it is used once, in Stage 6. Every number below is on **val** unless it says train.
- **Task:** message → tier 1 (haiku) to 4 (fable), plus a confidence.
- **Main metric:** **under-routing rate**, the share of messages sent to a tier below the true one (the model is too weak, the answer is bad). **Over-routing** (too strong a model, money wasted) is capped at **0.25**. Accuracy and MAE are reported but don't decide anything.
- **Decision rule:** ordinal models give `P(tier = k)`. `pick_tier(probs, threshold)` picks the highest tier whose `P(tier >= k)` reaches the threshold, so the threshold is a cost knob: lower means more cautious (fewer under, more over).

## 2. Results

Feature sets:
- **hand-made (3):** word count, has a code block, has a question mark.
- **NVIDIA (6):** creativity, reasoning, contextual knowledge, few-shots, domain knowledge, constraints, from `nvidia/prompt-task-and-complexity-classifier` (no training of our own).
- **task types (12):** the same NVIDIA model's task-type probabilities (Open QA, Code Generation, Rewrite, ...).

| model | features | threshold | under | over | accuracy | MAE |
|---|---|---|---|---|---|---|
| always tier 1 (baseline) | none | - | 0.696 | 0.000 | 0.304 | 1.330 |
| multinomial LR | hand (3) | argmax | 0.348 | 0.107 | 0.545 | 0.625 |
| ordinal LR | hand (3) | 0.45 | 0.250 | 0.223 | - | - |
| ordinal LR | NVIDIA (6) | 0.45 | 0.241 | 0.259 | - | - |
| ordinal LR | NVIDIA + hand (9) | 0.40 | 0.161 | 0.232 | - | - |
| **ordinal LR** | **NVIDIA + task types + hand (21)** | **0.40** | **0.125** | **0.241** | 0.634* | 0.420* |

\* accuracy and MAE at threshold 0.40.

Threshold sweep for the two best models:

| threshold | 9 features under / over | 21 features under / over |
|---|---|---|
| 0.35 | 0.134 / 0.321 | 0.107 / 0.304 |
| 0.40 | 0.161 / 0.232 | **0.125 / 0.241** |
| 0.45 | 0.188 / 0.188 | 0.170 / 0.205 |
| 0.50 | 0.205 / 0.161 | 0.179 / 0.170 |

What the table says:
- Every model beats "always tier 1" by a wide margin.
- **Ordinal beats multinomial on the main metric** with the same 3 features (under 0.348 → 0.250), because it knows tiers are ordered and the threshold lets us trade over for under.
- **NVIDIA alone is not better than the 3 hand-made features** (0.241 vs 0.250 under, with more over). The two sets help each other: combined is clearly better than either.
- Train and val rates are close (21 features at 0.40: train 0.124 / 0.255), so no sign of overfitting.

## 3. Where it fails: tier 4

Val confusion matrix at threshold 0.40 (rows = true tier, columns = predicted tier 1 to 4):

```
9 features                 21 features
[23,  9,  2,  0]           [23, 10,  1,  0]
[ 1, 19, 10,  0]           [ 1, 20,  7,  2]
[ 0,  4, 16,  5]           [ 0,  4, 14,  7]
[ 0,  2, 11, 10]           [ 0,  3,  6, 14]
```

Under-routed per true tier:

| true tier | n | 9 features | 21 features |
|---|---|---|---|
| 1 | 34 | 0 | 0 |
| 2 | 30 | 1 | 1 |
| 3 | 25 | 4 | 4 |
| 4 | 23 | **13 (57%)** | **9 (39%)** |

- Almost all under-routing is **tier-4 messages**, which is the costliest mistake (the hardest tasks get a weaker model).
- The task-type features fixed 4 of them. That is the whole gain; tiers 1 to 3 did not change.
- Cost: over-routing went from 26 to 27 messages, and **2 tier-2 messages now jump to tier 4** (two tiers too high). Example: "add a login page to my app and connect it to the database with tests please" went from tier 3 to tier 4.

## 4. Calibration

Is the confidence honest? Checked on the 9-feature model at 0.40, confidence = `P(chosen tier)`:

| bucket | n | average confidence | actual accuracy |
|---|---|---|---|
| high (>= 0.55) | 34 | 0.864 | 0.912 |
| mid | 29 | 0.471 | 0.517 |
| low (<= 0.45) | 49 | 0.360 | 0.449 |

- Roughly calibrated: accuracy goes up with confidence, and is close to it in each bucket.
- Slightly **under-confident** (accuracy is a bit above confidence everywhere).
- Only 34 of 112 are high-confidence, so most routing decisions are unsure. That matters for Stage 3 of the session monitor (`checkModel`), which should only switch model on a confident pick.
- Not yet rechecked on the 21-feature model.

## 5. Experiments

| experiment | result (val, 0.40) | decision |
|---|---|---|
| Add `"Prompt: "` before each message for the NVIDIA model | 0.170 / 0.241 vs 0.161 / 0.232 without | **Dropped.** A hair worse, 1 or 2 messages, within noise. |
| Add the 12 task-type probabilities as features (9 → 21) | 0.125 / 0.241 vs 0.161 / 0.232 | **Kept.** 4 fewer under-routed (all tier 4), 1 more over-routed, still under the 0.25 cap. |

## 6. Decision and limits

**Decision:** `route()` (`router8/router.py`) now uses the 21-feature ordinal LR (`models/nv_features_task_hand.joblib`) at **threshold 0.40**. Feature order: 6 NVIDIA, 12 task types, 3 hand-made. 27 tests pass.

**Limits (what we don't know yet):**
- **Small val set.** 112 messages; one message moves a rate by about 0.009. The 21-vs-9 gain is 4 messages, so it is real but not large.
- **Close to the cap.** Over-routing is 27/112 = 0.241; one more message would reach the 0.25 cap. A new data set could push it over.
- **Threshold chosen on val.** Picking 0.40 by looking at val makes val slightly optimistic; the test split in Stage 6 gives the honest number.
- **Labels are from one labeller** (Claude, following the rubric) and have not been hand-checked yet. That happens in Stage 3.
- **Tier 4 is still the weak spot:** 9 of 23 still under-routed.
- **Robustness not handled yet:** an empty message gets a confident low tier, messages over 512 tokens aren't truncated, and `route()` runs the NVIDIA backbone twice per message (once for features, once for task types).

**What Stage 2 is for:** this is the baseline. Option 8's own encoder (Stages 3 to 5) has to beat **under 0.125 at over <= 0.25** on the same val split to be worth it.\
