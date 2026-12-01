from fastapi import APIRouter
from .analysis import router as analysis_router
from .frames import router as frames_router
from .recommendations import router as recommendations_router
from .interactions import router as interactions_router
from .admin import router as admin_router
from .auth import router as auth_router

api_router = APIRouter()
api_router.include_router(analysis_router)
api_router.include_router(frames_router)
api_router.include_router(recommendations_router)
api_router.include_router(interactions_router)
api_router.include_router(admin_router)
api_router.include_router(auth_router)

__all__ = ["api_router"]

