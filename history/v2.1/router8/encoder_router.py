# The MVP router: message -> encoder (11 field scores) -> ordinal LR -> tier.
# Written by Claude at David's request (MVP, 2026-12-13).
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import torch
from transformers import AutoTokenizer

from router8.encoder import MultiHeadEncoder
from router8.encoder_data import FIELDS
from router8.policy import pick_tier

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "models" / "app"   # made by scripts/export_app_model.py
THRESHOLD = 0.40                    # val: under-routing 0.117, over-routing 0.107
MAX_CHARS = 20_000                  # longer messages are refused, not just truncated
MAX_TOKENS = 256                    # the encoder was trained on at most 256 tokens

MODEL_NAMES = {1: "haiku", 2: "sonnet", 3: "opus", 4: "fable"}


@dataclass
class EncoderRouteResult:
    tier: int
    model: str
    confidence: float
    tier_probs: list    # probability of tier 1..4
    fields: dict        # field name -> expected score, 1.0 to 5.0


class EncoderRouter:
    def __init__(self, app_dir=APP_DIR, threshold=THRESHOLD):
        app_dir = Path(app_dir)
        self.threshold = threshold
        self.tok = AutoTokenizer.from_pretrained(str(app_dir))
        self.model = MultiHeadEncoder(str(app_dir), pretrained=False)
        state = torch.load(app_dir / "encoder_fp16.pt", map_location="cpu")
        self.model.load_state_dict({k: (v.float() if v.is_floating_point() else v) for k, v in state.items()})
        self.model.eval()
        self.tier_lr = joblib.load(app_dir / "tier_lr.joblib")

    def route(self, message: str) -> EncoderRouteResult:
        if not isinstance(message, str) or not message.strip():
            raise ValueError("message is empty")
        if len(message) > MAX_CHARS:
            raise ValueError(f"message is longer than {MAX_CHARS} characters")

        enc = self.tok([message], truncation=True, max_length=MAX_TOKENS, return_tensors="pt")
        with torch.no_grad():
            probs = self.model(enc["input_ids"], enc["attention_mask"]).softmax(dim=-1)[0]  # [11, 5]
        expected = (probs * torch.arange(1, 6, dtype=torch.float32)).sum(dim=-1).numpy()   # [11]

        tier_probs = self.tier_lr.predict_proba(np.array([expected]))[0]
        tier = pick_tier(tier_probs, self.threshold)
        return EncoderRouteResult(
            tier=tier,
            model=MODEL_NAMES[tier],
            confidence=float(tier_probs[tier - 1]),
            tier_probs=[float(p) for p in tier_probs],
            fields={f: float(s) for f, s in zip(FIELDS, expected)},
        )
