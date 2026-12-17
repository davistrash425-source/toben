"""Slow tests: load the real model (TOBEN_MODEL_DIR, or the downloaded copy)."""

import pytest

from toben.weights import is_downloaded

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(not is_downloaded(), reason="model not downloaded (run `toben download`)"),
]


@pytest.fixture(scope="module")
def router():
    from toben.router import Router

    return Router(config={"tiers": {"1": "haiku", "2": "sonnet", "3": "opus", "4": "fable"}})


# Same numbers as the MVP router (build/option-8 EncoderRouter) on 2026-12-17.
@pytest.mark.parametrize(
    "message, tier, confidence",
    [
        ("fix the typo in README.md", 1, 0.947),
        (
            (
                "Design and implement a multi-tenant billing system with Stripe webhooks, "
                "idempotency, retries and a migration plan for existing customers"
            ),
            4,
            0.9965,
        ),
        ("what does git stash do?", 1, 0.958),
    ],
)
def test_matches_mvp_router(router, message, tier, confidence):
    result = router.route(message)
    assert result.tier == tier
    assert result.confidence == pytest.approx(confidence, abs=0.002)
    assert len(result.fields) == 11


def test_rejects_empty(router):
    with pytest.raises(ValueError):
        router.route("   ")
