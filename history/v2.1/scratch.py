import argparse
import torch
import joblib
import json
import numpy as np
from transformers import AutoTokenizer
from router8.encoder import MultiHeadEncoder
from router8.encoder_data import FIELDS
from router8.policy import pick_tier

def args_parse():
    parser = argparse.ArgumentParser(description="Message for routing")
    parser.add_argument( "--message", type=str, default=None )
    return parser.parse_args()

def main():
    args = args_parse()
    message = args.message
    
    tokenizer = AutoTokenizer.from_pretrained("bert_models/deberta-v3-small")
    model = MultiHeadEncoder("bert_models/deberta-v3-small")
    model.load_state_dict(torch.load("models/encoder/best.pt", map_location="cpu"))
    model.eval()
    
    tokens = tokenizer(message, return_tensors="pt")
    
    with torch.no_grad():
        probs = model(tokens["input_ids"], tokens["attention_mask"]).softmax(dim=-1)[0]
    
    expected = (probs*torch.arange(1, 6, dtype=torch.float32)).sum(dim=-1).numpy()
    
    tier_lr = joblib.load("models/tier_lr.joblib")
    probs_lr = tier_lr.predict_proba(np.array(expected))
    threshold = 0.4
    tier = pick_tier(probs_lr[0], threshold)
    print(tier)
    
    
    
    
    
if __name__ == "__main__":
    main()