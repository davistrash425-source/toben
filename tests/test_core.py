"""Fast tests: no model weights needed."""

import json

import numpy as np
import pytest

from toben.config import DEFAULT_TIERS, load_config
from toben.router import RouteResult, pick_tier, tier_probs
from toben.serve import handle
from toben.weights import verify


def test_tier_probs_sum_to_one_and_order():
    coef = np.full(11, 0.6)  # low row: 7.9 < 11 (tier 1); high row: 31.7 > 27 (tier 4)
    theta = np.array([11.0, 18.0, 27.0])
    low = tier_probs(np.full(11, 1.2), coef, theta)
    high = tier_probs(np.full(11, 4.8), coef, theta)
    assert low.sum() == pytest.approx(1.0)
    assert high.sum() == pytest.approx(1.0)
    assert np.argmax(low) == 0
    assert np.argmax(high) == 3


@pytest.mark.parametrize(
    "probs, tier",
    [
        ([0.9, 0.1, 0.0, 0.0], 1),
        ([0.5, 0.3, 0.2, 0.0], 2),  # P(above 1) = 0.5 > 0.40, P(above 2) = 0.2
        ([0.1, 0.2, 0.3, 0.4], 3),  # P(above 3) = 0.4 <= 0.40
        ([0.0, 0.0, 0.1, 0.9], 4),
    ],
)
def test_pick_tier(probs, tier):
    assert pick_tier(probs, 0.40) == tier


def test_config_defaults(tmp_path):
    assert load_config(tmp_path / "missing.toml") == {"tiers": DEFAULT_TIERS}


def test_config_overrides(tmp_path):
    path = tmp_path / "toben.toml"
    path.write_text('threshold = 0.3\n[tiers]\n1 = "claude-haiku-5-5"\n', encoding="utf-8")
    config = load_config(path)
    assert config["tiers"]["1"] == "claude-haiku-5-5"
    assert config["tiers"]["4"] == "fable"
    assert config["threshold"] == 0.3


def test_config_rejects_bad_tier(tmp_path):
    path = tmp_path / "toben.toml"
    path.write_text('[tiers]\n5 = "x"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(path)


class FakeRouter:
    def route(self, text):
        if not text.strip():
            raise ValueError("message is empty")
        return RouteResult(tier=2, model="sonnet", confidence=0.8, tier_probs=[0.1, 0.8, 0.1, 0.0])


def test_serve_route_and_errors():
    router = FakeRouter()
    ok = handle(router, {"id": 1, "op": "route", "text": "add a test"})
    assert ok["ok"] and ok["result"]["model"] == "sonnet" and ok["id"] == 1
    assert handle(router, {"id": 2, "op": "route", "text": "  "}) == {
        "id": 2,
        "ok": False,
        "error": "message is empty",
    }
    assert handle(router, {"id": 3, "op": "ping"})["result"] == "pong"
    assert not handle(router, {"id": 4, "op": "nope"})["ok"]


def test_verify_detects_changed_file(tmp_path):
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    good = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    verify(tmp_path, {"a.txt": good})
    (tmp_path / "a.txt").write_text("changed", encoding="utf-8")
    with pytest.raises(RuntimeError):
        verify(tmp_path, {"a.txt": good})


def test_tier_numbers_ship_in_the_package():
    from toben.router import TIER_LR

    lr = json.loads(TIER_LR.read_text(encoding="utf-8"))
    assert len(lr["coef"]) == 11 and len(lr["theta"]) == 3
