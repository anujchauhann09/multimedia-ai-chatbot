from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language search query")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of top chunks to return")
    namespace: str | None = Field(default=None, description="Limit search to a specific namespace. Omit to search all.")


class ChunkResult(BaseModel):
    chunk_id: str
    file_id: str
    namespace: str | None
    chunk_index: int
    text: str
    score: float


class SearchResponse(BaseModel):
    query: str
    namespace: str | None
    results: list[ChunkResult]
