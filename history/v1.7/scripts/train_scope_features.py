"""Train the router on 6 NVIDIA scores + 12 task types + 3 hand-made features:
log(word_n), has_question, scope_words. (has_code_block dropped: never fires in the data.)

Trains on the train split only, reports val, saves models/nv_task_scope.joblib.
Does NOT overwrite models/nv_features_task_hand.joblib (the one route() loads).
"""
from pathlib import Path
import warnings

import joblib
import mord
import numpy as np

from router8.data import load_rows, rows_in_split
from router8.metrics import confusion_matrix, print_metrics, under_routing_rate, over_routing_rate
from router8.policy import pick_tier

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILE_PATH = ROOT / "data" / "nvidia_features_and_task.jsonl"
OLD_MODEL_PATH = ROOT / "models" / "nv_features_task_hand.joblib"
NEW_MODEL_PATH = ROOT / "models" / "nv_task_scope.joblib"

from router8.features import scope_features as hand_features_v2


def hand_features_v1(text):
    return [len(text.split()), 1 if "```" in text else 0, 1 if "?" in text else 0]


def table(rows, hand_fn):
    X, y = [], []
    for r in rows:
        hand = hand_fn(r["message"])
        hand = list(hand.values()) if isinstance(hand, dict) else hand
        X.append(list(r["features"].values()) + list(r["task_types"].values()) + hand)
        y.append(r["tier"])
    return np.array(X, dtype=float), np.array(y)


def report(title, model, X_val, y_val):
    probs = model.predict_proba(X_val)
    preds = [pick_tier(p, 0.40) for p in probs]
    print_metrics(title + " (t=0.40)", y_val, preds)
    for t in [0.35, 0.40, 0.45, 0.50]:
        p = [pick_tier(pr, t) for pr in probs]
        print(f"  t={t:.2f}  under={under_routing_rate(y_val, p):.3f}  over={over_routing_rate(y_val, p):.3f}")
    print("  confusion (rows = true tier 1-4):", confusion_matrix(list(y_val), preds))
    print()


def main():
    rows = load_rows(FILE_PATH)
    train_rows = rows_in_split(rows, "train")
    val_rows = rows_in_split(rows, "val")

    X_tr, y_tr = table(train_rows, hand_features_v2)
    X_va, y_va = table(val_rows, hand_features_v2)
    model = mord.LogisticAT()
    model.fit(X_tr, y_tr)
    joblib.dump(model, NEW_MODEL_PATH)
    print(f"saved {NEW_MODEL_PATH.name}  ({X_tr.shape[1]} features, {len(y_tr)} train rows)\n")

    old = joblib.load(OLD_MODEL_PATH)
    X_va_old, _ = table(val_rows, hand_features_v1)
    report("CURRENT model (word_n, code, ?)", old, X_va_old, y_va)
    report("NEW model (log_word_n, ?, scope)", model, X_va, y_va)


if __name__ == "__main__":
    main()
