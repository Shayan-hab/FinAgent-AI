"""Redis connection helpers (feature store / cache)."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

_redis: Redis | None = None


def get_redis() -> Redis:
    global _redis
    if _redis is None:
        settings = get_settings()
        _redis = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis


def set_redis_client(client: Redis | None) -> None:
    """Override Redis client (tests) or reset with None."""
    global _redis
    _redis = client


def ping_redis() -> bool:
    try:
        return bool(get_redis().ping())
    except RedisError as exc:
        logger.warning("redis_ping_failed", extra={"error": str(exc)})
        return False
