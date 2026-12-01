import os
import json
import time
from typing import Optional, Any, Dict

class RedisCacheService:
    """
    Production Redis service with automatic in-memory fallback.
    Provides caching, rate-limiting, background job status, and temporary session storage.
    """
    def __init__(self):
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._client = None
        self._memory_store: Dict[str, Dict[str, Any]] = {}
        self._init_redis()

    def _init_redis(self):
        try:
            import redis
            self._client = redis.Redis.from_url(self.redis_url, decode_responses=True)
            self._client.ping()
        except Exception as e:
            # Fallback to internal dictionary store if Redis is unavailable
            self._client = None

    def get(self, key: str) -> Optional[Any]:
        if self._client:
            try:
                val = self._client.get(key)
                if val is not None:
                    return json.loads(val)
            except Exception:
                pass
        # Memory fallback
        item = self._memory_store.get(key)
        if item:
            if item["expires_at"] and time.time() > item["expires_at"]:
                del self._memory_store[key]
                return None
            return item["value"]
        return None

    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = 3600) -> bool:
        serialized = json.dumps(value)
        if self._client:
            try:
                if ttl_seconds:
                    self._client.setex(key, ttl_seconds, serialized)
                else:
                    self._client.set(key, serialized)
                return True
            except Exception:
                pass

        # Memory fallback
        expires_at = time.time() + ttl_seconds if ttl_seconds else None
        self._memory_store[key] = {"value": value, "expires_at": expires_at}
        return True

    def delete(self, key: str) -> bool:
        if self._client:
            try:
                self._client.delete(key)
            except Exception:
                pass
        if key in self._memory_store:
            del self._memory_store[key]
        return True

    def check_rate_limit(self, identifier: str, max_requests: int = 30, window_seconds: int = 60) -> bool:
        """Rate limiting check: returns True if allowed, False if exceeded."""
        key = f"rate_limit:{identifier}"
        current_time = int(time.time())
        window_bucket = current_time // window_seconds
        bucket_key = f"{key}:{window_bucket}"

        if self._client:
            try:
                count = self._client.incr(bucket_key)
                if count == 1:
                    self._client.expire(bucket_key, window_seconds)
                return count <= max_requests
            except Exception:
                pass

        # Memory fallback
        item = self._memory_store.get(bucket_key, {"value": 0, "expires_at": time.time() + window_seconds})
        count = item["value"] + 1
        self._memory_store[bucket_key] = {"value": count, "expires_at": time.time() + window_seconds}
        return count <= max_requests


# Singleton instance
redis_service = RedisCacheService()
