import json
from typing import Callable, Optional, Awaitable
import redis.asyncio as aioredis
from ..base import BaseCacheManager, T

class RedisCacheManager(BaseCacheManager):
    def __init__(self, redis_url: str, default_ttl: int = 300):
        super().__init__(default_ttl)
        self.redis = aioredis.from_url(redis_url)

    async def get_or_set(
        self,
        key: str,
        query_fn: Callable[[], Awaitable[T]],
        ttl: Optional[int] = None
    ) -> T:
        # 1. 从 Redis 读取
        cached_val = await self.redis.get(key)
        if cached_val:
            return json.loads(cached_val)

        # 2. 未命中，查数据库
        data = await query_fn()

        # 3. 写入 Redis 并设置 TTL
        expire_seconds = ttl if ttl is not None else self.default_ttl
        await self.redis.set(key, json.dumps(data), ex=expire_seconds)
        return data

    async def invalidate(self, key: str):
        await self.redis.delete(key)

    async def clear(self):
        await self.redis.flushdb()