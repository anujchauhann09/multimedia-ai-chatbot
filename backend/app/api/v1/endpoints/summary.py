import uuid

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_db, get_redis
from backend.app.schemas.summary import SummaryResponse
from backend.app.services.summary_service import SummaryService, _CACHE_PREFIX

router = APIRouter(prefix="/summary", tags=["summary"])


def _get_summary_service(
    session: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> SummaryService:
    return SummaryService(session, redis)


@router.get("/{file_id}", response_model=SummaryResponse)
async def get_summary(
    file_id: uuid.UUID,
    redis: aioredis.Redis = Depends(get_redis),
    summary_svc: SummaryService = Depends(_get_summary_service),
) -> SummaryResponse:
    """
    get or generate a summary for a file..
    - returns cached summary instantly if available (Redis → DB)
    - generates via Gemini on first request, then caches for 24h
    """
    # check cache before hitting the service 
    cache_key = f"{_CACHE_PREFIX}{file_id}"
    cached = await redis.get(cache_key)

    try:
        summary = await summary_svc.get_or_create(file_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Summary generation failed: {exc}",
        )

    return SummaryResponse(file_id=file_id, summary=summary, cached=bool(cached))
