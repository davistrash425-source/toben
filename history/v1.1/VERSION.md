# v1.1: First draft: embeddings + logistic regression

*Nov 30, 2026. Written by Claude from the build notes; everything else in this folder is as it was then.*

## What it is

The first router ("Option 2" in the research notes). It embeds the message with a small
sentence model (`BAAI/bge-small-en-v1.5`, or OpenAI embeddings if a key is set) and a
logistic regression picks one of 4 tiers. Below 0.5 confidence it takes the higher of the
top two tiers, to be safe. A TF-IDF + LR version and a keyword rule were trained as baselines.

## Data

773 messages written by Claude, one file per tier (`data/raw/tier1.txt` to `tier4.txt`)
plus 40 contrast groups: the same topic at different tiers. Labelled with `data/RUBRIC.md`.

## Results

Validation (112 messages):

| Model | Under | Over | Accuracy |
|---|---|---|---|
| Always tier 2 | 0.429 | 0.304 | 0.268 |
| Keyword rule | 0.152 | 0.071 | 0.777 |
| TF-IDF + LR | 0.045 | 0.054 | 0.902 |
| Embedding + LR | 0.080 | 0.054 | 0.866 |

Full report: `models/report.md`.

## Why it moved on

It works on these messages, but it can't explain a pick, and the messages were written to
fit the tiers. The project moved to "Option 8": a few readable numbers per message, then an
ordinal model. This folder was deleted from the capstone repo on Dec 3.

## Model

On Hugging Face: [Davi876598/token-manager-router-model](https://huggingface.co/Davi876598/token-manager-router-model/tree/v1.1), `v1.1/embedding_lr.joblib`, `v1.1/tfidf_lr.joblib`.
