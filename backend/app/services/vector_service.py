import uuid

from qdrant_client import AsyncQdrantClient

from backend.app.core.logging import get_logger
from backend.app.db.session import AsyncSessionLocal
from backend.app.repositories.document_repository import DocumentRepository
from backend.app.repositories.vector_repository import ChunkPayload, VectorRepository
from backend.app.services.chunker import chunk_text
from backend.app.services.embedding_service import EmbeddingService

logger = get_logger(__name__)

DEFAULT_NAMESPACE = "default"


class VectorService:
    """
    orchestrates: content → chunks → embeddings → Qdrant (namespaced)
    namespace isolates chunks at query time via payload filtering
    """

    def __init__(self, qdrant: AsyncQdrantClient) -> None:
        self._vector_repo = VectorRepository(qdrant)
        self._embedding_svc = EmbeddingService()

    # indexing 

    async def index_document(
        self,
        file_id: uuid.UUID,
        content: str,
        namespace: str = DEFAULT_NAMESPACE,
    ) -> int:
        """Chunk, embed, and store vectors tagged with *namespace*."""
        await self._vector_repo.ensure_collection()

        chunks = chunk_text(content)
        if not chunks:
            logger.warning("No chunks produced for file_id=%s", file_id)
            return 0

        texts = [c.text for c in chunks]
        vectors = await self._embedding_svc.embed_batch(texts)

        payloads = [
            ChunkPayload(
                chunk_id=str(uuid.uuid4()),
                file_id=str(file_id),
                chunk_index=c.chunk_index,
                text=c.text,
                namespace=namespace,
            )
            for c in chunks
        ]

        await self._vector_repo.upsert_chunks(file_id, payloads, vectors)
        logger.info("Indexed %d chunks for file_id=%s namespace=%s", len(chunks), file_id, namespace)
        return len(chunks)

    # background entry-point

    @staticmethod
    async def run(file_id: uuid.UUID, namespace: str = DEFAULT_NAMESPACE) -> None:
        """
        standalone coroutine for use as a BackgroundTask
        creates its own Qdrant client — fully decoupled from the request lifecycle
        """
        from backend.app.core.config import get_settings

        logger.info("Vector indexing started for file_id=%s namespace=%s", file_id, namespace)

        async with AsyncSessionLocal() as session:
            doc_repo = DocumentRepository(session)
            doc = await doc_repo.get_by_file_id(file_id)

            if not doc or not doc.content:
                logger.warning("Vector indexing skipped — no content for file_id=%s", file_id)
                return

        settings = get_settings()
        qdrant = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        try:
            svc = VectorService(qdrant)
            count = await svc.index_document(file_id, doc.content, namespace=namespace)
            logger.info("Vector indexing complete: %d chunks for file_id=%s", count, file_id)
        except Exception as exc:
            logger.exception("Vector indexing failed for file_id=%s: %s", file_id, exc)
        finally:
            await qdrant.close()

    # search

    async def search(
        self,
        query: str,
        top_k: int = 5,
        namespace: str | None = None,
    ) -> list[dict]:
        """
        semantic search scoped to *namespace*
        pass namespace=None to search across all namespaces
        """
        await self._vector_repo.ensure_collection()

        query_vector = await self._embedding_svc.embed(query)
        hits = await self._vector_repo.search(query_vector, top_k=top_k, namespace=namespace)

        return [
            {
                "chunk_id": str(hit.id),
                "file_id": hit.payload.get("file_id"),
                "namespace": hit.payload.get("namespace"),
                "chunk_index": hit.payload.get("chunk_index"),
                "text": hit.payload.get("text"),
                "score": hit.score,
            }
            for hit in hits
        ]
