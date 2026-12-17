import torch
from torch import nn
from transformers import AutoTokenizer
from torch.utils.data import DataLoader
from router8.encoder import MultiHeadEncoder
from router8.encoder_data import collate, ScoreDataset, load_usable
    

path = "bert_models/deberta-v3-small"
lossf = nn.CrossEntropyLoss()

tok = AutoTokenizer.from_pretrained(path)
model = MultiHeadEncoder(path)

ds = ScoreDataset(load_usable("train"))
dl = DataLoader(ds, batch_size=8, shuffle=True, collate_fn=lambda b: collate(b, tok))
enc, y = next(iter(dl))

opt = torch.optim.AdamW( model.parameters(), lr=1e-4 )
for step in range(10):
    logits = model(enc["input_ids"], enc["attention_mask"])
    flat_logits = logits.reshape(-1, 5)
    flat_y = y.reshape(-1)
    loss = lossf(flat_logits, flat_y)
    opt.zero_grad()
    loss.backward()
    opt.step()
    print( step+1, loss.item() )