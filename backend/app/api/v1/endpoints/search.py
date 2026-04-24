from fastapi import APIRouter, Depends, HTTPException, status
from qdrant_client import AsyncQdrantClient

from backend.app.core.dependencies import get_qdrant
from backend.app.schemas.search import SearchRequest, SearchResponse
from backend.app.services.vector_service import VectorService

router = APIRouter(prefix="/search", tags=["search"])


def _get_vector_service(qdrant: AsyncQdrantClient = Depends(get_qdrant)) -> VectorService:
    return VectorService(qdrant)


@router.post("", response_model=SearchResponse, status_code=status.HTTP_200_OK)
async def search_chunks(
    body: SearchRequest,
    vector_svc: VectorService = Depends(_get_vector_service),
) -> SearchResponse:
    """
    Semantic search over indexed document chunks.
    Scope to a namespace by passing `namespace` in the request body.
    Omit `namespace` to search across all namespaces.
    """
    try:
        results = await vector_svc.search(body.query, top_k=body.top_k, namespace=body.namespace)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {exc}",
        )

    return SearchResponse(query=body.query, namespace=body.namespace, results=results)
