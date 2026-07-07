"""Redis 客户端"""
import redis.asyncio as aioredis
from typing import Optional
from app.core.config import settings

redis_client: Optional[aioredis.Redis] = None


async def init_redis() -> aioredis.Redis:
    """初始化 Redis 连接"""
    global redis_client
    redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    await redis_client.ping()
    return redis_client


async def close_redis() -> None:
    """关闭 Redis 连接"""
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None


async def get_redis() -> aioredis.Redis:
    """获取 Redis 客户端（依赖注入）"""
    if redis_client is None:
        await init_redis()
    return redis_client


async def add_token_to_blacklist(token: str, expire_seconds: int) -> None:
    """将 token 加入黑名单"""
    r = await get_redis()
    await r.setex(f"blacklist:token:{token}", expire_seconds, "1")


async def is_token_blacklisted(token: str) -> bool:
    """检查 token 是否在黑名单中"""
    r = await get_redis()
    return await r.exists(f"blacklist:token:{token}") > 0
