# Assemble the Hugging Face Space in dist/space/ (gitignored). Written by Claude at David's request.
# Needs models/app/ first (scripts/export_app_model.py). Run from build/option-8/:
#     .venv\Scripts\python.exe scripts\make_space.py
# Upload with:
#     .venv\Scripts\python.exe scripts\make_space.py --upload <hf-username>/token-manager-router

import argparse
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "dist" / "space"
ROUTER_FILES = ["__init__.py", "data.py", "encoder.py", "encoder_data.py", "encoder_router.py", "policy.py"]

README = """---
title: Token Manager Router
emoji: 🧭
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 8501
pinned: false
license: mit
---

# Token Manager: model router

Paste the first message of a coding session; the router picks the cheapest Claude tier
(Haiku, Sonnet, Opus, Fable) that can handle it, with a confidence score and the 11 rubric
field scores behind the choice.

Message -> fine-tuned DeBERTa-v3-small (11 rubric fields) -> ordinal logistic regression -> tier.

Training data credits: lmarena-ai/arena-human-preference-140k (CC-BY-4.0) and DevGPT
(Zenodo 8303722, CC-BY-4.0), plus synthetic messages.
"""

REQUIREMENTS = """streamlit==1.68.0
transformers==5.26.0
mord==0.7
scikit-learn==1.9.1
scipy==1.18.1
numpy==2.5.5
joblib==1.6.0
"""

DOCKERFILE = """FROM python:3.12-slim

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user PATH=/home/user/.local/bin:$PATH
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \\
    pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu && \\
    pip install --no-cache-dir -r requirements.txt

COPY --chown=user . .

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
"""


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "router8").mkdir(parents=True)
    for name in ROUTER_FILES:
        shutil.copy(HERE / "router8" / name, OUT / "router8" / name)
    shutil.copy(HERE / "app.py", OUT / "app.py")
    shutil.copytree(HERE / "models" / "app", OUT / "models" / "app")
    (OUT / "README.md").write_text(README, encoding="utf-8")
    (OUT / "requirements.txt").write_text(REQUIREMENTS, encoding="utf-8")
    (OUT / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
    (OUT / ".gitattributes").write_text("*.pt filter=lfs diff=lfs merge=lfs -text\n*.joblib filter=lfs diff=lfs merge=lfs -text\n", encoding="utf-8")
    for f in sorted(OUT.rglob("*")):
        if f.is_file():
            print(f"{str(f.relative_to(OUT)):<36} {f.stat().st_size / 1e6:8.1f} MB")


def upload(repo_id):
    import os
    from dotenv import load_dotenv
    from huggingface_hub import HfApi

    load_dotenv(HERE / ".env")  # HF_TOKEN=hf_... (gitignored); falls back to `hf auth login`
    api = HfApi(token=os.environ.get("HF_TOKEN"))
    api.create_repo(repo_id, repo_type="space", space_sdk="docker", exist_ok=True)
    api.upload_folder(repo_id=repo_id, repo_type="space", folder_path=str(OUT),
                      commit_message="Deploy router MVP")
    print(f"uploaded: https://huggingface.co/spaces/{repo_id}")


def main():
    parser = argparse.ArgumentParser(description="Build (and optionally upload) the HF Space")
    parser.add_argument("--upload", metavar="USER/SPACE", help="upload dist/space to this Space")
    args = parser.parse_args()
    build()
    if args.upload:
        upload(args.upload)


if __name__ == "__main__":
    main()
