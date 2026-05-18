"""
Redis Store — namespaced key wrapper with session persistence
Phase: 0 — Uses fakeredis for Windows-native zero-install development.
           Set USE_FAKEREDIS=false env var to connect to real Redis.
"""

import json
import logging
from typing import Any

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

# Try importing real redis; fallback to fakeredis for development
try:
    import redis.asyncio as redis
except Exception:  # pragma: no cover
    redis = None  # type: ignore


class RedisStore:
    """Async Redis client with agent: namespace enforcement.

    Phase 0: Defaults to fakeredis (in-memory) so no external Redis
    server or Docker is needed on Windows. Set USE_FAKEREDIS=false
    to use a real Redis instance.
    """

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._client: Any | None = None

    async def connect(self) -> None:
        """Initialize Redis (or fakeredis) connection."""
        if self.settings.USE_FAKEREDIS:
            try:
                from fakeredis.aioredis import FakeRedis
                self._client = FakeRedis()
                logger.info("RedisStore using fakeredis (in-memory, Windows-native)")
            except Exception as exc:
                logger.error("Failed to create fakeredis: %s", exc)
                raise
        else:
            if redis is None:
                raise RuntimeError("redis package not installed")
            self._client = redis.from_url(
                self.settings.redis_url,
                decode_responses=True,
            )
            logger.info(
                "RedisStore connected to %s",
                self.settings.redis_url.replace(self.settings.REDIS_PASSWORD or "", "***")
                if self.settings.REDIS_PASSWORD else self.settings.redis_url,
            )

    async def disconnect(self) -> None:
        """Close connection."""
        if self._client:
            await self._client.close()
            self._client = None

    def _ns_key(self, key: str) -> str:
        """Prefix key with agent: namespace."""
        return f"{self.settings.REDIS_NAMESPACE}:{key}"

    async def ping(self) -> bool:
        """Health check."""
        if not self._client:
            return False
        try:
            return await self._client.ping()
        except Exception as exc:
            logger.warning("Redis ping failed: %s", exc)
            return False

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Set a string value."""
        if not self._client:
            raise RuntimeError("Redis not connected")
        ns_key = self._ns_key(key)
        serialized = json.dumps(value) if not isinstance(value, (str, bytes)) else value
        await self._client.set(ns_key, serialized, ex=ttl)

    async def get(self, key: str) -> Any | None:
        """Get a string value."""
        if not self._client:
            raise RuntimeError("Redis not connected")
        ns_key = self._ns_key(key)
        raw = await self._client.get(ns_key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return raw

    async def hset(self, key: str, mapping: dict) -> None:
        """Set hash fields."""
        if not self._client:
            raise RuntimeError("Redis not connected")
        ns_key = self._ns_key(key)
        await self._client.hset(ns_key, mapping={k: json.dumps(v) for k, v in mapping.items()})

    async def hgetall(self, key: str) -> dict:
        """Get all hash fields."""
        if not self._client:
            raise RuntimeError("Redis not connected")
        ns_key = self._ns_key(key)
        raw = await self._client.hgetall(ns_key)
        result = {}
        for k, v in raw.items():
            try:
                result[k] = json.loads(v)
            except (json.JSONDecodeError, TypeError):
                result[k] = v
        return result


# Singleton instance for dependency injection
_redis_store: RedisStore | None = None


async def get_redis_store() -> RedisStore:
    global _redis_store
    if _redis_store is None:
        _redis_store = RedisStore()
        await _redis_store.connect()
    return _redis_store
