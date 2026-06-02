"""
Pydantic schemas — 请求/响应模型
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ========== 用户 ==========

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=6, max_length=128)
    display_name: str = ""
    email: str = ""


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    display_name: str
    email: str
    role: str
    status: int
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ========== 知识库 ==========

class KnowledgeBaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: str = ""
    embedding_model: str = "text-embedding-3-small"
    chunk_size: int = 500
    chunk_overlap: int = 100


class KnowledgeBaseUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    chunk_size: Optional[int] = None
    chunk_overlap: Optional[int] = None


class KnowledgeBaseResponse(BaseModel):
    id: int
    name: str
    description: str
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    status: int
    doc_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ========== 文档 ==========

class DocumentResponse(BaseModel):
    id: int
    knowledge_base_id: int
    filename: str
    file_type: str
    file_size: int
    page_count: int
    chunk_count: int
    status: str
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ========== 会话 ==========

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=8000)
    session_id: Optional[str] = None
    knowledge_base_id: Optional[int] = None
    stream: bool = False


class SourceItem(BaseModel):
    document_id: int
    filename: str
    content: str
    score: float
    page: Optional[int] = None


class ChatResponse(BaseModel):
    answer: str
    session_id: str
    conversation_id: int
    sources: List[SourceItem] = []
    model: str = ""
    tokens_used: int = 0
    latency_ms: int = 0


class ConversationResponse(BaseModel):
    id: int
    session_id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    sources: Optional[List[Dict]] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ========== 通用 ==========

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int = 1
    page_size: int = 20


class HealthResponse(BaseModel):
    status: str
    version: str
    services: Dict[str, str]
