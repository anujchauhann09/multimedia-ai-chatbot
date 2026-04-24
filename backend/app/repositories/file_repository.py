import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.file import File, FileType


class FileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        filename: str,
        file_type: FileType,
        storage_path: str,
    ) -> File:
        file = File(filename=filename, file_type=file_type, storage_path=storage_path)
        self._session.add(file)
        await self._session.flush()  # get DB-generated id/created_at without committing
        await self._session.refresh(file)
        return file

    async def get_by_id(self, file_id: uuid.UUID) -> File | None:
        result = await self._session.execute(select(File).where(File.id == file_id))
        return result.scalar_one_or_none()

    async def list_all(self) -> list[File]:
        result = await self._session.execute(select(File).order_by(File.created_at.desc()))
        return list(result.scalars().all())
