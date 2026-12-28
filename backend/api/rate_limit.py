"""A sliding one-minute window per caller, kept in memory (one backend instance)."""

import time
from collections import defaultdict, deque
from collections.abc import Callable


class RateLimiter:
    def __init__(self, per_minute: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.per_minute = per_minute
        self.clock = clock
        self._calls: dict[str, deque[float]] = defaultdict(deque)
        self._swept = clock()

    def allow(self, caller: str, per_minute: int | None = None) -> bool:
        now = self.clock()
        if now - self._swept >= 60:  # forget callers not heard from, or the list grows for ever
            self._swept = now
            for quiet in [key for key, seen in self._calls.items() if seen[-1] <= now - 60]:
                del self._calls[quiet]
        calls = self._calls[caller]
        while calls and calls[0] <= now - 60:
            calls.popleft()
        if len(calls) >= (per_minute or self.per_minute):
            return False
        calls.append(now)
        return True
