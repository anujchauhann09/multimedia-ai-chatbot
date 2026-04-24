import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import UploadFile

from backend.app.models.file import File, FileType
from backend.app.repositories.file_repository import FileRepository
from backend.app.services.file_service import FileService


def _make_upload(content_type: str, filename: str = "test.pdf") -> UploadFile:
    upload = MagicMock(spec=UploadFile)
    upload.content_type = content_type
    upload.filename = filename
    # simulate two chunks then EOF
    upload.read = AsyncMock(side_effect=[b"fake content", b""])
    return upload


@pytest.fixture
def mock_repo() -> FileRepository:
    repo = AsyncMock(spec=FileRepository)
    repo.create.return_value = File(
        id=uuid.uuid4(),
        filename="test.pdf",
        file_type=FileType.pdf,
        storage_path="uploads/test.pdf",
    )
    return repo


@pytest.mark.asyncio
async def test_upload_pdf_success(mock_repo: FileRepository) -> None:
    service = FileService(mock_repo)
    upload = _make_upload("application/pdf", "test.pdf")

    with patch("backend.app.services.file_service.aiofiles.open", new_callable=MagicMock) as mock_open:
        mock_file = AsyncMock()
        mock_open.return_value.__aenter__ = AsyncMock(return_value=mock_file)
        mock_open.return_value.__aexit__ = AsyncMock(return_value=False)

        result = await service.upload(upload)

    mock_repo.create.assert_awaited_once()
    assert result.file_type == FileType.pdf


@pytest.mark.asyncio
async def test_upload_invalid_type_raises(mock_repo: FileRepository) -> None:
    service = FileService(mock_repo)
    upload = _make_upload("image/png", "photo.png")

    with pytest.raises(ValueError, match="Unsupported file type"):
        await service.upload(upload)

    mock_repo.create.assert_not_awaited()
