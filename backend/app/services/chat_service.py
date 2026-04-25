from typing import AsyncGenerator

from qdrant_client import AsyncQdrantClient

from backend.app.core.logging import get_logger
from backend.app.services.llm_service import LLMService
from backend.app.services.prompt_builder import build_rag_prompt
from backend.app.services.vector_service import VectorService

logger = get_logger(__name__)


class ChatService:
    """
    RAG chat pipeline: query → vector search → prompt → Gemini → response..
    supports both full and streaming responses
    """

    def __init__(self, qdrant: AsyncQdrantClient) -> None:
        self._vector_svc = VectorService(qdrant)
        self._llm = LLMService()

    async def _retrieve(self, query: str, top_k: int, namespace: str | None) -> list[dict]:
        chunks = await self._vector_svc.search(query, top_k=top_k, namespace=namespace)
        logger.debug("Retrieved %d chunks for query=%r", len(chunks), query)
        return chunks

    async def chat(
        self,
        question: str,
        top_k: int = 5,
        namespace: str | None = None,
    ) -> tuple[str, list[dict]]:
        """returns (answer, source_chunks)"""
        chunks = await self._retrieve(question, top_k, namespace)
        prompt = build_rag_prompt(question, chunks)
        answer = await self._llm.generate(prompt)
        logger.info("Chat answer generated (%d chars)", len(answer))
        return answer, chunks

    async def chat_stream(
        self,
        question: str,
        top_k: int = 5,
        namespace: str | None = None,
    ) -> AsyncGenerator[str, None]:
        chunks = await self._retrieve(question, top_k, namespace)
        prompt = build_rag_prompt(question, chunks)
        async for token in self._llm.generate_stream(prompt):
            yield token
