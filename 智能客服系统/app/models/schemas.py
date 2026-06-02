"""
Pydantic数据模型定义
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户消息")
    session_id: Optional[str] = Field(None, description="会话ID（为空时创建新会话）")

class SourceDocument(BaseModel):
    """来源文档模型"""
    content: str = Field(..., description="文档内容片段")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="文档元数据")

class ChatResponse(BaseModel):
    """聊天响应模型"""
    answer: str = Field(..., description="助手回答")
    session_id: str = Field(..., description="会话ID")
    sources: List[SourceDocument] = Field(default_factory=list, description="相关来源文档")
    model: str = Field(..., description="使用的模型名称")
    timestamp: str = Field(..., description="响应时间戳")

class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str = Field(..., description="消息角色（user/assistant/system）")
    content: str = Field(..., description="消息内容")
    timestamp: str = Field(..., description="消息时间戳")
    metadata: Optional[Dict[str, Any]] = Field(None, description="附加元数据")

class ChatHistory(BaseModel):
    """聊天历史模型"""
    session_id: str = Field(..., description="会话ID")
    messages: List[ChatMessage] = Field(default_factory=list, description="消息列表")
    total_count: int = Field(..., description="消息总数")

class DocumentUpload(BaseModel):
    """文档上传模型"""
    content: str = Field(..., description="文档内容")
    filename: str = Field(..., description="文件名")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="文档元数据")

class DocumentInfo(BaseModel):
    """文档信息模型"""
    doc_id: str = Field(..., description="文档ID")
    filename: str = Field(..., description="文件名")
    upload_time: str = Field(..., description="上传时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="文档元数据")
    chunk_count: Optional[int] = Field(None, description="分块数量")

class HealthResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="服务状态")
    version: str = Field(..., description="服务版本")
    timestamp: str = Field(..., description="检查时间戳")
    rag_status: Optional[str] = Field(None, description="RAG系统状态")
    uptime: Optional[float] = Field(None, description="运行时间（秒）")

class ErrorResponse(BaseModel):
    """错误响应模型"""
    detail: str = Field(..., description="错误详情")
    error_code: Optional[str] = Field(None, description="错误代码")
    timestamp: str = Field(..., description="错误时间戳")