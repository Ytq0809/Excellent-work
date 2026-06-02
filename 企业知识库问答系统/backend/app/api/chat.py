"""
对话 API — RAG 聊天
"""
import uuid
import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.models import Conversation, Message, MessageRole
from app.models.schemas import (
    ChatRequest, ChatResponse, SourceItem,
    ConversationResponse, MessageResponse,
)
from app.core.rag import rag_engine
from app.core.cache import (
    get_session_context, set_session_context,
    delete_session_context, check_rate_limit,
)

router = APIRouter(prefix="/api/chat", tags=["对话"])


@router.post("", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """发送聊天消息 (RAG 模式)"""
    # 速率限制 (基于 session_id)
    rate_key = f"rate_limit:chat:{data.session_id or 'anon'}"
    allowed = await check_rate_limit(rate_key)
    if not allowed:
        raise HTTPException(429, "请求过于频繁，请稍后再试")

    # 会话管理
    session_id = data.session_id or str(uuid.uuid4())
    conversation = await _get_or_create_conversation(db, session_id, data.knowledge_base_id)

    # 获取历史上下文
    chat_history = await get_session_context(session_id)

    # kb_ids
    kb_ids = [data.knowledge_base_id] if data.knowledge_base_id else []

    start_time = time.time()

    # 执行 RAG 查询
    result = await rag_engine.query(
        question=data.message,
        knowledge_base_ids=kb_ids,
        chat_history=chat_history,
    )

    elapsed = int((time.time() - start_time) * 1000)

    # 保存用户消息
    user_msg = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=data.message,
    )
    db.add(user_msg)

    # 保存助手消息
    assistant_msg = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=result["answer"],
        sources=result["sources"],
        latency_ms=elapsed,
    )
    db.add(assistant_msg)

    # 更新会话信息
    conversation.message_count += 1
    if conversation.message_count == 1:
        conversation.title = data.message[:50]

    await db.flush()

    # 更新缓存
    new_history = chat_history + [
        {"role": "user", "content": data.message},
        {"role": "assistant", "content": result["answer"]},
    ]
    await set_session_context(session_id, new_history)

    # 构建来源
    sources = [
        SourceItem(
            document_id=s.get("document_id", 0),
            filename="",
            content=s.get("content", ""),
            score=s.get("score", 0),
            page=s.get("page_number"),
        )
        for s in result["sources"]
    ]

    return ChatResponse(
        answer=result["answer"],
        session_id=session_id,
        conversation_id=conversation.id,
        sources=sources,
        model=rag_engine.llm.model,
        latency_ms=elapsed,
    )


@router.get("/conversations", response_model=list)
async def list_conversations(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """获取会话列表"""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.status == 1)
        .order_by(Conversation.updated_at.desc())
        .limit(limit)
    )
    conversations = result.scalars().all()
    return [
        ConversationResponse(
            id=c.id, session_id=c.session_id,
            title=c.title, message_count=c.message_count,
            created_at=c.created_at, updated_at=c.updated_at,
        )
        for c in conversations
    ]


@router.get("/conversations/{session_id}/messages", response_model=list)
async def get_messages(
    session_id: str,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """获取会话消息历史"""
    result = await db.execute(
        select(Conversation).where(Conversation.session_id == session_id)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(404, "会话不存在")

    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conv.id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    messages = list(reversed(result.scalars().all()))

    return [
        MessageResponse(
            id=m.id, role=m.role,
            content=m.content, sources=m.sources,
            created_at=m.created_at,
        )
        for m in messages
    ]


@router.delete("/conversations/{session_id}")
async def delete_conversation(
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除会话"""
    result = await db.execute(
        select(Conversation).where(Conversation.session_id == session_id)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(404, "会话不存在")

    conv.status = 0
    await db.flush()
    await delete_session_context(session_id)

    return {"message": "会话已删除"}


async def _get_or_create_conversation(
    db: AsyncSession,
    session_id: str,
    kb_id: Optional[int] = None,
) -> Conversation:
    """获取或创建会话"""
    result = await db.execute(
        select(Conversation).where(Conversation.session_id == session_id)
    )
    conv = result.scalar_one_or_none()
    if conv:
        return conv

    conv = Conversation(
        session_id=session_id,
        knowledge_base_id=kb_id,
    )
    db.add(conv)
    await db.flush()
    await db.refresh(conv)
    return conv
