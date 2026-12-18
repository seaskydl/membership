from abc import ABC, abstractmethod
from datetime import datetime, timezone
import time


# ==================== 1. 抽象基类（接口定义） ====================
class BaseTokenBlacklist(ABC):

    @abstractmethod
    async def add(self, jti: str, exp_timestamp: int) -> None:
        """将 jti 加入黑名单，指定绝对过期时间戳（秒）"""
        pass

    @abstractmethod
    async def exists(self, jti: str) -> bool:
        """检查 jti 是否存在于黑名单中"""
        pass


# ==================== 2. 本地内存实现 (基于 dict，自动清理) ====================
class LocalMemoryBlacklist(BaseTokenBlacklist):

    def __init__(self):
        # 存储格式: { jti: exp_timestamp }
        self._store: dict[str, int] = {}

    def _cleanup_expired(self):
        """顺手清理已过期的 key，防止字典无限膨胀"""
        now = int(datetime.now(timezone.utc).timestamp())
        expired_keys = [
            k for k, exp in self._store.items() if exp <= now
        ]
        for k in expired_keys:
            del self._store[k]

    async def add(self, jti: str, exp_timestamp: int) -> None:
        self._cleanup_expired()
        self._store[jti] = exp_timestamp

    async def exists(self, jti: str) -> bool:
        if jti is None:
            return False

        now = int(datetime.now(timezone.utc).timestamp())
        exp = self._store.get(jti)

        if exp is None:
            return False

        # 如果已过期，视为不存在，并顺手清理
        if exp <= now:
            del self._store[jti]
            return False

        return True


# ==================== 3. 未来扩展：Redis 实现 ====================
class RedisBlacklist(BaseTokenBlacklist):

    def __init__(self, redis_client):
        self.redis = redis_client

    async def add(self, jti: str, exp_timestamp: int) -> None:
        now = int(datetime.now(timezone.utc).timestamp())
        ttl = exp_timestamp - now
        if ttl > 0:
            # 使用 setex 设置 TTL，到期 Redis 自动丢弃
            await self.redis.setex(f"blacklist:{jti}", ttl, "1")

    async def exists(self, jti: str) -> bool:
        return await self.redis.exists(f"blacklist:{jti}") == 1