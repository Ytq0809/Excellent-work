"""
聊天API路由
支持：多轮对话、流式 SSE 输出
"""
import json
import uuid
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.models.schemas import ChatRequest, ChatResponse, ChatHistory
from app.core.rag import RAGSystem
from app.utils.logger import setup_logger
from datetime import datetime

logger = setup_logger(__name__)
router = APIRouter()

# ---------------------------------------------------------------------------
# 会话存储（内存会话管理器）
# ---------------------------------------------------------------------------
sessions: dict = {}

class ChatSession:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.history: List[dict] = []

    def add_message(self, role: str, content: str, metadata: Optional[dict] = None):
        msg = {"role": role, "content": content, "timestamp": datetime.now().isoformat()}
        if metadata:
            msg["metadata"] = metadata
        self.history.append(msg)
        if len(self.history) > 30:
            self.history = self.history[-30:]

    def get_history(self) -> List[dict]:
        return self.history.copy()

    def get_messages(self) -> List[dict]:
        return [{"role": m["role"], "content": m["content"]} for m in self.history]


def get_session(session_id: Optional[str] = None) -> ChatSession:
    if not session_id:
        session_id = str(uuid.uuid4())
    if session_id not in sessions:
        sessions[session_id] = ChatSession(session_id)
    return sessions[session_id]


# ---------------------------------------------------------------------------
# RAG 系统单例
# ---------------------------------------------------------------------------
_rag_system: Optional[RAGSystem] = None

def get_rag_system() -> RAGSystem:
    global _rag_system
    if _rag_system is None:
        _rag_system = RAGSystem()
    return _rag_system


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------

@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """非流式聊天"""
    rag = get_rag_system()

    if not rag.is_initialized:
        try:
            await rag.initialize()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"RAG 初始化失败: {e}")

    session = get_session(request.session_id)
    session.add_message("user", request.message)

    try:
        # 传入历史（排除刚刚添加的用户消息本身，query 会重新构建）
        history = session.get_messages()[:-1]
        result = await rag.query(request.message, session.session_id, history=history)
        session.add_message("assistant", result["answer"], metadata={
            "sources": result.get("sources", []),
            "model": rag.model_name,
        })

        return ChatResponse(
            answer=result["answer"],
            session_id=session.session_id,
            sources=result.get("sources", []),
            model=rag.model_name,
            timestamp=result.get("timestamp", datetime.now().isoformat()),
        )
    except Exception as e:
        error_msg = f"处理请求失败: {e}"
        session.add_message("system", error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """流式聊天（SSE）"""
    rag = get_rag_system()

    if not rag.is_initialized:
        try:
            await rag.initialize()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"RAG 初始化失败: {e}")

    session = get_session(request.session_id)
    session.add_message("user", request.message)
    history = session.get_messages()[:-1]

    async def event_stream():
        try:
            full_answer = ""
            async for chunk in rag.query_stream(request.message, session.session_id, history=history):
                data = json.loads(chunk.strip())
                if data["type"] == "sources":
                    yield f"data: {json.dumps({'type':'sources','data':data['data']})}\n\n"
                elif data["type"] == "answer":
                    full_answer += data["data"]
                    yield f"data: {json.dumps({'type':'answer','data':data['data']})}\n\n"
                elif data["type"] == "done":
                    session.add_message("assistant", full_answer, metadata={
                        "sources": [],
                        "model": rag.model_name,
                    })
                    yield f"data: {json.dumps({'type':'done','data':''})}\n\n"
        except Exception as e:
            logger.error(f"流式输出错误: {e}")
            yield f"data: {json.dumps({'type':'error','data':str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history", response_model=ChatHistory)
async def get_chat_history(session_id: str, limit: int = 20):
    """获取会话历史"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")
    history = sessions[session_id].get_history()
    if limit > 0:
        history = history[-limit:]
    return ChatHistory(session_id=session_id, messages=history, total_count=len(history))


@router.delete("/{session_id}")
async def clear_chat_history(session_id: str):
    """清除会话历史"""
    if session_id in sessions:
        sessions[session_id].history = []
        return {"message": "会话历史已清除", "session_id": session_id}
    raise HTTPException(status_code=404, detail="会话不存在")


@router.get("/sessions")
async def list_sessions():
    """列出所有活跃会话"""
    return {
        "sessions": [
            {
                "session_id": sid,
                "message_count": len(s.history),
                "last_active": s.history[-1]["timestamp"] if s.history else None,
            }
            for sid, s in sessions.items()
        ],
        "total_sessions": len(sessions),
    }
