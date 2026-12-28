from backend.api.rate_limit import RateLimiter
from backend.tenants.security import (
    hash_api_key,
    hash_password,
    new_api_key,
    new_widget_key,
    verify_password,
)


def test_keys_are_random_and_prefixed():
    assert new_api_key().startswith("sk_") and new_widget_key().startswith("pk_")
    assert new_api_key() != new_api_key()
    assert len(hash_api_key("sk_x")) == 64


def test_password_hash_verifies_only_the_right_password():
    stored = hash_password("correct horse battery")
    assert "correct horse" not in stored
    assert verify_password(stored, "correct horse battery")
    assert not verify_password(stored, "wrong")
    assert not verify_password("not-a-hash", "wrong")


def test_rate_limiter_blocks_then_recovers():
    now = [0.0]
    limiter = RateLimiter(2, clock=lambda: now[0])
    assert [limiter.allow("a"), limiter.allow("a"), limiter.allow("a")] == [True, True, False]
    assert limiter.allow("b")
    now[0] = 61.0
    assert limiter.allow("a")
