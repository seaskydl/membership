from abc import ABC, abstractmethod
from typing import Callable, Any, Optional, TypeVar, Awaitable

T = TypeVar("T")

class BaseCacheManager(ABC):
    """所有缓存组件必须实现的抽象基类"""
    default_ttl: int = 300

    def __init__(self, default_ttl: int = 300):
        self.default_ttl = default_ttl

    @property
    def ttl(self):
        return self.default_ttl

    @ttl.setter
    def ttl(self, default_ttl: int):
        if not isinstance(default_ttl, int):
          raise TypeError("TTL MUST BE AN INT")
        if default_ttl <= 0:
          raise ValueError("TTL CAN NOT BE NEGATIVE")

        self.default_ttl = default_ttl

    @abstractmethod
    async def get_or_set(
        self,
        key: str,
        query_fn: Callable[[], Awaitable[T]],
        ttl: Optional[int] = None
    ) -> T:
        """获取缓存或回写"""
        pass

    @abstractmethod
    async def invalidate(self, key: str):
        """清除指定缓存"""
        pass

    @abstractmethod
    async def clear(self):
        """清空缓存"""
        pass

    async def list(self):
        print("NOT IMPL YET")