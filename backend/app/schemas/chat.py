from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User's question")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of chunks to retrieve")
    namespace: str | None = Field(default=None, description="Limit retrieval to a namespace")


class SourceChunk(BaseModel):
    chunk_id: str
    file_id: str
    chunk_index: int
    score: float


class ChatResponse(BaseModel):
    question: str
    answer: str
    namespace: str | None
    sources: list[SourceChunk]
