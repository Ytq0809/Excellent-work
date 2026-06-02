"""
知识库管理 API
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
import os
import shutil
import uuid

from app.core.database import get_db
from app.models import KnowledgeBase, Document, DocStatus
from app.models.schemas import (
    KnowledgeBaseCreate, KnowledgeBaseUpdate, KnowledgeBaseResponse,
    DocumentResponse, PaginatedResponse,
)
from app.services.document_parser import DocumentParser, TextChunker
from app.core.llm import embed_documents
from app.core.milvus import milvus_service
from app.core.cache import cache_delete_pattern
from app.config import settings

router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


# ========== 知识库 CRUD ==========

@router.post("/bases", response_model=KnowledgeBaseResponse)
async def create_knowledge_base(
    data: KnowledgeBaseCreate,
    db: AsyncSession = Depends(get_db),
):
    kb = KnowledgeBase(**data.model_dump())
    db.add(kb)
    await db.flush()
    await db.refresh(kb)
    return KnowledgeBaseResponse(
        id=kb.id,
        name=kb.name,
        description=kb.description or "",
        embedding_model=kb.embedding_model,
        chunk_size=kb.chunk_size,
        chunk_overlap=kb.chunk_overlap,
        status=kb.status,
        doc_count=0,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
    )


@router.get("/bases", response_model=List[KnowledgeBaseResponse])
async def list_knowledge_bases(
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.status == 1)
        .order_by(KnowledgeBase.created_at.desc())
    )
    kbs = result.scalars().all()

    responses = []
    for kb in kbs:
        count_result = await db.execute(
            select(func.count(Document.id)).where(
                Document.knowledge_base_id == kb.id,
                Document.status == DocStatus.READY,
            )
        )
        doc_count = count_result.scalar() or 0
        responses.append(KnowledgeBaseResponse(
            id=kb.id, name=kb.name,
            description=kb.description or "",
            embedding_model=kb.embedding_model,
            chunk_size=kb.chunk_size,
            chunk_overlap=kb.chunk_overlap,
            status=kb.status,
            doc_count=doc_count,
            created_at=kb.created_at,
            updated_at=kb.updated_at,
        ))
    return responses


@router.get("/bases/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "知识库不存在")

    count_result = await db.execute(
        select(func.count(Document.id)).where(
            Document.knowledge_base_id == kb.id,
            Document.status == DocStatus.READY,
        )
    )
    return KnowledgeBaseResponse(
        id=kb.id, name=kb.name,
        description=kb.description or "",
        embedding_model=kb.embedding_model,
        chunk_size=kb.chunk_size,
        chunk_overlap=kb.chunk_overlap,
        status=kb.status,
        doc_count=count_result.scalar() or 0,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
    )


@router.put("/bases/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: int,
    data: KnowledgeBaseUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "知识库不存在")

    update_data = data.model_dump(exclude_none=True)
    for key, value in update_data.items():
        setattr(kb, key, value)

    await db.flush()
    await db.refresh(kb)

    count_result = await db.execute(
        select(func.count(Document.id)).where(
            Document.knowledge_base_id == kb.id,
            Document.status == DocStatus.READY,
        )
    )
    return KnowledgeBaseResponse(
        id=kb.id, name=kb.name,
        description=kb.description or "",
        embedding_model=kb.embedding_model,
        chunk_size=kb.chunk_size,
        chunk_overlap=kb.chunk_overlap,
        status=kb.status,
        doc_count=count_result.scalar() or 0,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
    )


@router.delete("/bases/{kb_id}")
async def delete_knowledge_base(
    kb_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "知识库不存在")

    # 删除 Milvus 向量
    await milvus_service.delete_by_knowledge_base(kb_id)

    # 软删除
    kb.status = 0
    await db.flush()

    await cache_delete_pattern(f"kb:{kb_id}:*")
    return {"message": "知识库已删除"}


# ========== 文档管理 ==========

@router.post("/bases/{kb_id}/documents/upload", response_model=List[DocumentResponse])
async def upload_documents(
    kb_id: int,
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
):
    """上传文档并自动处理"""
    # 检查知识库
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "知识库不存在")

    # 确保上传目录
    upload_dir = os.path.join(settings.UPLOAD_DIR, str(kb_id))
    os.makedirs(upload_dir, exist_ok=True)

    created_docs = []
    for file in files:
        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in settings.ALLOWED_EXTENSIONS:
            continue

        # 保存文件
        unique_name = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(upload_dir, unique_name)
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        # 创建文档记录
        doc = Document(
            knowledge_base_id=kb_id,
            filename=file.filename or "unknown",
            file_type=ext,
            file_size=len(content),
            status=DocStatus.PROCESSING,
        )
        db.add(doc)
        await db.flush()
        await db.refresh(doc)

        # 异步处理文档
        import asyncio
        asyncio.create_task(process_document(doc.id, file_path, kb, db))

        created_docs.append(DocumentResponse(
            id=doc.id,
            knowledge_base_id=doc.knowledge_base_id,
            filename=doc.filename,
            file_type=doc.file_type,
            file_size=doc.file_size,
            page_count=doc.page_count,
            chunk_count=doc.chunk_count,
            status=doc.status.value,
            created_at=doc.created_at,
        ))

    return created_docs


async def process_document(doc_id: int, file_path: str, kb, db: AsyncSession):
    """后台处理文档：解析 → 分块 → 向量化 → 存入 Milvus"""
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        try:
            result = await session.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if not doc:
                return

            # 1. 解析文档
            parser = DocumentParser()
            text = await parser.parse(file_path, doc.filename)

            # 2. 分块
            chunker = TextChunker(kb.chunk_size, kb.chunk_overlap)
            chunks = chunker.split(text, {
                "document_id": doc_id,
                "knowledge_base_id": kb.id,
                "filename": doc.filename,
            })

            if not chunks:
                doc.status = DocStatus.FAILED
                doc.error_message = "文档解析后内容为空"
                await session.flush()
                return

            # 3. 向量化
            texts = [c.page_content for c in chunks]
            vectors = await embed_documents(texts)

            # 4. 存入 Milvus
            vector_ids = await milvus_service.insert(
                vectors=vectors,
                texts=texts,
                document_ids=[doc_id] * len(chunks),
                kb_ids=[kb.id] * len(chunks),
                chunk_indices=list(range(len(chunks))),
                metadata_list=[c.metadata for c in chunks],
            )

            # 5. 更新文档状态
            doc.status = DocStatus.READY
            doc.chunk_count = len(chunks)
            doc.vector_ids = vector_ids
            await session.flush()

            # 清理临时文件
            os.remove(file_path)

        except Exception as e:
            result = await session.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if doc:
                doc.status = DocStatus.FAILED
                doc.error_message = str(e)
                await session.flush()


@router.get("/bases/{kb_id}/documents", response_model=List[DocumentResponse])
async def list_documents(
    kb_id: int,
    status: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = select(Document).where(Document.knowledge_base_id == kb_id)
    if status:
        query = query.where(Document.status == status)
    query = query.order_by(Document.created_at.desc())

    result = await db.execute(query)
    docs = result.scalars().all()
    return [
        DocumentResponse(
            id=d.id, knowledge_base_id=d.knowledge_base_id,
            filename=d.filename, file_type=d.file_type,
            file_size=d.file_size, page_count=d.page_count,
            chunk_count=d.chunk_count, status=d.status.value,
            error_message=d.error_message,
            created_at=d.created_at,
        )
        for d in docs
    ]


@router.delete("/bases/{kb_id}/documents/{doc_id}")
async def delete_document(
    kb_id: int,
    doc_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Document).where(Document.id == doc_id, Document.knowledge_base_id == kb_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "文档不存在")

    # 删除 Milvus 向量
    await milvus_service.delete_by_document(doc_id)

    # 删除数据库记录
    await db.delete(doc)
    await db.flush()

    return {"message": "文档已删除"}
