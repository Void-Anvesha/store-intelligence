import redis.asyncio as redis
from shared.config import settings

_redis = None


def get_redis_url() -> str:
    if settings.redis_url:
        return settings.redis_url
    return f"redis://{settings.redis_host}:{settings.redis_port}"


async def get_redis():
    global _redis
    if _redis is None:
        _redis = redis.from_url(get_redis_url(), encoding='utf-8', decode_responses=True)
    return _redis
