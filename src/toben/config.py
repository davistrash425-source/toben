"""User settings: which model each tier uses. File: ~/.toben/toben.toml (or TOBEN_CONFIG).

    threshold = 0.40          # optional; higher = cheaper, more under-routing

    [tiers]
    1 = "haiku"
    2 = "sonnet"
    3 = "opus"
    4 = "fable"

Values are anything `/model` accepts: an alias or a full model id.
"""

import os
import tomllib
from pathlib import Path

DEFAULT_TIERS = {"1": "haiku", "2": "sonnet", "3": "opus", "4": "fable"}


def config_path() -> Path:
    from toben.weights import toben_home

    return Path(os.environ.get("TOBEN_CONFIG", toben_home() / "toben.toml"))


def load_config(path: Path | None = None) -> dict:
    path = path or config_path()
    data = {}
    if path.is_file():
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    tiers = dict(DEFAULT_TIERS)
    tiers.update({str(k): str(v) for k, v in data.get("tiers", {}).items()})
    unknown = set(tiers) - set(DEFAULT_TIERS)
    if unknown:
        raise ValueError(f"{path}: tiers must be 1 to 4, got {sorted(unknown)}")
    config = {"tiers": tiers}
    if "threshold" in data:
        threshold = float(data["threshold"])
        if not 0.0 < threshold < 1.0:
            raise ValueError(f"{path}: threshold must be between 0 and 1")
        config["threshold"] = threshold
    return config
