from fastapi import APIRouter

from backend.app.api.v1.endpoints.chat import router as chat_router
from backend.app.api.v1.endpoints.files import router as files_router
from backend.app.api.v1.endpoints.search import router as search_router
from backend.app.api.v1.endpoints.summary import router as summary_router

api_router = APIRouter()

api_router.include_router(files_router)
api_router.include_router(search_router)
api_router.include_router(chat_router)
api_router.include_router(summary_router)
