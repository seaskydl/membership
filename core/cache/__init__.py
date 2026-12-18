from config import settings
from .base import BaseCacheManager
from .managers import MemoryCacheManager, RedisCacheManager


def get_cache_manager() -> BaseCacheManager:
    # 如果生产环境开启了 Redis 配置，则使用 Redis
    if getattr(settings, "USE_REDIS", False):
        return RedisCacheManager(redis_url=settings.REDIS_URL)
    # 默认/开发阶段：使用本地内存缓存
    return MemoryCacheManager(default_ttl=settings.DEFAULT_CACHE_TTL)

# 全局调用的单例对象，类型声明为抽象基类 BaseCacheManager
cache_manager: BaseCacheManager = get_cache_manager()