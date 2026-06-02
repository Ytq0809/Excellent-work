"""
文档解析器：支持 PDF / TXT / MD / DOCX
"""
import os
from typing import List, Optional
from langchain_core.documents import Document
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


def parse_file(file_path: str, filename: Optional[str] = None) -> List[Document]:
    """
    解析文件为 Document 列表
    自动根据扩展名选择解析器，返回包含页码/行号元数据的 Document
    """
    ext = os.path.splitext(file_path)[1].lower()
    name = filename or os.path.basename(file_path)
    logger.info(f"解析文件: {name} (类型: {ext})")

    parsers = {
        ".txt": _parse_text,
        ".md": _parse_text,
        ".pdf": _parse_pdf,
        ".docx": _parse_docx,
    }

    parser = parsers.get(ext)
    if not parser:
        raise ValueError(f"不支持的文件格式: {ext}")

    docs = parser(file_path, name)
    logger.info(f"解析完成: {len(docs)} 个文档片段")
    return docs


def _parse_text(file_path: str, source: str) -> List[Document]:
    """解析纯文本 / Markdown 文件"""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    # 按段落分割，追踪来源
    paragraphs = content.split("\n\n")
    docs = []
    for i, para in enumerate(paragraphs):
        para = para.strip()
        if not para:
            continue
        docs.append(Document(
            page_content=para,
            metadata={
                "source": source,
                "type": "text",
                "paragraph": i + 1,
                
            },
        ))

    if not docs:
        docs.append(Document(page_content=content, metadata={"source": source, "type": "text"}))
    return docs


def _parse_pdf(file_path: str, source: str) -> List[Document]:
    """解析 PDF 文件（含页码追踪）"""
    docs = []

    # 尝试 pymupdf (最快, 中文支持好)
    try:
        import fitz
        with fitz.open(file_path) as pdf:
            for page_num in range(len(pdf)):
                page = pdf[page_num]
                text = page.get_text().strip()
                if text:
                    docs.append(Document(
                        page_content=text,
                        metadata={
                            "source": source,
                            "type": "pdf",
                            "page": page_num + 1,
                            "total_pages": len(pdf),
                        },
                    ))
        logger.info(f"  pymupdf 解析: {len(docs)} 页")
        return docs
    except ImportError:
        logger.info("  pymupdf 未安装，尝试 pypdf...")

    # 回退 pypdf
    try:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        for i, page in enumerate(reader.pages):
            text = page.extract_text().strip()
            if text:
                docs.append(Document(
                    page_content=text,
                    metadata={
                        "source": source,
                        "type": "pdf",
                        "page": i + 1,
                        "total_pages": len(reader.pages),
                    },
                ))
        logger.info(f"  pypdf 解析: {len(docs)} 页")
        return docs
    except ImportError:
        logger.warning("  PDF 解析库未安装")

    # 最后回退：二进制读取 + 简单提取
    with open(file_path, "rb") as f:
        raw = f.read()
    # 提取文本块（简单方法）
    text = raw.decode("utf-8", errors="replace")
    docs.append(Document(
        page_content=text,
        metadata={"source": source, "type": "pdf_raw", },
    ))
    return docs


def _parse_docx(file_path: str, source: str) -> List[Document]:
    """解析 DOCX 文件"""
    try:
        from docx import Document as DocxDocument
        docx = DocxDocument(file_path)
        content = "\n".join([p.text for p in docx.paragraphs if p.text.strip()])
        return [Document(
            page_content=content,
            metadata={"source": source, "type": "docx"},
        )]
    except ImportError:
        logger.warning("  python-docx 未安装，回退为文本读取")
        return _parse_text(file_path, source)
