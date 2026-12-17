import torch
from torch import nn
from transformers import AutoConfig, AutoModel
from router8.encoder_data import FIELDS

class MultiHeadEncoder(nn.Module):
    def __init__(self, model_name, pretrained=True):
        super().__init__()
        if pretrained:
            self.encoder = AutoModel.from_pretrained(model_name, dtype=torch.float32)
        else:
            # Added by Claude for the app: build an empty DeBERTa from config.json only;
            # the trained weights come from best.pt, so the 565 MB backbone file isn't needed.
            config = AutoConfig.from_pretrained(model_name)
            self.encoder = AutoModel.from_config(config, dtype=torch.float32)
        self.dropout = nn.Dropout(0.1)
        self.heads = nn.ModuleList([nn.Linear(768, 5) for _ in FIELDS])
        
    def forward(self, input_ids, attention_mask):
        out = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        cls = out.last_hidden_state[:, 0]
        cls = self.dropout(cls)
        return torch.stack([head(cls) for head in self.heads], dim=1)