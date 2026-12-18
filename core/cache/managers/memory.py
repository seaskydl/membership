import asyncio, inspect
import time
from typing import Callable, Any, Optional, TypeVar, Awaitable
from ..base import BaseCacheManager

T = TypeVar("T")

async def call_func(func):
  """统一安全调用函数（自动区分同步与异步函数）"""
  if inspect.iscoroutinefunction(func):
      rc = await func()
  else:
      rc = func()
  return rc

class MemoryCacheManager(BaseCacheManager):
  def __init__(self, default_ttl: int = 300):
    super().__init__(default_ttl)
    self._cache: dict[str, tuple[Any, float]] = {}
    self._lock = asyncio.Lock()

  async def get_or_set(
    self,
    key: str,
    query_fn: Callable[[], Awaitable[T]],
    ttl: Optional[int] = None
  ) -> T:
    now = time.time()
    if key in self._cache:
      val, expire_at = self._cache[key]
      if now < expire_at:
        return val
      else:
        del self._cache[key]

    async with self._lock:
      if key in self._cache:
        val, expire_at = self._cache[key]
        if time.time() < expire_at:
          return val

      data = await call_func(query_fn)
      expire_seconds = ttl if ttl is not None else self.default_ttl
      self._cache[key] = (data, time.time() + expire_seconds)
      return data

  async def invalidate(self, key: str):
    self._cache.pop(key, None)

  async def clear(self):
    self._cache.clear()

  async def list(self):
    for k, v in self._cache.items():
      print(k, v)
