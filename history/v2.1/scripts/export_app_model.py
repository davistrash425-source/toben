# Bundle everything the app needs into models/app/. Written by Claude at David's request.
#   config.json, tokenizer.json, tokenizer_config.json  (from bert_models/deberta-v3-small)
#   encoder_fp16.pt   (models/encoder/best.pt saved in 16-bit: half the size, same answers)
#   tier_lr.joblib    (from scripts/train_tier_lr.py)
#
# Run from build/option-8/:
#     .venv\Scripts\python.exe scripts\export_app_model.py

from pathlib import Path
import shutil

import torch

HERE = Path(__file__).resolve().parent.parent
BACKBONE = HERE / "bert_models" / "deberta-v3-small"
APP_DIR = HERE / "models" / "app"


def main():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    for name in ["config.json", "tokenizer.json", "tokenizer_config.json"]:
        shutil.copy(BACKBONE / name, APP_DIR / name)
    shutil.copy(HERE / "models" / "tier_lr.joblib", APP_DIR / "tier_lr.joblib")

    state = torch.load(HERE / "models" / "encoder" / "best.pt", map_location="cpu")
    half = {k: (v.half() if v.is_floating_point() else v) for k, v in state.items()}
    torch.save(half, APP_DIR / "encoder_fp16.pt")

    for f in sorted(APP_DIR.iterdir()):
        print(f"{f.name:<24} {f.stat().st_size / 1e6:8.1f} MB")


if __name__ == "__main__":
    main()
