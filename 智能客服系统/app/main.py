"""
客服问答系统主应用
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import chat, knowledge, health, logs
from app.utils.logger import setup_logger

# 设置日志
logger = setup_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("客服问答系统启动")
    yield
    logger.info("客服问答系统关闭")

# 创建FastAPI应用
app = FastAPI(
    title="客服问答系统",
    description="基于RAG的智能客服问答系统",
    version="1.0.0",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册系统路由（无前缀）
app.include_router(health.router, tags=["系统"])

# 注册业务路由
app.include_router(chat.router, prefix="/api/chat", tags=["聊天"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["知识库"])
app.include_router(logs.router, tags=["日志"])

# 注册全局异常处理器
health.register_exception_handlers(app)

# 挂载前端静态文件
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/frontend", StaticFiles(directory=frontend_dir, html=True), name="frontend")
    logger.info(f"前端静态文件已挂载: {frontend_dir}")

app.version = "1.0.0"


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "欢迎使用客服问答系统",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "frontend": "/frontend/access.html",
        "knowledge_api": "/api/knowledge"
    }

@app.get("/rag-status")
async def rag_status():
    """检查RAG系统状态"""
    return {
        "status": "需要调用聊天API时自动初始化",
        "message": "RAG系统将在第一次聊天请求时初始化"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
