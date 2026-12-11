import pytest

from app.core.errors import RateLimitError
from app.core.rate_limit import SlidingWindowLimiter


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_blocks_after_max_failures_then_recovers() -> None:
    clock = Clock()
    limiter = SlidingWindowLimiter(3, 60, clock)
    for _ in range(3):
        limiter.ensure_allowed("k")
        limiter.register_failure("k")
    with pytest.raises(RateLimitError) as info:
        limiter.ensure_allowed("k")
    assert int(info.value.headers["Retry-After"]) > 0
    clock.now += 61
    limiter.ensure_allowed("k")


def test_keys_are_independent_and_reset_clears() -> None:
    limiter = SlidingWindowLimiter(1, 60, Clock())
    limiter.register_failure("a")
    limiter.ensure_allowed("b")
    with pytest.raises(RateLimitError):
        limiter.ensure_allowed("a")
    limiter.reset("a")
    limiter.ensure_allowed("a")
