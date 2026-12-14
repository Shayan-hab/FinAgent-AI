"""Simple sliding-window rate limiter (Redis when available, memory fallback)."""

from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque
from typing import Deque

from redis.exceptions import RedisError

from app.core.config import get_settings
from app.database.redis_client import get_redis

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_buckets: dict[str, Deque[float]] = defaultdict(deque)


class RateLimitExceeded(Exception):
    def __init__(self, *, retry_after: int, limit: int, window_seconds: int):
        super().__init__("rate_limit_exceeded")
        self.retry_after = retry_after
        self.limit = limit
        self.window_seconds = window_seconds


def _memory_allow(key: str, *, limit: int, window_seconds: int) -> tuple[bool, int]:
    now = time.time()
    cutoff = now - window_seconds
    with _lock:
        bucket = _buckets[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
            return False, retry_after
        bucket.append(now)
        return True, 0


def _redis_allow(key: str, *, limit: int, window_seconds: int) -> tuple[bool, int]:
    client = get_redis()
    redis_key = f"ratelimit:{key}"
    now = time.time()
    pipe = client.pipeline()
    pipe.zremrangebyscore(redis_key, 0, now - window_seconds)
    pipe.zcard(redis_key)
    pipe.zadd(redis_key, {str(now): now})
    pipe.expire(redis_key, window_seconds + 1)
    results = pipe.execute()
    count = int(results[1] or 0)
    if count >= limit:
        # Remove the optimistic add when over limit
        client.zrem(redis_key, str(now))
        oldest = client.zrange(redis_key, 0, 0, withscores=True)
        if oldest:
            retry_after = max(1, int(oldest[0][1] + window_seconds - now) + 1)
        else:
            retry_after = window_seconds
        return False, retry_after
    return True, 0


def check_rate_limit(key: str, *, limit: int, window_seconds: int) -> None:
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    try:
        allowed, retry_after = _redis_allow(key, limit=limit, window_seconds=window_seconds)
    except (RedisError, OSError) as exc:
        logger.warning("rate_limit_redis_fallback error=%s", exc)
        allowed, retry_after = _memory_allow(key, limit=limit, window_seconds=window_seconds)
    if not allowed:
        raise RateLimitExceeded(
            retry_after=retry_after, limit=limit, window_seconds=window_seconds
        )


def reset_memory_rate_limits() -> None:
    with _lock:
        _buckets.clear()
