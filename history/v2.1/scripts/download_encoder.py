"""Download the DeBERTa-v3-small tokenizer and backbone into bert_models/.

Run from build/option-8:  .venv\\Scripts\\python.exe scripts\\download_encoder.py
"""
from pathlib import Path

import torch
from transformers import AutoModel, AutoTokenizer

NAME = "microsoft/deberta-v3-small"
FOLDER = Path(__file__).resolve().parents[1] / "bert_models" / "deberta-v3-small"

AutoTokenizer.from_pretrained(NAME).save_pretrained(FOLDER)
# float32: the saved weights are 16-bit, which cannot be trained on CPU
AutoModel.from_pretrained(NAME, dtype=torch.float32).save_pretrained(FOLDER)

# Load back from disk only, to prove the folder is complete
tokenizer = AutoTokenizer.from_pretrained(FOLDER, local_files_only=True)
model = AutoModel.from_pretrained(FOLDER, local_files_only=True, dtype=torch.float32)
model.eval()

enc = tokenizer("hello i want to eat pancakes", return_tensors="pt")
with torch.no_grad():
    out = model(**enc)

print("saved to:", FOLDER)
print("tokens:", tokenizer.convert_ids_to_tokens(enc["input_ids"][0]))
print("output shape:", list(out.last_hidden_state.shape))
