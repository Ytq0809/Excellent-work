"""
健康检查和监控 API
"""
import time
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from datetime import datetime

router = APIRouter()

# 启动时间
_start_time = time.time()


@router.get("/health", tags=["系统"])
async def health_check(request: Request):
    """健康检查端点"""
    rag_status = "未初始化"
    try:
        # 惰性检查 RAG
        from app.api.chat import _rag_system
        if _rag_system and _rag_system.is_initialized:
            rag_status = "正常"
            count = await _rag_system.get_document_count()
        else:
            rag_status = "待初始化"
            count = 0
    except Exception:
        rag_status = "异常"
        count = 0

    return {
        "status": "ok",
        "version": getattr(request.app, "version", "1.0.0"),
        "timestamp": datetime.now().isoformat(),
        "rag_status": rag_status,
        "uptime": round(time.time() - _start_time, 1),
        "document_count": count,
    }


@router.get("/ping")
async def ping():
    """简单连通性测试"""
    return {"pong": True, "time": datetime.now().isoformat()}


def register_exception_handlers(app):
    """注册全局异常处理器"""
    from fastapi.exceptions import RequestValidationError
    from starlette.exceptions import HTTPException as StarletteHTTPException

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request, exc):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.detail,
                "timestamp": datetime.now().isoformat(),
                "path": str(request.url.path),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request, exc):
        return JSONResponse(
            status_code=422,
            content={
                "detail": str(exc.errors()),
                "timestamp": datetime.now().isoformat(),
                "path": str(request.url.path),
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request, exc):
        return JSONResponse(
            status_code=500,
            content={
                "detail": f"服务器内部错误: {str(exc)[:200]}",
                "timestamp": datetime.now().isoformat(),
                "path": str(request.url.path),
            },
        )
