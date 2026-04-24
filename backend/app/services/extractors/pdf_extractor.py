import asyncio

from pypdf import PdfReader

from backend.app.core.logging import get_logger
from backend.app.services.extractors.base import BaseExtractor
from backend.app.services.extractors.exceptions import ExtractionError

logger = get_logger(__name__)


class PDFExtractor(BaseExtractor):
    async def extract(self, file_path: str) -> str:
        logger.info("Extracting text from PDF: %s", file_path)
        try:
            # PdfReader is sync — run in thread pool to avoid blocking the event loop
            text = await asyncio.to_thread(self._read_pdf, file_path)
        except Exception as exc:
            raise ExtractionError(f"PDF extraction failed: {exc}") from exc

        if not text.strip():
            raise ExtractionError("PDF contains no extractable text (may be scanned/image-only).")

        logger.info("PDF extraction complete: %d chars", len(text))
        return text

    @staticmethod
    def _read_pdf(file_path: str) -> str:
        reader = PdfReader(file_path)
        return "\n".join(
            page.extract_text() or "" for page in reader.pages
        )
