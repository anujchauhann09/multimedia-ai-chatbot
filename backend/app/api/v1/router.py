from fastapi import APIRouter

from backend.app.api.v1.endpoints.files import router as files_router

api_router = APIRouter()

api_router.include_router(files_router)
