"""
RAG（检索增强生成）系统核心
支持：流式输出、多轮对话上下文、知识库检索
使用 ChromaDB 原生 ONNX embedding（本地离线）+ DeepSeek API
"""
import os
import json
from typing import List, Optional, Dict, Any, AsyncGenerator
from datetime import datetime

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.utils.logger import setup_logger

logger = setup_logger(__name__)


# ---------------------------------------------------------------------------
# 纯函数工具
# ---------------------------------------------------------------------------

def _build_deepseek_client():
    from openai import OpenAI
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        raise ValueError("OPENAI_API_KEY 未设置")
    return OpenAI(api_key=api_key, base_url="https://api.deepseek.com")


def _get_chroma_collection(persist_dir: str):
    import chromadb
    from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
    client = chromadb.PersistentClient(path=persist_dir)
    ef = ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])
    return client.get_or_create_collection(
        name="knowledge_base",
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )


def _make_splitter():
    return RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        length_function=len,
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
    )


def _build_prompt(question: str, context_docs: List[str], history: Optional[List[Dict]] = None) -> str:
    """构建带上下文的 prompt（支持多轮对话）"""
    context = "\n\n".join(
        [f"[来源 {i+1}] {doc}" for i, doc in enumerate(context_docs)]
    )

    # 多轮对话历史
    history_section = ""
    if history:
        history_lines = []
        for msg in history[-6:]:  # 最近 3 轮
            role = "用户" if msg["role"] == "user" else "助手"
            history_lines.append(f"{role}: {msg['content']}")
        history_section = "\n".join(history_lines)

    parts = ["你是一个专业的客服助手。"]
    parts.append("## 回答要求")
    parts.append("1. 回答的优先级：对话历史 > 知识库上下文 > 自身知识")
    parts.append("2. 如果对话历史中有相关信息（如用户已介绍自己），请先用历史信息回答")
    parts.append("3. 如果历史没有，再使用知识库上下文回答")
    parts.append("4. 知识库上下文也没有时，如实告知用户")
    parts.append("5. 回答简洁、专业、有条理")
    if history_section:
        parts.append(f"")
        parts.append(f"## 对话历史")
        parts.append(history_section)
    parts.append(f"")
    parts.append(f"## 知识库上下文")
    parts.append(context)
    parts.append(f"")
    parts.append(f"## 用户问题")
    parts.append(question)
    parts.append(f"")
    parts.append("## 回答")

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# RAGSystem
# ---------------------------------------------------------------------------

class RAGSystem:
    """RAG 系统管理类（DeepSeek + ChromaDB ONNX）"""

    def __init__(self):
        self._collection = None
        self._splitter = None
        self._model = os.getenv("MODEL_NAME", "deepseek-chat")
        self._persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db")
        self.is_initialized = False

    async def initialize(self):
        """初始化 RAG 系统"""
        try:
            logger.info("初始化 RAG 系统 (DeepSeek + ChromaDB ONNX)")
            self._collection = _get_chroma_collection(self._persist_dir)
            self._splitter = _make_splitter()
            self.is_initialized = True
            logger.info("RAG 系统初始化完成")
        except Exception as e:
            logger.error(f"RAG 初始化失败: {e}")
            raise

    # ----------------------------------------------------------------
    # 文档导入
    # ----------------------------------------------------------------
    async def add_documents(self, documents: List[Document]) -> int:
        if not self.is_initialized:
            raise RuntimeError("RAG 未初始化")
        texts = [d.page_content for d in documents]
        metas = [d.metadata for d in documents]
        split_docs = self._splitter.create_documents(texts, metadatas=metas)
        chunks = [d.page_content for d in split_docs]
        # ChromaDB metadata 限制：值不能为 None，键值必须是 str
        metas_list = []
        for d in split_docs:
            m = {}
            for k, v in d.metadata.items():
                if v is not None and isinstance(v, (str, int, float, bool)):
                    m[k] = v
                elif isinstance(v, list):
                    continue  # 列表不合法
            metas_list.append(m)
        ids = [f"chunk_{i}_{datetime.now().timestamp()}" for i in range(len(chunks))]
        self._collection.add(documents=chunks, metadatas=metas_list, ids=ids)
        logger.info(f"添加 {len(split_docs)} 个文档片段")
        return len(split_docs)

    # ----------------------------------------------------------------
    # 检索
    # ----------------------------------------------------------------
    def _retrieve(self, question: str, top_k: int = 3) -> Dict:
        """检索相关文档"""
        results = self._collection.query(
            query_texts=[question],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        return {
            "docs": results["documents"][0] if results["documents"] else [],
            "metas": results["metadatas"][0] if results["metadatas"] else [],
            "dists": results["distances"][0] if results["distances"] else [],
        }

    # ----------------------------------------------------------------
    # 查询（非流式）
    # ----------------------------------------------------------------
    async def query(
        self,
        question: str,
        session_id: Optional[str] = None,
        history: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """查询 RAG 系统（非流式）"""
        if not self.is_initialized:
            raise RuntimeError("RAG 未初始化")

        retrieved = self._retrieve(question)
        docs = retrieved["docs"]
        metas = retrieved["metas"]
        dists = retrieved["dists"]

        if docs:
            prompt = _build_prompt(question, docs, history)
            client = _build_deepseek_client()
            resp = client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=800,
            )
            answer = resp.choices[0].message.content
        else:
            answer = "知识库中未找到相关信息，请尝试其他问题。"

        sources = []
        for i, doc in enumerate(docs):
            sources.append({
                "content": doc[:200] + "..." if len(doc) > 200 else doc,
                "metadata": metas[i] if i < len(metas) else {},
                "score": f"{1-dists[i]:.2f}" if i < len(dists) else "N/A",
            })

        return {
            "answer": answer,
            "question": question,
            "session_id": session_id,
            "sources": sources,
            "model": self._model,
            "timestamp": datetime.now().isoformat(),
        }

    # ----------------------------------------------------------------
    # 流式查询
    # ----------------------------------------------------------------
    async def query_stream(
        self,
        question: str,
        session_id: Optional[str] = None,
        history: Optional[List[Dict]] = None,
    ) -> AsyncGenerator[str, None]:
        """流式查询 RAG 系统，逐 chunk 产出 SSE 格式数据"""
        if not self.is_initialized:
            raise RuntimeError("RAG 未初始化")

        retrieved = self._retrieve(question)
        docs = retrieved["docs"]
        metas = retrieved["metas"]
        dists = retrieved["dists"]

        # 先发 sources
        sources = []
        for i, doc in enumerate(docs):
            sources.append({
                "content": doc[:200] + "..." if len(doc) > 200 else doc,
                "metadata": metas[i] if i < len(metas) else {},
                "score": f"{1-dists[i]:.2f}" if i < len(dists) else "N/A",
            })
        yield json.dumps({"type": "sources", "data": sources}) + "\n"

        if not docs:
            yield json.dumps({"type": "answer", "data": "知识库中未找到相关信息，请尝试其他问题。"}) + "\n"
            return

        # 流式调用 DeepSeek
        prompt = _build_prompt(question, docs, history)
        client = _build_deepseek_client()
        stream = client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=800,
            stream=True,
        )

        for chunk in stream:
            delta = chunk.choices[0].delta
            content = delta.content or ""
            if content:
                yield json.dumps({"type": "answer", "data": content}) + "\n"

        yield json.dumps({"type": "done", "data": ""}) + "\n"

    # ----------------------------------------------------------------
    # 工具方法
    # ----------------------------------------------------------------
    async def get_document_count(self) -> int:
        if not self.is_initialized or self._collection is None:
            return 0
        try:
            return self._collection.count()
        except:
            return 0

    async def get_all_documents(self) -> List[Dict[str, Any]]:
        if not self.is_initialized or self._collection is None:
            return []
        try:
            results = self._collection.get(include=["documents", "metadatas"])
            docs = []
            for i, doc in enumerate(results.get("documents", [])):
                meta = {}
                if results.get("metadatas"):
                    meta = results["metadatas"][i] or {}
                docs.append({
                    "id": results.get("ids", [""])[i] if results.get("ids") else "",
                    "content": doc[:200] + "..." if doc and len(doc) > 200 else doc,
                    "metadata": meta,
                })
            return docs
        except:
            return []

    async def delete_document(self, doc_id: str) -> bool:
        if not self.is_initialized or self._collection is None:
            return False
        try:
            self._collection.delete(ids=[doc_id])
            return True
        except:
            return False

    async def get_document_sources(self) -> List[Dict[str, Any]]:
        """按原始文件名聚合文档列表（文档级别管理）"""
        if not self.is_initialized or self._collection is None:
            return []
        try:
            results = self._collection.get(include=["metadatas"])
            sources = {}
            for i, meta in enumerate(results.get("metadatas", [])):
                if not meta:
                    continue
                source = meta.get("source", "unknown")
                doc_type = meta.get("type", "unknown")
                key = f"{source}::{doc_type}"
                if key not in sources:
                    sources[key] = {
                        "source": source,
                        "type": doc_type,
                        "chunk_ids": [],
                        "chunk_count": 0,
                    }
                sources[key]["chunk_ids"].append(results["ids"][i])
                sources[key]["chunk_count"] += 1
            return list(sources.values())
        except Exception as e:
            logger.warning(f"获取文档来源失败: {e}")
            return []

    async def delete_by_source(self, source_name: str) -> int:
        """按原始文件名删除所有相关 chunk"""
        if not self.is_initialized or self._collection is None:
            return 0
        try:
            results = self._collection.get(include=["metadatas"])
            to_delete = []
            for i, meta in enumerate(results.get("metadatas", [])):
                if meta and meta.get("source") == source_name:
                    to_delete.append(results["ids"][i])
            if to_delete:
                self._collection.delete(ids=to_delete)
                logger.info(f"按来源删除 {len(to_delete)} 个 chunk: {source_name}")
            return len(to_delete)
        except Exception as e:
            logger.warning(f"按来源删除失败: {e}")
            return 0

    async def cleanup(self):
        logger.info("清理 RAG 系统资源")
        self.is_initialized = False

    @property
    def model_name(self) -> str:
        return self._model
