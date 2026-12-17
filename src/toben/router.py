"""message -> encoder (11 field scores) -> ordinal logistic regression -> tier 1..4."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from toben.config import load_config
from toben.model import FIELDS

TIER_LR = Path(__file__).with_name("tier_lr.json")  # the tier step's 14 numbers, shipped
MAX_CHARS = 20_000  # longer messages are refused
MAX_TOKENS = 256  # the encoder was trained on at most 256 tokens


@dataclass
class RouteResult:
    tier: int
    model: str
    confidence: float
    tier_probs: list[float]
    fields: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def tier_probs(scores: np.ndarray, coef: np.ndarray, theta: np.ndarray) -> np.ndarray:
    """All-threshold ordinal logistic regression: P(tier = 1..k) for one row of scores."""
    eta = theta - float(scores @ coef)
    cumulative = 1.0 / (1.0 + np.exp(-eta))  # P(tier <= j)
    return np.diff(np.concatenate([[0.0], cumulative, [1.0]]))


def pick_tier(probs, threshold: float) -> int:
    """Lowest tier where the chance that a higher tier is needed is at most `threshold`."""
    for tier in range(1, len(probs) + 1):
        if sum(probs[tier:]) <= threshold:
            return tier
    return len(probs)


class Router:
    def __init__(self, model_dir: str | Path | None = None, config: dict | None = None):
        import torch
        from safetensors.torch import load_file
        from transformers import AutoTokenizer

        from toben.model import MultiHeadEncoder
        from toben.weights import ensure_weights

        folder = Path(model_dir) if model_dir else ensure_weights()
        self.config = config or load_config()
        self.tok = AutoTokenizer.from_pretrained(str(folder))
        self.model = MultiHeadEncoder(str(folder))
        if (folder / "encoder.safetensors").is_file():
            state = load_file(str(folder / "encoder.safetensors"))
        else:
            # weights_only: PyTorch's safe loader, which reads tensors and runs no code.
            state = torch.load(folder / "encoder_fp16.pt", map_location="cpu", weights_only=True)
        self.model.load_state_dict(
            {k: v.float() if v.is_floating_point() else v for k, v in state.items()}
        )
        self.model.eval()
        lr = json.loads(TIER_LR.read_text(encoding="utf-8"))
        self.coef = np.array(lr["coef"], dtype=np.float64)
        self.theta = np.array(lr["theta"], dtype=np.float64)
        self.threshold = float(self.config.get("threshold", lr["threshold"]))
        self._torch = torch

    def scores(self, message: str) -> np.ndarray:
        """Expected score (1.0 to 5.0) for each of the 11 fields."""
        torch = self._torch
        enc = self.tok([message], truncation=True, max_length=MAX_TOKENS, return_tensors="pt")
        with torch.no_grad():
            probs = self.model(enc["input_ids"], enc["attention_mask"]).softmax(dim=-1)[0]
        return (probs * torch.arange(1, 6, dtype=torch.float32)).sum(dim=-1).numpy()

    def route(self, message: str) -> RouteResult:
        if not isinstance(message, str) or not message.strip():
            raise ValueError("message is empty")
        if len(message) > MAX_CHARS:
            raise ValueError(f"message is longer than {MAX_CHARS} characters")
        expected = self.scores(message)
        probs = tier_probs(expected, self.coef, self.theta)
        tier = pick_tier(probs, self.threshold)
        return RouteResult(
            tier=tier,
            model=self.config["tiers"][str(tier)],
            confidence=float(probs[tier - 1]),
            tier_probs=[float(p) for p in probs],
            fields={f: round(float(s), 3) for f, s in zip(FIELDS, expected)},
        )
