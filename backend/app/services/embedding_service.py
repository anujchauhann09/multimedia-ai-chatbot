import asyncio

import google.generativeai as genai

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# configure once at module load
genai.configure(api_key=settings.GEMINI_API_KEY)


class EmbeddingService:
    """
    reusable service for generating text embeddings via Gemini

    uses the model configured in settings.GEMINI_EMBEDDING_MODEL..
    the Gemini embedding API is synchronous, so offloaded to a thread pool
    to stay non-blocking in async contexts
    """

    def __init__(self) -> None:
        self._model = settings.GEMINI_EMBEDDING_MODEL

    async def embed(self, text: str) -> list[float]:
        """return the embedding vector for a single text string"""
        logger.debug("Embedding text (%d chars) with model=%s", len(text), self._model)
        result = await asyncio.to_thread(
            genai.embed_content,
            model=self._model,
            content=text,
        )
        return result["embedding"]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """return embeddings for a list of texts (sequential to respect rate limits)"""
        embeddings: list[list[float]] = []
        for text in texts:
            embeddings.append(await self.embed(text))
        return embeddings
