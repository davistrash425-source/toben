"""Where the model lives on the user's computer, and downloading it the first time.

The encoder (~285 MB) is not in the pip package. On first use it is downloaded once from
the Hugging Face Hub, from one pinned commit, into TOBEN_HOME (default
~/.toben/models/<revision>/), checked against known SHA-256s, and every route after that
runs offline from that folder. The tier step's 14 numbers ship inside the package
(tier_lr.json), so nothing downloaded is ever unpickled.
"""

import hashlib
import os
from pathlib import Path

REPO_ID = os.environ.get("TOBEN_MODEL_REPO", "Davi876598/token-manager-router-model")
# One commit, so a later push to the repo can't change the model a user runs.
REVISION = os.environ.get("TOBEN_MODEL_REVISION", "42563c7c97d4006e79eef978adbcdadd5ea3fce6")

# The files the router needs, with their SHA-256 at REVISION.
SHA256 = {
    "config.json": "933c2b7a21012802b8339759c0ea3ad6e4d4a9e3e9d5484780582b659f541385",
    "tokenizer.json": "d3695f9463e53c746f18ac0595aa67a74db7b6468f717744fb6e4bedd4dca580",
    "tokenizer_config.json": "9e68fa829c3d566a23e830b44bbddabc0386d1602886a9e8277ee13cb723cfd8",
    "encoder_fp16.pt": "8a13f29bb98c7322eb8252a9bcde69cfb072e6a9031ac8f1c1f1ced48e63e62e",
}
FILES = list(SHA256)


def _pinned() -> bool:
    """True unless the user pointed toben at another repo or revision (then hashes differ)."""
    return "TOBEN_MODEL_REPO" not in os.environ and "TOBEN_MODEL_REVISION" not in os.environ


def toben_home() -> Path:
    return Path(os.environ.get("TOBEN_HOME", Path.home() / ".toben"))


def model_dir() -> Path:
    """The folder the router loads from. TOBEN_MODEL_DIR points at a local copy instead."""
    local = os.environ.get("TOBEN_MODEL_DIR")
    if local:
        return Path(local)
    return toben_home() / "models" / REVISION[:12]


def is_downloaded(folder: Path | None = None) -> bool:
    folder = folder or model_dir()
    return all((folder / name).is_file() for name in FILES)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(folder: Path, expected: dict[str, str] | None = None) -> None:
    """Check each model file against its SHA-256; raise if one is missing or changed."""
    for name, digest in (expected or SHA256).items():
        path = folder / name
        if not path.is_file():
            raise RuntimeError(f"model file missing: {path}")
        if sha256(path) != digest:
            raise RuntimeError(f"model file is corrupt or changed: {path} (delete the folder)")


def ensure_weights(on_progress=None) -> Path:
    """Return the model folder, downloading the model first if it isn't there yet."""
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
    if _pinned():
        verify(folder)
    return folder
