import asyncio
import time
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class _DomainState:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    timestamps: list[float] = field(default_factory=list)


class RateLimiter:
    def __init__(self, *, default_rpm: int, overrides: dict[str, int]) -> None:
        self._default_rpm = default_rpm
        self._overrides = overrides
        self._states: dict[str, _DomainState] = defaultdict(_DomainState)

    def _get_rpm(self, domain: str) -> int:
        return self._overrides.get(domain, self._default_rpm)

    def _cleanup_old_timestamps(self, *, state: _DomainState, window_start: float) -> None:
        state.timestamps = [ts for ts in state.timestamps if ts >= window_start]

    async def acquire(self, domain: str) -> None:
        state = self._states[domain]
        rpm = self._get_rpm(domain)
        window = 60.0

        async with state.lock:
            now = time.monotonic()
            window_start = now - window
            self._cleanup_old_timestamps(state=state, window_start=window_start)

            if len(state.timestamps) >= rpm:
                oldest = state.timestamps[0]
                sleep_until = oldest + window
                wait_time = sleep_until - now
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                    now = time.monotonic()
                    window_start = now - window
                    self._cleanup_old_timestamps(state=state, window_start=window_start)

            state.timestamps.append(time.monotonic())
