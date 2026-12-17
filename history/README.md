# The road to toben

toben started as a capstone project: a router that reads a coding request and picks the
cheapest Claude model that can handle it. This folder keeps every version of that router,
from the first draft to the model toben runs today, so you can see how it got here.

*Claude wrote these write-ups from David's build notes, results files and commit history.
The code and docs inside each version folder are as they were at the time.*

## The versions

Every version answers the same question: given one message, which tier is enough?
Tier 1 = Haiku, 2 = Sonnet, 3 = Opus, 4 = Fable. The number that matters most is
**under-routing**: how often the router picks a model that's too weak, so the answer is bad.
Over-routing (too strong, money wasted) was capped at 0.25.

| Version | Date | What it is | Under | Over |
|---|---|---|---|---|
| [v1.1](v1.1/VERSION.md) | Nov 30 | First draft: sentence embeddings (or TF-IDF) + logistic regression | 0.080* | 0.054* |
| [v1.2](v1.2/VERSION.md) | Dec 3 | Restart as "Option 8": multinomial LR on 3 hand-made features | 0.348 | 0.107 |
| [v1.3](v1.3/VERSION.md) | Dec 3-5 | Ordinal LR + a threshold you can tune | 0.250 | 0.223 |
| [v1.4](v1.4/VERSION.md) | Dec 6 | Features from NVIDIA's prompt-complexity classifier | 0.241 | 0.259 |
| [v1.5](v1.5/VERSION.md) | Dec 6 | NVIDIA + hand-made features together (9) | 0.161 | 0.232 |
| [v1.6](v1.6/VERSION.md) | Dec 9 | Add NVIDIA's task-type probabilities (21 features) | 0.125 | 0.241 |
| [v1.7](v1.7/VERSION.md) | Dec 9 | Better hand-made features: log word count, question, scope words | 0.116 | 0.250 |
| [v2.1](v2.1/VERSION.md) | Dec 12-16 | **Own encoder**: DeBERTa scores 11 fields, ordinal LR picks the tier | 0.117† | 0.107† |

\* Same messages and validation split as v1.2 to v1.7 (773 messages Claude wrote, 112 in
validation), but scored with plain argmax, no threshold. TF-IDF did even better (0.045 / 0.054).
On messages written to fit the tiers, matching words works; the question was what would hold
up on real requests.\
† v2.1 is scored on a new, bigger and harder dataset (real messages, public prompts and more
synthetic ones; 486 validation messages). It is the first version that keeps under-routing
low *and* cuts over-routing in half.

## What changed along the way

1. **Text classifier → features you can explain (v1.1 → v1.2).** v1.1 scored well on
   Claude-written messages, but it can't say *why* it picked a tier. The new design ("Option 8"
   in [the research notes](docs/BUILD-ROUTER-MODEL.md)): describe each message with a few
   numbers a person can read, then let an ordinal model turn them into a tier. v1.2 to v1.7
   build that up with cheap features before training an encoder for it.
2. **Classes → an ordered scale (v1.3).** Tiers are ordered, so ordinal regression fits them
   better than plain classification, and a threshold turns "how cautious" into one knob.
3. **Borrowing a bigger model's judgement (v1.4 to v1.7).** NVIDIA's prompt classifier added
   complexity scores and task types. Combined with hand-made features, under-routing fell
   from 0.25 to 0.12. Most remaining mistakes were the hardest (tier 4) requests.
4. **Training its own encoder (v2.1).** Instead of borrowing NVIDIA's idea of complexity, a
   DeBERTa-v3-small encoder learns 11 fields from a rubric (scope, risk, reasoning depth…),
   and the ordinal model reads those. The fields are why toben's card can show *why* it
   picked a tier.

## Also here

- [DATA.md](DATA.md): where the training messages came from, how they were labelled, and
  what is (and isn't) published. The published labels are in [data/labels.jsonl](data/labels.jsonl).
- [docs/](docs/): the original plan, the research notes comparing 7 router designs, and the
  learning notes written while building it.
- The trained model of every version is on Hugging Face:
  [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model),
  one folder (and tag) per version. v1.x models are pickled scikit-learn/mord files: load
  them only if you trust them.
