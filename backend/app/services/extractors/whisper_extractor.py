import httpx

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger
from backend.app.services.extractors.base import BaseExtractor
from backend.app.services.extractors.exceptions import ExtractionError

logger = get_logger(__name__)
settings = get_settings()


class WhisperExtractor(BaseExtractor):
    """
    sends audio/video file to the faster-whisper HTTP server for transcription
    compatible with: https://github.com/fedirz/faster-whisper-server
    """

    def __init__(self) -> None:
        self._base_url = f"http://{settings.WHISPER_HOST}:{settings.WHISPER_PORT}"

    async def extract(self, file_path: str) -> str:
        logger.info("Transcribing via Whisper: %s", file_path)
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                with open(file_path, "rb") as f:
                    response = await client.post(
                        f"{self._base_url}/v1/audio/transcriptions",
                        files={"file": (file_path, f)},
                        data={"model": "base", "response_format": "text"},
                    )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ExtractionError(
                f"Whisper returned {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except Exception as exc:
            raise ExtractionError(f"Whisper transcription failed: {exc}") from exc

        text = response.text.strip()
        if not text:
            raise ExtractionError("Whisper returned empty transcription.")

        logger.info("Transcription complete: %d chars", len(text))
        return text
