"""
SQLAlchemy 数据库模型
兼容 MySQL 和 SQLite
"""
from datetime import datetime
from sqlalchemy import (
    Column, BigInteger, String, Text, Integer, Float,
    DateTime, ForeignKey, SmallInteger, Index, TypeDecorator
)
from sqlalchemy.orm import DeclarativeBase, relationship
import json


class Base(DeclarativeBase):
    pass


# ========== 兼容类型 ==========

class CompatJSON(TypeDecorator):
    """兼容 MySQL JSON 和 SQLite Text 的 JSON 类型"""
    impl = Text

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return json.dumps(value, ensure_ascii=False, default=str)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError, ValueError):
            return value


# ========== 枚举值（字符串常量，兼容 MySQL+SQLite）==========

class UserRole:
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class DocStatus:
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class MessageRole:
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


def _auto_pk():
    """SQLite 兼容的自增主键"""
    return Column(Integer, primary_key=True, autoincrement=True)


# ========== 用户 ==========

class User(Base):
    __tablename__ = "users"

    id = _auto_pk()
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(256), nullable=False)
    display_name = Column(String(64), default="")
    email = Column(String(128), default="")
    role = Column(String(32), default=UserRole.VIEWER)
    status = Column(SmallInteger, default=1)  # 1=active, 0=disabled
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# ========== 知识库 ==========

class KnowledgeBase(Base):
    __tablename__ = "knowledge_bases"

    id = _auto_pk()
    name = Column(String(128), nullable=False)
    description = Column(Text, default="")
    embedding_model = Column(String(64), default="text-embedding-3-small")
    chunk_size = Column(Integer, default=500)
    chunk_overlap = Column(Integer, default=100)
    status = Column(SmallInteger, default=1)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    documents = relationship("Document", back_populates="knowledge_base",
                              cascade="all, delete-orphan",
                              passive_deletes=True)


class Document(Base):
    __tablename__ = "documents"

    id = _auto_pk()
    knowledge_base_id = Column(Integer, ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
                               nullable=False, index=True)
    filename = Column(String(256), nullable=False)
    file_type = Column(String(32), default="")
    file_size = Column(BigInteger, default=0)
    page_count = Column(Integer, default=0)
    chunk_count = Column(Integer, default=0)
    status = Column(String(32), default=DocStatus.PROCESSING)
    vector_ids = Column(CompatJSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    knowledge_base = relationship("KnowledgeBase", back_populates="documents")


# ========== 会话 ==========

class Conversation(Base):
    __tablename__ = "conversations"

    id = _auto_pk()
    session_id = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=True)
    knowledge_base_id = Column(Integer, nullable=True)
    title = Column(String(256), default="新会话")
    message_count = Column(Integer, default=0)
    status = Column(SmallInteger, default=1)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    messages = relationship("Message", back_populates="conversation",
                             cascade="all, delete-orphan",
                             order_by="Message.created_at")


class Message(Base):
    __tablename__ = "messages"

    id = _auto_pk()
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"),
                             nullable=False, index=True)
    role = Column(String(32), nullable=False)
    content = Column(Text, nullable=False)
    sources = Column(CompatJSON, nullable=True)
    tokens_used = Column(Integer, default=0)
    cost = Column(Float(precision=10), default=0)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

    conversation = relationship("Conversation", back_populates="messages")


# ========== 审计日志 ==========

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = _auto_pk()
    user_id = Column(BigInteger, nullable=True)
    action = Column(String(64), nullable=False)
    target_type = Column(String(32), nullable=True)
    target_id = Column(BigInteger, nullable=True)
    detail = Column(Text, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index("idx_audit_user", "user_id"),
        Index("idx_audit_action", "action"),
        Index("idx_audit_time", "created_at"),
    )
