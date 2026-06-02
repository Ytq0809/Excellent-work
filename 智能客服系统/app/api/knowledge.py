"""
知识库管理 API 路由
支持：文件上传、文本粘贴、文档列表/删除/统计
"""
import os
import tempfile
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from app.core.rag import RAGSystem
from app.services.document_parser import parse_file
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}

# ---------------------------------------------------------------------------
# RAG 单例引用
# ---------------------------------------------------------------------------
_rag_system: Optional[RAGSystem] = None

async def ensure_rag_initialized() -> RAGSystem:
    global _rag_system
    if _rag_system is None:
        _rag_system = RAGSystem()
    if not _rag_system.is_initialized:
        await _rag_system.initialize()
    return _rag_system


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """上传文件到知识库（txt/md/pdf/docx）"""
    rag = await ensure_rag_initialized()

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}，仅支持 {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # 写入临时文件
    suffix = ext or ".tmp"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        raw = await file.read()
        tmp.write(raw)
        tmp_path = tmp.name

    try:
        # 使用增强解析器解析
        documents = parse_file(tmp_path, filename=file.filename)
        if not documents:
            raise HTTPException(status_code=400, detail="文件内容为空")

        # 导入知识库
        chunk_count = await rag.add_documents(documents)
        total = await rag.get_document_count()

        return {
            "message": "文档上传成功",
            "filename": file.filename,
            "size": len(raw),
            "pages": max((d.metadata.get("page", 0) or 0) for d in documents),
            "chunk_count": chunk_count,
            "total_chunks": total,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"上传失败: {e}")
        raise HTTPException(status_code=500, detail=f"文件解析失败: {str(e)[:200]}")
    finally:
        os.unlink(tmp_path)


@router.post("/upload-text")
async def upload_text(data: dict):
    """直接粘贴文本到知识库"""
    rag = await ensure_rag_initialized()

    content = data.get("content", "")
    filename = data.get("filename", "paste.txt")

    if not content.strip():
        raise HTTPException(status_code=400, detail="内容为空")

    from langchain_core.documents import Document as LCDocument
    doc = LCDocument(page_content=content, metadata={
        "source": filename,
        "type": "text_paste",
        "upload_time": datetime.now().isoformat(),
    })

    chunk_count = await rag.add_documents([doc])
    total = await rag.get_document_count()

    return {
        "message": "文本已导入知识库",
        "filename": filename,
        "size": len(content),
        "chunk_count": chunk_count,
        "total_chunks": total,
    }


@router.post("/upload-url")
async def upload_from_url(data: dict):
    """从 URL 下载文件并导入知识库"""
    rag = await ensure_rag_initialized()

    url = data.get("url", "")
    filename = data.get("filename")

    if not url:
        raise HTTPException(status_code=400, detail="URL 不能为空")

    import httpx
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            raw = resp.content
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"下载文件失败: {str(e)[:200]}")

    name = filename or os.path.basename(url.split("?")[0]) or "downloaded_file"
    ext = os.path.splitext(name)[1].lower() or ".txt"

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(raw)
        tmp_path = tmp.name

    try:
        documents = parse_file(tmp_path, filename=name)
        if not documents:
            raise HTTPException(status_code=400, detail="文件内容为空")
        chunk_count = await rag.add_documents(documents)
        total = await rag.get_document_count()
        return {
            "message": "URL文档已导入",
            "filename": name,
            "size": len(raw),
            "chunk_count": chunk_count,
            "total_chunks": total,
        }
    finally:
        os.unlink(tmp_path)


@router.get("/documents")
async def list_documents():
    """列出知识库中所有文档片段"""
    rag = await ensure_rag_initialized()
    docs = await rag.get_all_documents()
    return {"documents": docs, "total": len(docs)}


@router.get("/sources")
async def list_sources():
    """按原始文件聚合列出文档来源（文档级别管理）"""
    rag = await ensure_rag_initialized()
    sources = await rag.get_document_sources()
    return {"sources": sources, "total": len(sources)}


@router.get("/stats")
async def get_stats():
    """知识库统计"""
    rag = await ensure_rag_initialized()
    count = await rag.get_document_count()
    return {"total_chunks": count, "initialized": rag.is_initialized}


@router.delete("/source/{source_name}")
async def delete_by_source(source_name: str):
    """按原始文件名删除所有相关文档"""
    rag = await ensure_rag_initialized()
    deleted = await rag.delete_by_source(source_name)
    if deleted == 0:
        raise HTTPException(status_code=404, detail=f"未找到来源: {source_name}")
    return {"message": f"已删除 {deleted} 个片段", "source": source_name, "deleted": deleted}


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    """删除指定文档片段"""
    rag = await ensure_rag_initialized()
    success = await rag.delete_document(doc_id)
    if not success:
        raise HTTPException(status_code=404, detail="文档不存在或删除失败")
    return {"message": "文档已删除", "doc_id": doc_id}


@router.delete("/all/clear")
async def clear_all_documents():
    """清空所有文档"""
    rag = await ensure_rag_initialized()
    # 通过 ID 逐个删除
    docs = await rag.get_all_documents()
    ids = [d["id"] for d in docs if d.get("id")]
    for doc_id in ids:
        await rag.delete_document(doc_id)
    return {"message": f"已清空 {len(ids)} 个文档片段"}
