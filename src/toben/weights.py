"""Where the model lives on the user's computer, and downloading it the first time.

The weights (~285 MB) are not in the pip package. On first use they are downloaded
once from the Hugging Face Hub into TOBEN_HOME (default ~/.toben/models/<revision>/)
and every route after that runs offline from that folder.
"""

import hashlib
import json
import os
from pathlib import Path

REPO_ID = os.environ.get("TOBEN_MODEL_REPO", "Davi876598/toben")
# Pin to a commit sha once the weights are uploaded, so a changed repo can't change the model.
REVISION = os.environ.get("TOBEN_MODEL_REVISION", "main")

FILES = [
    "manifest.json",
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "encoder.safetensors",
    "tier_lr.json",
]


def toben_home() -> Path:
    return Path(os.environ.get("TOBEN_HOME", Path.home() / ".toben"))


def model_dir() -> Path:
    """The folder the router loads from. TOBEN_MODEL_DIR points at a local copy instead."""
    local = os.environ.get("TOBEN_MODEL_DIR")
    if local:
        return Path(local)
    return toben_home() / "models" / REVISION


def is_downloaded(folder: Path | None = None) -> bool:
    folder = folder or model_dir()
    return all((folder / name).is_file() for name in FILES)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(folder: Path) -> None:
    """Check every file against manifest.json; raise if one is missing or changed."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["sha256"].items():
        path = folder / name
        if not path.is_file():
            raise RuntimeError(f"model file missing: {path}")
        if sha256(path) != expected:
            raise RuntimeError(f"model file is corrupt or changed: {path} (delete the folder)")


def ensure_weights(on_progress=None) -> Path:
    """Return the model folder, downloading the weights first if they aren't there yet."""
    folder = model_dir()
    if is_downloaded(folder):
        return folder
    if os.environ.get("TOBEN_MODEL_DIR"):
        raise RuntimeError(f"TOBEN_MODEL_DIR={folder} is missing model files")

    from huggingface_hub import hf_hub_download

    if on_progress:
        on_progress(f"downloading the toben model (~285 MB, once) to {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        hf_hub_download(REPO_ID, name, revision=REVISION, local_dir=folder)
    verify(folder)
    return folder
