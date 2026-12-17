# Tests for the MVP router. Written by Claude at David's request.
# Skipped when models/app/ hasn't been built (run scripts/export_app_model.py first).
import pytest

from router8.encoder_router import APP_DIR, EncoderRouter, MAX_CHARS
from router8.encoder_data import FIELDS

pytestmark = pytest.mark.skipif(not (APP_DIR / "encoder_fp16.pt").exists(), reason="models/app not built")


@pytest.fixture(scope="module")
def router():
    return EncoderRouter()


def test_result_shape(router):
    r = router.route("fix the typo in the README")
    assert r.tier in (1, 2, 3, 4)
    assert 0.0 <= r.confidence <= 1.0
    assert abs(sum(r.tier_probs) - 1.0) < 1e-6
    assert list(r.fields) == FIELDS
    assert all(1.0 <= s <= 5.0 for s in r.fields.values())


def test_hard_task_gets_higher_tier_than_easy_task(router):
    easy = router.route("fix the typo in the README")
    hard = router.route(
        "Design and build a distributed job scheduler for our microservices: leader election, "
        "retries with backoff, exactly-once execution, a migration plan from the current cron setup, "
        "and a rollout strategy that doesn't break production."
    )
    assert hard.tier > easy.tier


def test_same_message_same_answer(router):
    assert router.route("add a unit test for the parser") == router.route("add a unit test for the parser")


@pytest.mark.parametrize("bad", ["", "   ", None, 42])
def test_rejects_empty_or_non_text(router, bad):
    with pytest.raises(ValueError):
        router.route(bad)


def test_rejects_huge_message(router):
    with pytest.raises(ValueError):
        router.route("a" * (MAX_CHARS + 1))
