# Stage 4d-4 training loop. Written by Claude at David's request.
# QUICK_TEST = True: 64 rows, 1 epoch (~30 s). False: full run, 3 epochs (~40 min).

from pathlib import Path
import time

import torch
from torch import nn
from torch.utils.data import DataLoader
from transformers import AutoTokenizer

from router8.encoder import MultiHeadEncoder
from router8.encoder_data import load_usable, collate, ScoreDataset
from router8.training import evaluate, train_one_epoch

QUICK_TEST = True
EPOCHS = 3
BATCH_SIZE = 16
LR = 2e-5
SEED = 0

HERE = Path(__file__).resolve().parent
MODEL_PATH = str(HERE / "bert_models" / "deberta-v3-small")
SAVE_DIR = HERE / "models" / "encoder"
SAVE_PATH = SAVE_DIR / "best.pt"


def main():
    torch.manual_seed(SEED)

    tok = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = MultiHeadEncoder(MODEL_PATH)

    train_rows = load_usable("train")
    if QUICK_TEST:
        train_rows = train_rows[:64]

    train_dl = DataLoader(
        ScoreDataset(train_rows),
        batch_size=BATCH_SIZE,
        shuffle=True,
        collate_fn=lambda b: collate(b, tok),
    )

    lossf = nn.CrossEntropyLoss()
    opt = torch.optim.AdamW(model.parameters(), lr=LR)

    if QUICK_TEST:
        start = time.time()
        loss = train_one_epoch(model, train_dl, opt, lossf)
        print(f"quick test: avg train loss {loss:.3f}  ({time.time() - start:.0f} s)")
        return

    val_dl = DataLoader(
        ScoreDataset(load_usable("val")),
        batch_size=32,
        shuffle=False,
        collate_fn=lambda b: collate(b, tok),
    )

    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    best = -1

    for epoch in range(1, EPOCHS + 1):
        start = time.time()
        loss = train_one_epoch(model, train_dl, opt, lossf)
        kappas = evaluate(model, val_dl)
        mean = sum(kappas.values()) / len(kappas)

        minutes = (time.time() - start) / 60
        print(f"\nepoch {epoch}: train loss {loss:.3f}  mean val kappa {mean:.3f}  ({minutes:.1f} min)")
        for field, k in kappas.items():
            print(f"    {field:<17} {k:.2f}")

        # Save only on a new best, so a worse (overfit) later epoch can't overwrite it.
        if mean > best:
            best = mean
            torch.save(model.state_dict(), SAVE_PATH)
            print(f"    new best -> saved to {SAVE_PATH}")
        else:
            print(f"    not better than {best:.3f}, not saved")

    print(f"\ndone. best mean val kappa {best:.3f}")


if __name__ == "__main__":
    main()
