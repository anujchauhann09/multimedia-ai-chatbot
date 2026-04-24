import uuid
from pathlib import Path

import aiofiles
from fastapi import UploadFile

from backend.app.core.config import get_settings
from backend.app.models.file import File
from backend.app.repositories.file_repository import FileRepository
from backend.app.utils.file_validators import resolve_file_type

settings = get_settings()

# local storage root — override via UPLOAD_DIR env var if needed
UPLOAD_DIR = Path(settings.UPLOAD_DIR)


class FileService:
    def __init__(self, repo: FileRepository) -> None:
        self._repo = repo

    async def upload(self, upload: UploadFile) -> File:
        # 1. validate content type
        file_type = resolve_file_type(upload.content_type or "")

        # 2. build storage path
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        unique_name = f"{uuid.uuid4()}_{upload.filename}"
        dest = UPLOAD_DIR / unique_name

        # 3. stream file to disk
        async with aiofiles.open(dest, "wb") as out:
            while chunk := await upload.read(1024 * 256):  # 256 KB chunks
                await out.write(chunk)

        # 4. persist metadata
        return await self._repo.create(
            filename=upload.filename or unique_name,
            file_type=file_type,
            storage_path=str(dest),
        )
