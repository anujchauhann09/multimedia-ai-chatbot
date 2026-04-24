from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_db
from backend.app.repositories.file_repository import FileRepository
from backend.app.schemas.file import FileResponse
from backend.app.services.extraction_service import ExtractionService
from backend.app.services.file_service import FileService

router = APIRouter(prefix="/files", tags=["files"])


def _get_file_service(session: AsyncSession = Depends(get_db)) -> FileService:
    return FileService(FileRepository(session))


def _get_extraction_service(session: AsyncSession = Depends(get_db)) -> ExtractionService:
    return ExtractionService(session)


@router.post("/upload", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    file_svc: FileService = Depends(_get_file_service),
    extraction_svc: ExtractionService = Depends(_get_extraction_service),
) -> FileResponse:
    """
    Upload a PDF, audio, or video file.
    - Saves file to disk and persists metadata synchronously.
    - Triggers content extraction as a background task (non-blocking)
    """
    try:
        record = await file_svc.upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    # create pending document record, then schedule extraction
    await extraction_svc.trigger(record.id)
    background_tasks.add_task(ExtractionService.run, record.id)

    return FileResponse.model_validate(record)
