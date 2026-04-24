from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_db
from backend.app.repositories.file_repository import FileRepository
from backend.app.schemas.file import FileResponse
from backend.app.services.extraction_service import ExtractionService
from backend.app.services.file_service import FileService
from backend.app.services.vector_service import DEFAULT_NAMESPACE

router = APIRouter(prefix="/files", tags=["files"])


def _get_file_service(session: AsyncSession = Depends(get_db)) -> FileService:
    return FileService(FileRepository(session))


def _get_extraction_service(session: AsyncSession = Depends(get_db)) -> ExtractionService:
    return ExtractionService(session)


@router.post("/upload", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    namespace: str = Query(default=DEFAULT_NAMESPACE, description="Namespace to index this file under"),
    file_svc: FileService = Depends(_get_file_service),
    extraction_svc: ExtractionService = Depends(_get_extraction_service),
) -> FileResponse:
    """
    Upload a PDF, audio, or video file.
    - Pass `?namespace=your_namespace` to isolate chunks (e.g. per user/project).
    - Defaults to `default` namespace.
    """
    try:
        record = await file_svc.upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    await extraction_svc.trigger(record.id)
    background_tasks.add_task(ExtractionService.run, record.id, namespace)

    return FileResponse.model_validate(record)
