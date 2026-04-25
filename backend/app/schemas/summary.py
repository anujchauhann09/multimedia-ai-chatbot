import uuid

from pydantic import BaseModel


class SummaryResponse(BaseModel):
    file_id: uuid.UUID
    summary: str
    cached: bool = False
