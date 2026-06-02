"""
健康检查 & 系统管理 API
"""
from fastapi import APIRouter
from app.config import settings

router = APIRouter(tags=["系统"])


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "service": settings.APP_NAME,
    }


@router.get("/api/health")
async def api_health():
    """API 健康检查"""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
    }
