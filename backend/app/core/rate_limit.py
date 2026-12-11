"""In-process sliding-window limiter used to slow down password guessing.

State is per process. A deployment with several workers needs a shared store (for example
Redis); this limitation is documented in docs/AUTHENTICATION_AND_SECURITY.md.
"""
import time
from collections import defaultdict, deque
from collections.abc import Callable

from app.config import settings
from app.core.errors import RateLimitError


class SlidingWindowLimiter:
    def __init__(self, max_attempts: int, window_seconds: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._clock = clock
        self._failures: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str) -> deque[float]:
        events = self._failures[key]
        cutoff = self._clock() - self.window_seconds
        while events and events[0] <= cutoff:
            events.popleft()
        return events

    def ensure_allowed(self, key: str) -> None:
        events = self._prune(key)
        if len(events) >= self.max_attempts:
            retry_after = max(1, int(events[0] + self.window_seconds - self._clock()))
            raise RateLimitError(
                "Too many failed sign-in attempts. Try again later.",
                headers={"Retry-After": str(retry_after)},
            )

    def register_failure(self, key: str) -> None:
        self._prune(key).append(self._clock())

    def reset(self, key: str | None = None) -> None:
        if key is None:
            self._failures.clear()
        else:
            self._failures.pop(key, None)


login_limiter = SlidingWindowLimiter(settings.login_max_attempts, settings.login_window_seconds)
