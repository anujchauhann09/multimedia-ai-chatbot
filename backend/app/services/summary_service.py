import uuid

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.logging import get_logger
from backend.app.repositories.document_repository import DocumentRepository
from backend.app.services.llm_service import LLMService
from backend.app.services.prompt_builder import build_summary_prompt

logger = get_logger(__name__)

CACHE_TTL = 60 * 60 * 24  # 24 hours
_CACHE_PREFIX = "summary:"


class SummaryService:
    """
    summarization pipeline:
      1. check Redis cache
      2. check DB (already summarized)
      3. generate via LLM
      4. persist to DB + cache
    """

    def __init__(self, session: AsyncSession, redis: aioredis.Redis) -> None:
        self._doc_repo = DocumentRepository(session)
        self._llm = LLMService()
        self._redis = redis

    async def get_or_create(self, file_id: uuid.UUID) -> str:
        cache_key = f"{_CACHE_PREFIX}{file_id}"

        # 1. redis cache hit
        cached = await self._redis.get(cache_key)
        if cached:
            logger.info("Summary cache hit for file_id=%s", file_id)
            return cached

        # 2. fetch document
        doc = await self._doc_repo.get_by_file_id(file_id)
        if not doc:
            raise ValueError(f"No document found for file_id={file_id}")
        if not doc.content:
            raise ValueError(f"Document content not yet extracted for file_id={file_id}")

        # 3. db hit — summary already generated
        if doc.summary:
            logger.info("Summary DB hit for file_id=%s", file_id)
            await self._redis.setex(cache_key, CACHE_TTL, doc.summary)
            return doc.summary

        # 4. generate via LLM
        logger.info("Generating summary for file_id=%s", file_id)
        prompt = build_summary_prompt(doc.content)
        summary = await self._llm.generate(prompt)

        # 5. persist to DB
        await self._doc_repo.update_summary(doc, summary)

        # 6. cache it
        await self._redis.setex(cache_key, CACHE_TTL, summary)
        logger.info("Summary generated and cached for file_id=%s (%d chars)", file_id, len(summary))

        return summary
