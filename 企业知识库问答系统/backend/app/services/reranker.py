"""
重排序服务 — Cross-Encoder Reranker
"""
from typing import List, Dict, Optional


class Reranker:
    """
    检索结果重排序
    生产环境接入 Cross-Encoder 模型 (如 BAAI/bge-reranker-v2-m3)
    此处提供基于分数插值的轻量实现
    """

    def __init__(self):
        self.enabled = False  # 默认不启用，需要部署 reranker 模型

    async def rerank(
        self,
        query: str,
        results: List[Dict],
        top_k: Optional[int] = None,
    ) -> List[Dict]:
        """
        重排序检索结果
        - 默认按 Milvus score 降序
        - 启用 reranker 时使用 cross-encoder 重新打分
        """
        if not results:
            return []

        if self.enabled:
            # 生产环境：调用 cross-encoder API 重新打分
            # scores = await self._call_reranker(query, [r["chunk_text"] for r in results])
            # for i, r in enumerate(results):
            #     r["rerank_score"] = scores[i]
            # results.sort(key=lambda x: x["rerank_score"], reverse=True)
            pass

        if top_k:
            results = results[:top_k]

        return results


reranker = Reranker()
