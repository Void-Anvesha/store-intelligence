import redis.asyncio as redis
from shared.config import settings

redis_client = redis.from_url(settings.redis_connection)

async def get_redis() -> redis.Redis:
    await redis_client.ping()
    return redis_client
