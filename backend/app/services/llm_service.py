import asyncio
from typing import AsyncGenerator

import google.generativeai as genai

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

genai.configure(api_key=settings.GEMINI_API_KEY)


class LLMService:
    """
    reusable Gemini LLM wrapper..
    handles both full and streaming generation..
    """

    def __init__(self) -> None:
        self._model = genai.GenerativeModel(settings.GEMINI_API_MODEL)

    async def generate(self, prompt: str) -> str:
        response = await asyncio.to_thread(self._model.generate_content, prompt)
        return response.text.strip()

    async def generate_stream(self, prompt: str) -> AsyncGenerator[str, None]:
        queue: asyncio.Queue[str | None] = asyncio.Queue()

        def _run() -> None:
            try:
                for chunk in self._model.generate_content(prompt, stream=True):
                    if chunk.text:
                        queue.put_nowait(chunk.text)
            finally:
                queue.put_nowait(None)

        loop = asyncio.get_running_loop()
        future = loop.run_in_executor(None, _run)

        while True:
            token = await queue.get()
            if token is None:
                break
            yield token

        await future
