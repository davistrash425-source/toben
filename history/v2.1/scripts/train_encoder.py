# Train the multi-head encoder (Stage 4e). Written by Claude at David's request.
# Run from build/option-8/, for example:
#     .venv\Scripts\python.exe scripts\train_encoder.py --quick
#     .venv\Scripts\python.exe scripts\train_encoder.py --epochs 6 --out models/encoder/e6.pt

import argparse
from pathlib import Path
import time

import torch
from torch import nn
from torch.utils.data import DataLoader
from transformers import AutoTokenizer

from router8.encoder import MultiHeadEncoder
from router8.encoder_data import load_usable, collate, ScoreDataset
from router8.training import evaluate, train_one_epoch

# scripts/ -> build/option-8/
HERE = Path(__file__).resolve().parent.parent
MODEL_PATH = str(HERE / "bert_models" / "deberta-v3-small")


def parse_args():
    parser = argparse.ArgumentParser(description="Train the multi-head encoder")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", default="models/encoder/best.pt", help="where to save the best epoch")
    parser.add_argument("--quick", action="store_true", help="64 rows, 1 epoch, no saving (~30 s)")
    return parser.parse_args()


def main():
    args = parse_args()
    torch.manual_seed(args.seed)

    tok = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = MultiHeadEncoder(MODEL_PATH)

    train_rows = load_usable("train")
    if args.quick:
        train_rows = train_rows[:64]

    train_dl = DataLoader(
        ScoreDataset(train_rows),
        batch_size=args.batch_size,
        shuffle=True,
        collate_fn=lambda b: collate(b, tok),
    )

    lossf = nn.CrossEntropyLoss()
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)

    if args.quick:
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

    save_path = HERE / args.out
    save_path.parent.mkdir(parents=True, exist_ok=True)
    best = -1

    print(f"settings: epochs {args.epochs}  batch {args.batch_size}  lr {args.lr}  seed {args.seed}  out {save_path}")

    for epoch in range(1, args.epochs + 1):
        start = time.time()
        loss = train_one_epoch(model, train_dl, opt, lossf)
        kappas = evaluate(model, val_dl)
        mean = sum(kappas.values()) / len(kappas)

        minutes = (time.time() - start) / 60
        print(f"\nepoch {epoch}: train loss {loss:.3f}  mean val kappa {mean:.3f}  ({minutes:.1f} min)", flush=True)
        for field, k in kappas.items():
            print(f"    {field:<17} {k:.2f}")

        # Save only on a new best, so a worse (overfit) later epoch can't overwrite it.
        if mean > best:
            best = mean
            torch.save(model.state_dict(), save_path)
            print(f"    new best -> saved to {save_path}", flush=True)
        else:
            print(f"    not better than {best:.3f}, not saved", flush=True)

    print(f"\ndone. best mean val kappa {best:.3f}")


if __name__ == "__main__":
    main()
