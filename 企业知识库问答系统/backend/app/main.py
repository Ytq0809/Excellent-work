"""
FastAPI 主应用入口
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.api import chat, knowledge, health
from app.core.database import init_db, close_db
from app.core.cache import init_redis, close_redis
from app.core.milvus import milvus_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    print(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} 启动中...")

    # 初始化数据库
    await init_db()
    print("✅ MySQL 连接就绪")

    # 初始化 Redis
    try:
        await init_redis()
        print("✅ Redis 连接就绪")
    except Exception as e:
        print(f"⚠️  Redis 连接失败 (服务将继续运行): {e}")

    # 初始化 Milvus
    try:
        await milvus_service.connect()
        print("✅ Milvus 连接就绪")
    except Exception as e:
        print(f"⚠️  Milvus 连接失败 (服务将继续运行): {e}")

    yield

    # 清理
    await close_db()
    await close_redis()
    await milvus_service.close()
    print("👋 服务已关闭")


app = FastAPI(
    title=settings.APP_NAME,
    description="基于 RAG 的企业级智能知识库问答系统",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(chat.router)
app.include_router(knowledge.router)
app.include_router(health.router)

# 挂载前端
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "status": "running",
    }
