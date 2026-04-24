import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.logging import get_logger
from backend.app.db.session import AsyncSessionLocal
from backend.app.models.document import ExtractionStatus
from backend.app.models.file import FileType
from backend.app.repositories.document_repository import DocumentRepository
from backend.app.repositories.file_repository import FileRepository
from backend.app.services.extractors.exceptions import ExtractionError
from backend.app.services.extractors.factory import get_extractor

logger = get_logger(__name__)


class ExtractionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def trigger(self, file_id: uuid.UUID) -> None:
        """Create a pending document record — call this inside the upload request."""
        doc_repo = DocumentRepository(self._session)
        await doc_repo.create(file_id=file_id)
        logger.info("Extraction queued for file_id=%s", file_id)

    # background task (runs outside the request session) 

    @staticmethod
    async def run(file_id: uuid.UUID, namespace: str = "default") -> None:
        """
        standalone coroutine designed to run as a FastAPI BackgroundTask
        opens its own DB session so it's fully decoupled from the request lifecycle
        on successful extraction, triggers vector indexing automatically
        """
        # import here to avoid circular imports
        from backend.app.services.vector_service import VectorService

        logger.info("Background extraction started for file_id=%s", file_id)

        async with AsyncSessionLocal() as session:
            file_repo = FileRepository(session)
            doc_repo = DocumentRepository(session)

            file = await file_repo.get_by_id(file_id)
            if not file:
                logger.error("Extraction aborted — file not found: %s", file_id)
                return

            doc = await doc_repo.get_by_file_id(file_id)
            if not doc:
                logger.error("Extraction aborted — document record missing for file_id=%s", file_id)
                return

            await doc_repo.update_status(doc, ExtractionStatus.processing)
            await session.commit()

            try:
                extractor = get_extractor(FileType(file.file_type))
                content = await extractor.extract(file.storage_path)
                await doc_repo.update_status(doc, ExtractionStatus.completed, content=content)
                await session.commit()
                logger.info("Extraction completed for file_id=%s (%d chars)", file_id, len(content))

            except ExtractionError as exc:
                await doc_repo.update_status(doc, ExtractionStatus.failed, error=str(exc))
                await session.commit()
                logger.error("Extraction failed for file_id=%s: %s", file_id, exc)
                return

            except Exception as exc:
                await doc_repo.update_status(doc, ExtractionStatus.failed, error=f"Unexpected error: {exc}")
                await session.commit()
                logger.exception("Unexpected extraction error for file_id=%s", file_id)
                return

        # extraction succeeded — kick off vector indexing (creates its own Qdrant client)
        await VectorService.run(file_id, namespace)
