from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from qdrant_client import AsyncQdrantClient

from backend.app.core.dependencies import get_qdrant
from backend.app.schemas.chat import ChatRequest, ChatResponse, SourceChunk
from backend.app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


def _get_chat_service(qdrant: AsyncQdrantClient = Depends(get_qdrant)) -> ChatService:
    return ChatService(qdrant)


@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def chat(
    body: ChatRequest,
    chat_svc: ChatService = Depends(_get_chat_service),
) -> ChatResponse:
    """
    RAG chat — retrieves relevant chunks then answers via Gemini..
    returns the answer plus source chunk references
    """
    try:
        answer, chunks = await chat_svc.chat(
            body.question, top_k=body.top_k, namespace=body.namespace
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat failed: {exc}",
        )

    sources = [
        SourceChunk(
            chunk_id=c["chunk_id"],
            file_id=c["file_id"],
            chunk_index=c["chunk_index"],
            score=c["score"],
        )
        for c in chunks
    ]
    return ChatResponse(
        question=body.question,
        answer=answer,
        namespace=body.namespace,
        sources=sources,
    )


@router.post("/stream", status_code=status.HTTP_200_OK)
async def chat_stream(body: ChatRequest) -> StreamingResponse:
    """
    streaming RAG chat — streams tokens as they arrive (SSE)..
    creates its own Qdrant client so it stays alive for the full stream duration
    """
    async def _generate():
        from backend.app.core.config import get_settings
        settings = get_settings()
        qdrant = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        try:
            svc = ChatService(qdrant)
            async for token in svc.chat_stream(
                body.question, top_k=body.top_k, namespace=body.namespace
            ):
                yield f"data: {token}\n\n"
        except Exception as exc:
            yield f"data: [ERROR] {exc}\n\n"
        finally:
            yield "data: [DONE]\n\n"
            await qdrant.close()

    return StreamingResponse(_generate(), media_type="text/event-stream")
