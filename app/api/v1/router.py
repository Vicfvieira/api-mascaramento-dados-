from fastapi import APIRouter

from app.api.v1.endpoints import health, mask

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(mask.router, prefix="/api/v1")
