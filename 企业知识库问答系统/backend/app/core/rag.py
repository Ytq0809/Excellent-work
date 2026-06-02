"""
核心 RAG 引擎
"""
import time
from typing import List, Optional, Dict, Any, AsyncGenerator
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

from app.core.llm import create_llm, embed_query as _embed_query
from app.core.milvus import milvus_service
from app.config import settings


# ========== Prompt 模板 ==========

SYSTEM_PROMPT = """你是一个专业的企业级智能知识库问答助手。
请根据提供的**上下文信息**回答用户的问题。

## 回答要求：
1. 严格基于上下文信息回答，不要编造或臆想任何内容
2. 如果上下文没有足够信息来回答，请明确告知用户并提供可参考的建议
3. 回答需要**引用来源**，在引用内容后标注来源序号
4. 保持回答简洁、专业、有条理
5. 使用中文回答
6. 如果用户问题与知识库内容无关，礼貌地说明并引导用户

## 上下文：
{context}

## 用户问题：{question}

## 回答："""

CONDENSE_QUESTION_PROMPT = """你是问答系统的助手。给定对话历史和用户的最新问题，
如果用户问题需要上下文才能理解，请重写为一个独立的问题。
否则直接返回原问题。

对话历史：
{chat_history}

用户问题：{question}

重写后的独立问题："""


class RAGEngine:
    """RAG 检索增强生成引擎"""

    def __init__(self):
        self.llm = None
        self.embeddings = None
        self.condense_llm = None

    def _ensure_llm(self):
        if self.llm is None:
            self.llm = create_llm()
            self.condense_llm = create_llm(model=settings.LLM_MODEL, temperature=0)

    async def query(
        self,
        question: str,
        knowledge_base_ids: Optional[List[int]] = None,
        chat_history: Optional[List[Dict]] = None,
        top_k: Optional[int] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        执行 RAG 查询
        """
        self._ensure_llm()
        start_time = time.time()

        # Step 1: 问题重写
        refined_question = await self._condense_question(question, chat_history)

        # Step 2: 向量检索
        query_vector = await _embed_query(refined_question)
        k = top_k or settings.TOP_K
        results = await milvus_service.search(
            query_vector=query_vector,
            knowledge_base_ids=knowledge_base_ids,
            top_k=k,
        )

        # Step 3: 重排序 (from services.reranker)
        from app.services.reranker import reranker
        results = await reranker.rerank(refined_question, results, settings.RERANK_TOP_K)

        # Step 4: 组装上下文
        context_parts = []
        source_items = []
        for i, r in enumerate(results):
            context_parts.append(f"【{i + 1}】 {r['chunk_text']}")
            source_items.append({
                "document_id": r["document_id"],
                "content": r["chunk_text"][:200],
                "score": r["score"],
                "page_number": r.get("page_number"),
            })

        context = "\n\n".join(context_parts) if context_parts else "没有找到相关文档。"

        # Step 5: LLM 生成
        prompt = ChatPromptTemplate.from_template(SYSTEM_PROMPT)
        chain = prompt | self.llm | StrOutputParser()

        if stream:
            return self._stream_answer(chain, context, refined_question, source_items)

        answer = await chain.ainvoke({
            "context": context,
            "question": refined_question,
        })

        elapsed = int((time.time() - start_time) * 1000)

        return {
            "answer": answer,
            "sources": source_items,
            "refined_question": refined_question,
            "latency_ms": elapsed,
        }

    async def _stream_answer(self, chain, context, question, sources):
        """流式响应"""
        yield {
            "type": "start",
        }
        async for chunk in chain.astream({"context": context, "question": question}):
            yield {"type": "chunk", "content": chunk}
        yield {"type": "end", "sources": sources}

    async def _condense_question(
        self,
        question: str,
        chat_history: Optional[List[Dict]] = None,
    ) -> str:
        """问题重写"""
        self._ensure_llm()
        if not chat_history:
            return question

        # 只取最近 3 轮历史
        recent = chat_history[-6:]  # 3 user + 3 assistant
        history_text = "\n".join(
            f"{'用户' if m['role'] == 'user' else '助手'}: {m['content']}"
            for m in recent
        )

        prompt = ChatPromptTemplate.from_template(CONDENSE_QUESTION_PROMPT)
        chain = prompt | self.condense_llm | StrOutputParser()
        refined = await chain.ainvoke({
            "chat_history": history_text,
            "question": question,
        })
        return refined.strip() or question


rag_engine = RAGEngine()
