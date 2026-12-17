# Train the tier model (MVP version of Stage 5). Written by Claude at David's request.
#
# Ordinal LR: 11 field scores (1-5) -> tier (1-4).
# It is trained on the TEACHER's field scores, not on the encoder's, so it never sees
# encoder outputs on messages the encoder trained on (no cross-fitting needed).
# It is then checked on val with the ENCODER's predicted fields, which is how it runs in the app.
#
# Run from build/option-8/:
#     .venv\Scripts\python.exe scripts\train_tier_lr.py

from pathlib import Path

import joblib
import mord
import numpy as np
import torch
from torch.utils.data import DataLoader
from transformers import AutoTokenizer

from router8.encoder import MultiHeadEncoder
from router8.encoder_data import FIELDS, load_usable, collate, ScoreDataset
from router8.metrics import accuracy, mean_abs_error, over_routing_rate, under_routing_rate
from router8.policy import pick_tier

HERE = Path(__file__).resolve().parent.parent
MODEL_PATH = str(HERE / "bert_models" / "deberta-v3-small")
ENCODER_WEIGHTS = HERE / "models" / "encoder" / "best.pt"
OUT = HERE / "models" / "tier_lr.joblib"


def with_tier(rows):
    return [r for r in rows if r["tier"] is not None]


def teacher_fields(rows):
    return np.array([[r[f] for f in FIELDS] for r in rows], dtype=float)


def encoder_fields(rows):
    """Encoder's expected score per field (probability-weighted average of 1..5)."""
    tok = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = MultiHeadEncoder(MODEL_PATH)
    model.load_state_dict(torch.load(ENCODER_WEIGHTS))
    model.eval()
    dl = DataLoader(ScoreDataset(rows), batch_size=32, shuffle=False, collate_fn=lambda b: collate(b, tok))
    scores = torch.arange(1, 6, dtype=torch.float32)
    out = []
    with torch.no_grad():
        for enc, _ in dl:
            probs = model(enc["input_ids"], enc["attention_mask"]).softmax(dim=-1)  # [B, 11, 5]
            out.append((probs * scores).sum(dim=-1))                               # [B, 11]
    return torch.cat(out).numpy()


def report(name, y, probs, threshold):
    preds = [pick_tier(p, threshold) for p in probs]
    print(f"  {name:<28} acc {accuracy(y, preds):.3f}  mae {mean_abs_error(y, preds):.3f}  "
          f"under {under_routing_rate(y, preds):.3f}  over {over_routing_rate(y, preds):.3f}")


def main():
    train = with_tier(load_usable("train"))
    val = with_tier(load_usable("val"))
    print(f"rows with a tier: train {len(train)}, val {len(val)}")

    X_train = teacher_fields(train)
    y_train = np.array([r["tier"] for r in train])
    y_val = [r["tier"] for r in val]

    lr = mord.LogisticAT(alpha=1.0)
    lr.fit(X_train, y_train)

    X_val_teacher = teacher_fields(val)
    X_val_encoder = encoder_fields(val)

    p_teacher = lr.predict_proba(X_val_teacher)
    p_encoder = lr.predict_proba(X_val_encoder)

    for threshold in [0.5, 0.4, 0.3]:
        print(f"\nthreshold {threshold}")
        report("teacher fields (ceiling)", y_val, p_teacher, threshold)
        report("encoder fields (the app)", y_val, p_encoder, threshold)

    joblib.dump(lr, OUT)
    print(f"\nsaved {OUT}")


if __name__ == "__main__":
    main()
