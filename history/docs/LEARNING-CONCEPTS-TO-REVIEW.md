# Concepts to review later

Written by Claude (2026-12-13) at David's request. While we rush to the MVP, Claude writes some code that David would normally write himself. This is the list of concepts in that code, and in earlier code Claude wrote, that David hasn't been taught yet. We go through it after the MVP. Each line says where the concept shows up, so you can open the file and see it in use.

Tick a box once you can explain it in your own words. Add notes in the usual `(**david:** ... )` format.

## Python project skills

- [ ] **`argparse`**: reading `--options` from the command line; `type=int`, `action="store_true"`, `--help` for free. `scripts/train_encoder.py`
- [ ] **`pathlib.Path`**: `__file__`, `.resolve()`, `.parent`, joining with `/`, `.mkdir(parents=True, exist_ok=True)`. `scripts/train_encoder.py`, `router8/encoder_data.py`
- [ ] **f-strings with formats**: `{x:.3f}`, `{name:<17}`. `scripts/train_encoder.py`
- [ ] **`lambda`**: a one-line nameless function, as in `collate_fn=lambda b: collate(b, tok)`. `scripts/train_encoder.py`
- [ ] **`if __name__ == "__main__":`**: you use it, but why it works (imports run the whole file). Every script
- [ ] **`time.time()`** for timing code. `scripts/train_encoder.py`
- [ ] **`.env` files and `python-dotenv`**: keeping the API key out of the code. `scripts/pilot_label.py`, `scripts/batch_label.py`
- [ ] **JSONL files**: one JSON object per line; reading and writing them. `router8/data.py`, most scripts
- [ ] **`requirements.txt` vs what is actually installed** (it's missing anthropic, python-dotenv, pandas, huggingface_hub, pyarrow). `build/option-8/requirements.txt`
- [ ] **Editable installs** (`pip install -e .`, `router8.egg-info`): why `from router8...` works from `scripts/`. `build/option-8/pyproject.toml`

## PyTorch and training

- [ ] **`torch.manual_seed`**: making "random" repeatable. `scripts/train_encoder.py`
- [ ] **`state_dict`, `torch.save`, `load_state_dict`**: saving and loading weights. `scripts/train_encoder.py`
- [ ] **AdamW vs SGD**: what Adam's per-weight memory does, and what the "W" (weight decay) is. `scripts/train_encoder.py`
- [ ] **Learning rate choice**: why 2e-5 for fine-tuning and 1e-4 for the one-batch check; warm-up and schedules (not used yet). `scripts/train_encoder.py`
- [ ] **`model.train()` vs `model.eval()`, `torch.no_grad()`**: taught in 4d-3; worth one more pass. `router8/training.py`
- [ ] **Class imbalance**: why `investigation` (72% score 1) learned slowly; fixes such as class weights. 4f results
- [ ] **Dropout**: what it does and why it helps (no StatQuest video on it). `router8/encoder.py`
- [ ] **`nn.ModuleList`**: why a plain list of heads doesn't train. `router8/encoder.py`
- [ ] **`.to(dtype)`, float32 vs bf16**: why the CPU needs float32 to train. `router8/encoder.py`
- [ ] **Truncation and `max_length`**: what happens to messages over 256 tokens. `router8/encoder_data.py`

## Data and labelling (Stage 3, mostly written by Claude)

- [ ] **LLM-as-labeller (distillation)**: a big model labels the data, a small model learns from it. `data/FIELDS.md`, `scripts/batch_label.py`
- [ ] **Structured output (Pydantic models, JSON schema)**: forcing the API to answer in a fixed shape. `scripts/pilot_label.py`, `scripts/batch_label.py`
- [ ] **Prompt caching**: why the rubric as a cached system prompt cut the cost. `scripts/pilot_label.py`
- [ ] **The Batch API**: submit, wait, fetch; half price. `scripts/batch_label.py`
- [ ] **Near-duplicate detection**: TF-IDF on character 3-5 grams, cosine similarity ≥ 0.85. `scripts/split_new.py`
- [ ] **Union-find**: joining near-copies into groups. `scripts/split_new.py`
- [ ] **Grouped splits**: why messages from one session must all go to the same split (leakage). `scripts/split_new.py`
- [ ] **Cross-validation for picking hard examples** (lowest top probability = borderline). `scripts/pilot2_sample.py`
- [ ] **Kappa paradox**: high agreement but low kappa on a near-constant field. 3f results
- [ ] **Licences (CC-BY, ODC-BY)** and attribution. `data/SOURCES.md`
- [ ] **Parquet files and `pyarrow`**. `scripts/public_sample.py`

## The MVP (written by Claude on 2026-12-13)

- [ ] **Training the tier LR on the teacher's field scores** (not the encoder's), then running it on the encoder's scores: why this avoids cross-fitting for now. `scripts/train_tier_lr.py`
- [ ] **Expected score from probabilities**: sum of (probability × score), e.g. 0.7×1 + 0.3×2 = 1.3, instead of argmax. `router8/encoder_router.py`
- [ ] **Saving weights in 16-bit (fp16)** to halve the file (565 → 283 MB), loading back as float32. `scripts/export_app_model.py`
- [ ] **`AutoModel.from_config`**: an empty model from `config.json` only, filled by `load_state_dict`. `router8/encoder.py`
- [ ] **A class that loads once and is reused** (`EncoderRouter`), and `@dataclass` results. `router8/encoder_router.py`
- [ ] **Input validation**: refusing empty or huge messages with `ValueError`. `router8/encoder_router.py`
- [ ] **pytest fixtures, `skipif`, `parametrize`**. `tests/test_encoder_router.py`
- [ ] **Streamlit basics**: `st.text_area`, `st.button`, `st.session_state`, `st.cache_resource`, `st.columns`, `st.metric`, `st.dataframe`. `app.py`
- [ ] **Rate limiting** per visitor with timestamps in `st.session_state`. `app.py`
- [ ] **Docker**: what a `Dockerfile` is, image vs container, why the Space uses one. `scripts/make_space.py`
- [ ] **Hugging Face Spaces**: the README front matter, `app_port`, Git LFS for big files, `HfApi.upload_folder`. `scripts/make_space.py`
- [ ] **CPU-only PyTorch wheels** (`--index-url .../whl/cpu`) to keep the image small. `scripts/make_space.py`

## Stage 5 onward (after the MVP)

- [ ] **Concept bottleneck models**: message → fields → tier, and why the middle step helps explain the result.
- [ ] **Train/test contamination and cross-fitting**: why an LR mustn't learn from encoder scores on messages the encoder trained on.
