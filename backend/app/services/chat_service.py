import asyncio
from typing import AsyncGenerator

import google.generativeai as genai
from qdrant_client import AsyncQdrantClient

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger
from backend.app.services.prompt_builder import build_rag_prompt
from backend.app.services.vector_service import VectorService

logger = get_logger(__name__)
settings = get_settings()

genai.configure(api_key=settings.GEMINI_API_KEY)


class ChatService:
    """
    RAG chat pipeline:
      query → vector search → prompt builder → Gemini → response

    supports both full (blocking) and streaming responses..
    """

    def __init__(self, qdrant: AsyncQdrantClient) -> None:
        self._vector_svc = VectorService(qdrant)
        self._model = genai.GenerativeModel(settings.GEMINI_API_MODEL)

    # retrieve helpers 

    async def _retrieve(
        self, query: str, top_k: int, namespace: str | None
    ) -> list[dict]:
        chunks = await self._vector_svc.search(query, top_k=top_k, namespace=namespace)
        logger.debug("Retrieved %d chunks for query=%r namespace=%s", len(chunks), query, namespace)
        return chunks

    # full response 

    async def chat(
        self,
        question: str,
        top_k: int = 5,
        namespace: str | None = None,
    ) -> tuple[str, list[dict]]:
        """
        returns (answer, source_chunks)        
        """
        chunks = await self._retrieve(question, top_k, namespace)
        prompt = build_rag_prompt(question, chunks)

        response = await asyncio.to_thread(
            self._model.generate_content, prompt
        )
        answer = response.text.strip()
        logger.info("Chat answer generated (%d chars)", len(answer))
        return answer, chunks

    # streaming response 

    async def chat_stream(
        self,
        question: str,
        top_k: int = 5,
        namespace: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """
        Async generator that yields answer text token-by-token..
        retrieval happens once upfront; streaming is over the LLM response only
        """
        chunks = await self._retrieve(question, top_k, namespace)
        prompt = build_rag_prompt(question, chunks)

        queue: asyncio.Queue[str | None] = asyncio.Queue()

        def _stream_to_queue() -> None:
            try:
                for chunk in self._model.generate_content(prompt, stream=True):
                    if chunk.text:
                        queue.put_nowait(chunk.text)
            finally:
                queue.put_nowait(None)  # sentinel

        # await the executor so the thread is running before we start reading
        loop = asyncio.get_running_loop()
        future = loop.run_in_executor(None, _stream_to_queue)

        while True:
            token = await queue.get()
            if token is None:
                break
            yield token

        await future  # ensure thread is fully done and any exceptions surface
