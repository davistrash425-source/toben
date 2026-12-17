from router8.data import load_rows, rows_in_split
import torch
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA_PATH = ROOT / "data" / "raw" / "dataset_v1.jsonl"
FIELDS = ["scope", "ambiguity", "investigation", "reasoning_depth", "planning", "context_needed", "domain_expertise", "risk", "hard_to_verify", "scale", "difficulty"]

def load_usable(split):
    rows = rows_in_split(load_rows(DATA_PATH),split)
    new_rows = []
    
    for row in rows:
        if row["standalone"] == True and row["scope"] != None:
            new_rows.append(row)
            
    return new_rows

def collate( batch, tokenizer ):
    texts = [row[0] for row in batch]
    labels = [row[1] for row in batch]
    
    encs = tokenizer( texts, padding=True, truncation=True, max_length = 256, return_tensors = "pt" )
    labels = torch.stack(labels)
    
    return encs, labels

class ScoreDataset:
    def __init__(self, rows):
        self.rows = rows
    def __len__(self):
        return len(self.rows)
    def __getitem__(self, i):
        row = self.rows[i]
        labels = [row[f] - 1 for f in FIELDS]
        return row["message"], torch.tensor(labels)