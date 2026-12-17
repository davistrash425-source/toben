from router8.encoder import MultiHeadEncoder
from router8.encoder_data import load_usable, collate, ScoreDataset
from router8.training import evaluate
from transformers import AutoTokenizer
from torch.utils.data import DataLoader

path = "bert_models/deberta-v3-small"

def main():
    model = MultiHeadEncoder(path)
    tok = AutoTokenizer.from_pretrained(path)
    
    dl = DataLoader( ScoreDataset(load_usable("val")), batch_size=32, shuffle=False, collate_fn=lambda b: collate(b, tok) )
    
    print(evaluate(model, dl))

if __name__=="__main__":
    main()