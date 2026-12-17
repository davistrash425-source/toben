import torch
from router8.encoder_data import FIELDS
from router8.metrics import weighted_kappa

def evaluate( model, dl ):
    model.eval()
    preds = []
    labels = []
    with torch.no_grad():
        for enc, y in dl:
            preds.append(model(enc["input_ids"], enc["attention_mask"]).argmax(dim=-1))
            labels.append(y)
    
    preds = torch.cat(preds)
    labels = torch.cat(labels)
      
    kappas = {}
    
    for i, field in enumerate(FIELDS):
        kappas[field] = weighted_kappa( (labels[:, i] + 1).tolist(), (preds[:, i] + 1).tolist() )
    
    return kappas


# train_one_epoch: written by Claude at David's request (4d-4).
def train_one_epoch(model, dl, opt, lossf):
    model.train()  # dropout back on: evaluate() turns it off
    total = 0
    for enc, y in dl:
        logits = model(enc["input_ids"], enc["attention_mask"])
        flat_logits = logits.reshape(-1, 5)
        flat_y = y.reshape(-1)
        loss = lossf(flat_logits, flat_y)
        opt.zero_grad()
        loss.backward()
        opt.step()
        total += loss.item()
    return total / len(dl)
