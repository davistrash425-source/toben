# Data sources

**Claude:** Step 3.0c adds about 1,000 first messages from two public datasets. They live only in the gitignored `data/raw/` (in `public/sample.jsonl` and `labels_v1.jsonl`), but both licences ask for credit, so it is given here and should be copied into the project README when the router ships.\

**Claude:** **LMArena, Arena Human Preference 140k** (`lmarena-ai/arena-human-preference-140k` on Hugging Face). User prompts are licensed under CC-BY-4.0; we use only the first user prompt, never the model answers. https://huggingface.co/datasets/lmarena-ai/arena-human-preference-140k \

**Claude:** **DevGPT: Studying Developer-ChatGPT Conversations** by Xiao, Treude, Hata and Matsumoto (MSR 2024 Mining Challenge), Zenodo record 8303722, licensed under CC-BY-4.0; we use only the first prompt of each shared conversation. https://zenodo.org/records/8303722 \

**Claude:** Changes made to both: filtered to English coding requests of 4 to 300 words, de-duplicated, randomly sampled (500 each), and labelled by Claude Opus 5.5 with `FIELDS.md` and `RUBRIC.md` (see `scripts/public_sample.py` and `scripts/batch_label.py`).\
