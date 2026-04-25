import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.document import Document, ExtractionStatus


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, file_id: uuid.UUID) -> Document:
        doc = Document(file_id=file_id, status=ExtractionStatus.pending)
        self._session.add(doc)
        await self._session.flush()
        await self._session.refresh(doc)
        return doc

    async def get_by_file_id(self, file_id: uuid.UUID) -> Document | None:
        result = await self._session.execute(
            select(Document).where(Document.file_id == file_id)
        )
        return result.scalar_one_or_none()

    async def update_status(
        self,
        doc: Document,
        status: ExtractionStatus,
        content: str | None = None,
        error: str | None = None,
    ) -> Document:
        doc.status = status
        if content is not None:
            doc.content = content
        if error is not None:
            doc.error = error
        await self._session.flush()
        await self._session.refresh(doc)
        return doc

    async def update_summary(self, doc: Document, summary: str) -> Document:
        doc.summary = summary
        await self._session.flush()
        await self._session.refresh(doc)
        return doc
