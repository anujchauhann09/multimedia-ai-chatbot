from typing import AsyncGenerator

import redis.asyncio as aioredis
from fastapi import Depends
from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import Settings, get_settings
from backend.app.db.session import AsyncSessionLocal


# Settings 
def get_config(settings: Settings = Depends(get_settings)) -> Settings:
    return settings


# PostgreSQL 
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# Redis
async def get_redis(
    settings: Settings = Depends(get_settings),
) -> AsyncGenerator[aioredis.Redis, None]:
    client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)  # property, always fresh
    try:
        yield client
    finally:
        await client.aclose()


# Qdrant 
async def get_qdrant(
    settings: Settings = Depends(get_settings),
) -> AsyncGenerator[AsyncQdrantClient, None]:
    client = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
    try:
        yield client
    finally:
        await client.close()
