import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from backend.app.models.document import ExtractionStatus


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    file_id: uuid.UUID
    status: ExtractionStatus
    content: str | None
    summary: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime
