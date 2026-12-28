import uuid
from types import SimpleNamespace

from fastapi import HTTPException

from backend.api.deps import Caller, rate_limited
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


def test_rate_limiter_forgets_quiet_callers():
    now = [0.0]
    limiter = RateLimiter(2, clock=lambda: now[0])
    for caller in ("a", "b", "c"):
        limiter.allow(caller)
    now[0] = 120.0
    limiter.allow("d")
    assert set(limiter._calls) == {"d"}


def test_one_busy_visitor_does_not_block_the_others():
    limiter = RateLimiter(2)
    settings = SimpleNamespace(widget_rate_limit_per_minute=3)
    widget = Caller(SimpleNamespace(id=uuid.uuid4()), is_secret=False)

    def calls(address):
        app = SimpleNamespace(state=SimpleNamespace(limiter=limiter, settings=settings))
        request = SimpleNamespace(app=app, client=SimpleNamespace(host=address))
        try:
            rate_limited(request, widget)
        except HTTPException as error:
            return error.status_code
        return 200

    assert [calls("203.0.113.1") for _ in range(3)] == [200, 200, 429]
    assert calls("203.0.113.2") == 200
    # The ceiling for the business as a whole still holds.
    assert calls("203.0.113.3") == 429
