"""The encoder: DeBERTa-v3-small with one 5-way head per field (scores 1 to 5)."""

import torch
from torch import nn
from transformers import AutoConfig, AutoModel

FIELDS = [
    "scope",
    "ambiguity",
    "investigation",
    "reasoning_depth",
    "planning",
    "context_needed",
    "domain_expertise",
    "risk",
    "hard_to_verify",
    "scale",
    "difficulty",
]


class MultiHeadEncoder(nn.Module):
    def __init__(self, model_dir: str):
        super().__init__()
        # Built from config.json only: the trained weights are loaded afterwards.
        config = AutoConfig.from_pretrained(model_dir)
        self.encoder = AutoModel.from_config(config, dtype=torch.float32)
        self.dropout = nn.Dropout(0.1)
        self.heads = nn.ModuleList([nn.Linear(config.hidden_size, 5) for _ in FIELDS])

    def forward(self, input_ids, attention_mask):
        out = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        cls = self.dropout(out.last_hidden_state[:, 0])
        return torch.stack([head(cls) for head in self.heads], dim=1)  # [batch, 11, 5]
