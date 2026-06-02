"""
文档解析与分块服务
"""
import os
import hashlib
from typing import List, Optional, Dict, AsyncGenerator
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument
from app.config import settings


class DocumentParser:
    """多格式文档解析"""

    @staticmethod
    async def parse(file_path: str, filename: str) -> str:
        """解析文档为纯文本"""
        ext = os.path.splitext(filename)[1].lower()

        if ext == ".txt":
            return await DocumentParser._parse_txt(file_path)
        elif ext == ".md":
            return await DocumentParser._parse_md(file_path)
        elif ext == ".pdf":
            return await DocumentParser._parse_pdf(file_path)
        elif ext in (".docx", ".doc"):
            return await DocumentParser._parse_docx(file_path)
        elif ext == ".html":
            return await DocumentParser._parse_html(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")

    @staticmethod
    async def _parse_txt(file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    async def _parse_md(file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    async def _parse_pdf(file_path: str) -> str:
        import pypdf
        reader = pypdf.PdfReader(file_path)
        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        return "\n\n".join(texts)

    @staticmethod
    async def _parse_docx(file_path: str) -> str:
        from docx import Document
        doc = Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    @staticmethod
    async def _parse_html(file_path: str) -> str:
        from markdown import markdown
        from bs4 import BeautifulSoup
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            html = f.read()
        soup = BeautifulSoup(html, "html.parser")
        return soup.get_text(separator="\n", strip=True)


class TextChunker:
    """智能文本分块"""

    def __init__(self, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=[
                "\n\n## ", "\n\n### ", "\n\n#### ",
                "\n\n", "\n", "。", "！", "？",
                "；", "，", " ", "",
            ],
        )

    def split(self, text: str, metadata: Optional[Dict] = None) -> List[LCDocument]:
        """分割文本为文档块"""
        if not text.strip():
            return []

        docs = self.splitter.create_documents([text])
        if metadata:
            for doc in docs:
                doc.metadata.update(metadata)

        return docs

    def split_with_pages(self, text: str, pages: List[int],
                         metadata: Optional[Dict] = None) -> List[LCDocument]:
        """按页分割（PDF场景）"""
        page_texts = text.split("\n\n")
        chunks = []
        for i, page_text in enumerate(page_texts):
            if not page_text.strip():
                continue
            page_meta = {**(metadata or {}), "page_number": pages[i] if i < len(pages) else i + 1}
            docs = self.splitter.create_documents([page_text])
            for doc in docs:
                doc.metadata.update(page_meta)
            chunks.extend(docs)
        return chunks
