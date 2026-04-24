import uuid
from dataclasses import dataclass

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    ScoredPoint,
    VectorParams,
)

from backend.app.core.logging import get_logger

logger = get_logger(__name__)

COLLECTION_NAME = "document_chunks"
VECTOR_SIZE = 3072  # gemini-embedding-001 output dimension


@dataclass(frozen=True)
class ChunkPayload:
    chunk_id: str
    file_id: str
    chunk_index: int
    text: str
    namespace: str  # logical partition key (e.g. user_id, project_id, "default")


class VectorRepository:
    """
    Qdrant data-access layer

    namespace isolation is implemented via payload filtering — all chunks
    live in one collection but are tagged with a `namespace` field so
    searches never bleed across partitions.
    """

    def __init__(self, client: AsyncQdrantClient) -> None:
        self._client = client

    async def ensure_collection(self) -> None:
        exists = await self._client.collection_exists(COLLECTION_NAME)
        if not exists:
            await self._client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
            )
            logger.info("Created Qdrant collection: %s", COLLECTION_NAME)

    async def upsert_chunks(
        self,
        file_id: uuid.UUID,
        chunks: list[ChunkPayload],
        vectors: list[list[float]],
    ) -> None:
        points = [
            PointStruct(
                id=chunk.chunk_id,
                vector=vector,
                payload={
                    "file_id": chunk.file_id,
                    "namespace": chunk.namespace,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                },
            )
            for chunk, vector in zip(chunks, vectors)
        ]
        await self._client.upsert(collection_name=COLLECTION_NAME, points=points)
        logger.info(
            "Upserted %d chunks for file_id=%s namespace=%s",
            len(points), file_id, chunks[0].namespace if chunks else "-",
        )

    async def search(
        self,
        query_vector: list[float],
        top_k: int = 5,
        namespace: str | None = None,
    ) -> list[ScoredPoint]:
        """return top_k chunks, optionally scoped to a namespace"""
        query_filter = (
            Filter(must=[FieldCondition(key="namespace", match=MatchValue(value=namespace))])
            if namespace
            else None
        )
        return await self._client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
        )

    async def delete_by_file_id(self, file_id: uuid.UUID, namespace: str | None = None) -> None:
        """remove all chunks for a file, optionally scoped to a namespace"""
        conditions = [FieldCondition(key="file_id", match=MatchValue(value=str(file_id)))]
        if namespace:
            conditions.append(FieldCondition(key="namespace", match=MatchValue(value=namespace)))

        await self._client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(must=conditions),
        )
        logger.info("Deleted chunks for file_id=%s namespace=%s", file_id, namespace or "*")
