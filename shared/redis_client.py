"""
Redis client and utilities for the Urban Civic Issue Prioritization System.
"""

import json
from typing import Any, Dict, List, Optional, Union

import redis.asyncio as aioredis
from redis import Redis

from .config import get_settings

settings = get_settings()


class RedisClient:
    """Redis client wrapper with common operations."""

    def __init__(self):
        self.sync_client: Optional[Redis] = None
        self.async_client: Optional[aioredis.Redis] = None

    def get_sync_client(self) -> Redis:
        """Get synchronous Redis client."""
        if self.sync_client is None:
            self.sync_client = Redis.from_url(
                settings.redis.url,
                max_connections=settings.redis.max_connections,
                socket_timeout=settings.redis.socket_timeout,
                socket_connect_timeout=settings.redis.socket_connect_timeout,
                retry_on_timeout=settings.redis.retry_on_timeout,
                decode_responses=True,
            )
        return self.sync_client

    async def get_async_client(self) -> aioredis.Redis:
        """Get asynchronous Redis client."""
        if self.async_client is None:
            self.async_client = aioredis.from_url(
                settings.redis.url,
                max_connections=settings.redis.max_connections,
                socket_timeout=settings.redis.socket_timeout,
                socket_connect_timeout=settings.redis.socket_connect_timeout,
                retry_on_timeout=settings.redis.retry_on_timeout,
                decode_responses=True,
            )
        return self.async_client

    async def close_async_client(self):
        """Close asynchronous Redis client."""
        if self.async_client:
            await self.async_client.close()
            self.async_client = None

    def close_sync_client(self):
        """Close synchronous Redis client."""
        if self.sync_client:
            self.sync_client.close()
            self.sync_client = None

    # Common Redis operations
    async def set_async(
        self, key: str, value: Union[str, Dict[str, Any]], expire: Optional[int] = None
    ) -> bool:
        """Set a key-value pair asynchronously."""
        client = await self.get_async_client()
        if isinstance(value, dict):
            value = json.dumps(value)
        return await client.set(key, value, ex=expire)

    def set_sync(
        self, key: str, value: Union[str, Dict[str, Any]], expire: Optional[int] = None
    ) -> bool:
        """Set a key-value pair synchronously."""
        client = self.get_sync_client()
        if isinstance(value, dict):
            value = json.dumps(value)
        return client.set(key, value, ex=expire)

    async def get_async(self, key: str) -> Optional[str]:
        """Get a value by key asynchronously."""
        client = await self.get_async_client()
        return await client.get(key)

    def get_sync(self, key: str) -> Optional[str]:
        """Get a value by key synchronously."""
        client = self.get_sync_client()
        return client.get(key)

    async def get_json_async(self, key: str) -> Optional[Dict[str, Any]]:
        """Get a JSON value by key asynchronously."""
        value = await self.get_async(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return None
        return None

    def get_json_sync(self, key: str) -> Optional[Dict[str, Any]]:
        """Get a JSON value by key synchronously."""
        value = self.get_sync(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return None
        return None

    async def delete_async(self, key: str) -> bool:
        """Delete a key asynchronously."""
        client = await self.get_async_client()
        return bool(await client.delete(key))

    def delete_sync(self, key: str) -> bool:
        """Delete a key synchronously."""
        client = self.get_sync_client()
        return bool(client.delete(key))

    async def exists_async(self, key: str) -> bool:
        """Check if a key exists asynchronously."""
        client = await self.get_async_client()
        return bool(await client.exists(key))

    def exists_sync(self, key: str) -> bool:
        """Check if a key exists synchronously."""
        client = self.get_sync_client()
        return bool(client.exists(key))

    async def expire_async(self, key: str, seconds: int) -> bool:
        """Set expiration for a key asynchronously."""
        client = await self.get_async_client()
        return await client.expire(key, seconds)

    def expire_sync(self, key: str, seconds: int) -> bool:
        """Set expiration for a key synchronously."""
        client = self.get_sync_client()
        return client.expire(key, seconds)

    async def keys_async(self, pattern: str = "*") -> List[str]:
        """Get keys matching pattern asynchronously."""
        client = await self.get_async_client()
        return await client.keys(pattern)

    def keys_sync(self, pattern: str = "*") -> List[str]:
        """Get keys matching pattern synchronously."""
        client = self.get_sync_client()
        return client.keys(pattern)

    # Health check
    async def ping_async(self) -> bool:
        """Ping Redis server asynchronously."""
        try:
            client = await self.get_async_client()
            response = await client.ping()
            return response == "PONG"
        except Exception:
            return False

    def ping_sync(self) -> bool:
        """Ping Redis server synchronously."""
        try:
            client = self.get_sync_client()
            response = client.ping()
            return response
        except Exception:
            return False

    # Cache utilities
    async def cache_set_async(
        self,
        key: str,
        value: Any,
        expire: int = 3600,
        namespace: str = "ucips",
    ) -> bool:
        """Set a cached value with namespace."""
        cache_key = f"{namespace}:{key}"
        return await self.set_async(cache_key, value, expire)

    def cache_set_sync(
        self,
        key: str,
        value: Any,
        expire: int = 3600,
        namespace: str = "ucips",
    ) -> bool:
        """Set a cached value with namespace."""
        cache_key = f"{namespace}:{key}"
        return self.set_sync(cache_key, value, expire)

    async def cache_get_async(
        self, key: str, namespace: str = "ucips"
    ) -> Optional[Any]:
        """Get a cached value with namespace."""
        cache_key = f"{namespace}:{key}"
        return await self.get_json_async(cache_key)

    def cache_get_sync(self, key: str, namespace: str = "ucips") -> Optional[Any]:
        """Get a cached value with namespace."""
        cache_key = f"{namespace}:{key}"
        return self.get_json_sync(cache_key)

    async def cache_delete_async(self, key: str, namespace: str = "ucips") -> bool:
        """Delete a cached value with namespace."""
        cache_key = f"{namespace}:{key}"
        return await self.delete_async(cache_key)

    def cache_delete_sync(self, key: str, namespace: str = "ucips") -> bool:
        """Delete a cached value with namespace."""
        cache_key = f"{namespace}:{key}"
        return self.delete_sync(cache_key)


# Global Redis client instance
redis_client = RedisClient()


def get_redis_client() -> RedisClient:
    """Get Redis client instance."""
    return redis_client