from __future__ import annotations

import time
from typing import List


class CircuitBreaker:
    def __init__(self, max_swaps_per_hour: int = 3, max_swaps_per_day: int = 10) -> None:
        self.max_swaps_per_hour = max_swaps_per_hour
        self.max_swaps_per_day = max_swaps_per_day
        self._swap_events: List[float] = []

    def _prune(self, now: float) -> None:
        cutoff = now - 24 * 60 * 60
        while self._swap_events and self._swap_events[0] < cutoff:
            self._swap_events.pop(0)

    def check(self) -> None:
        now = time.time()
        self._prune(now)

        one_hour_cutoff = now - 60 * 60
        swaps_last_hour = sum(1 for t in self._swap_events if t >= one_hour_cutoff)
        if swaps_last_hour >= self.max_swaps_per_hour:
            raise Exception("swap limit exceeded (hourly)")

        swaps_last_day = len(self._swap_events)
        if swaps_last_day >= self.max_swaps_per_day:
            raise Exception("swap limit exceeded (daily)")

    def record(self) -> None:
        now = time.time()
        self._prune(now)
        self._swap_events.append(now)
