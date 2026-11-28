from starlette.requests import Request

from trading_bot.security import InMemoryRateLimiter, valid_api_key


def request(headers=None):
    raw = [
        (key.lower().encode("latin-1"), value.encode("latin-1"))
        for key, value in (headers or {}).items()
    ]
    return Request({"type": "http", "headers": raw})


def test_rate_limiter_isolates_and_blocks_identities():
    limiter = InMemoryRateLimiter(limit=1, window_seconds=60, hash_key="secret")

    assert limiter.check("first").allowed is True
    assert limiter.check("second").allowed is True
    blocked = limiter.check("first")

    assert blocked.allowed is False
    assert blocked.retry_after_seconds >= 1


def test_api_key_supports_bearer_and_explicit_header():
    expected = "a" * 32

    assert valid_api_key(request({"Authorization": f"Bearer {expected}"}), expected)
    assert valid_api_key(request({"X-API-Key": expected}), expected)
    assert not valid_api_key(request({"X-API-Key": "wrong"}), expected)
    assert valid_api_key(request(), None)
