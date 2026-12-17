"""Optional: toben downloads encoder_fp16.pt straight from Hugging Face and ships
tier_lr.json in the package (src/toben/tier_lr.json). Use this script when the model is
retrained: it writes a new tier_lr.json (copy it into src/toben/) and a safetensors copy.

Convert the trained MVP model into the files toben downloads.

Input: a models/app folder from the training repo (config.json, tokenizer files,
encoder_fp16.pt, tier_lr.joblib). Output: a folder with safetensors + JSON only, so a
user's computer never unpickles anything downloaded from the internet.

Run with the training environment (it needs mord to read tier_lr.joblib):
    python training/export_weights.py <models/app> <out folder>
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

import joblib
import torch
from safetensors.torch import save_file

THRESHOLD = 0.40  # validation: under-routing 0.117, over-routing 0.107
COPY = ["config.json", "tokenizer.json", "tokenizer_config.json"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(src: str, out: str) -> None:
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name in COPY:
        shutil.copyfile(src / name, out / name)

    state = torch.load(src / "encoder_fp16.pt", map_location="cpu", weights_only=True)
    state = {k: v.contiguous() for k, v in state.items()}
    save_file(state, str(out / "encoder.safetensors"))

    lr = joblib.load(src / "tier_lr.joblib")
    (out / "tier_lr.json").write_text(
        json.dumps(
            {"coef": lr.coef_.tolist(), "theta": lr.theta_.tolist(), "threshold": THRESHOLD}
        ),
        encoding="utf-8",
    )

    files = COPY + ["encoder.safetensors", "tier_lr.json"]
    manifest = {"format": 1, "sha256": {name: sha256(out / name) for name in files}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"wrote {len(files) + 1} files to {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
