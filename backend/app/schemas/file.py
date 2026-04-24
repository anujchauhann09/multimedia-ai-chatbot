import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from backend.app.models.file import FileType


class FileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    file_type: FileType
    storage_path: str
    created_at: datetime
