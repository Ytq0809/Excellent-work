"""
向量数据库 - Milvus + 内存降级
Milvus 不可用时自动降级为内存向量存储
"""
import time
import math
from typing import List, Optional, Dict, Any, Tuple
from app.config import settings


# ========== 内存向量存储降级 ==========

class MemoryVectorStore:
    """内存向量存储（Milvus 降级方案）"""
    
    def __init__(self):
        self._data: List[Dict] = []
        self._id_counter = 1
    
    async def insert(
        self,
        vectors: List[List[float]],
        texts: List[str],
        document_ids: List[int],
        kb_ids: List[int],
        chunk_indices: List[int],
        page_numbers: Optional[List[int]] = None,
        metadata_list: Optional[List[Dict]] = None,
    ) -> List[int]:
        ids = []
        for i in range(len(texts)):
            ids.append(self._id_counter)
            self._data.append({
                "id": self._id_counter,
                "vector": vectors[i],
                "chunk_text": texts[i],
                "document_id": document_ids[i],
                "knowledge_base_id": kb_ids[i],
                "chunk_index": chunk_indices[i],
                "page_number": (page_numbers or [0] * len(texts))[i],
                "metadata": (metadata_list or [{}] * len(texts))[i],
            })
            self._id_counter += 1
        return ids
    
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0
        return dot / (norm_a * norm_b)
    
    async def search(
        self,
        query_vector: List[float],
        knowledge_base_ids: Optional[List[int]] = None,
        top_k: int = 5,
    ) -> List[Dict]:
        candidates = self._data
        if knowledge_base_ids:
            kb_set = set(knowledge_base_ids)
            candidates = [d for d in candidates if d["knowledge_base_id"] in kb_set]
        
        scored = []
        for d in candidates:
            score = self._cosine_similarity(query_vector, d["vector"])
            scored.append((score, d))
        
        scored.sort(key=lambda x: x[0], reverse=True)
        
        results = []
        for score, d in scored[:top_k]:
            results.append({
                "id": d["id"],
                "score": score,
                "chunk_text": d["chunk_text"],
                "document_id": d["document_id"],
                "knowledge_base_id": d["knowledge_base_id"],
                "page_number": d["page_number"],
                "metadata": d["metadata"],
            })
        return results
    
    async def delete_by_document(self, document_id: int):
        self._data = [d for d in self._data if d["document_id"] != document_id]
    
    async def delete_by_knowledge_base(self, kb_id: int):
        self._data = [d for d in self._data if d["knowledge_base_id"] != kb_id]
    
    async def get_count(self, knowledge_base_id: Optional[int] = None) -> int:
        if knowledge_base_id is None:
            return len(self._data)
        return sum(1 for d in self._data if d["knowledge_base_id"] == knowledge_base_id)


# ========== Milvus 服务 ==========

class MilvusService:
    """向量数据库服务，优先连接 Milvus，失败时降级为内存"""

    def __init__(self):
        self._backend = None  # Milvus Collection 或 MemoryVectorStore
        self._is_milvus = False

    async def connect(self):
        """尝试连接 Milvus，失败时使用内存降级"""
        try:
            from pymilvus import (
                connections, Collection, CollectionSchema, FieldSchema,
                DataType, utility
            )
            connections.connect(
                alias=settings.MILVUS_ALIAS,
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT,
                timeout=5,
            )
            await self._ensure_milvus_collection()
            self._is_milvus = True
            print("✅ Milvus 连接就绪")
        except Exception as e:
            print(f"⚠️  Milvus 不可用，使用内存向量存储: {e}")
            self._backend = MemoryVectorStore()
            self._is_milvus = False

    async def _ensure_milvus_collection(self):
        from pymilvus import connections, Collection, CollectionSchema, FieldSchema, DataType, utility
        collection_name = settings.MILVUS_COLLECTION
        
        if utility.has_collection(collection_name):
            self._backend = Collection(collection_name)
            self._backend.load()
            return
        
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=settings.EMBEDDING_DIM),
            FieldSchema(name="chunk_text", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="document_id", dtype=DataType.INT64),
            FieldSchema(name="knowledge_base_id", dtype=DataType.INT64),
            FieldSchema(name="chunk_index", dtype=DataType.INT32),
            FieldSchema(name="page_number", dtype=DataType.INT32),
            FieldSchema(name="metadata", dtype=DataType.JSON),
        ]
        schema = CollectionSchema(fields, description="知识库文档分块向量")
        self._backend = Collection(collection_name, schema)
        index_params = {"metric_type": "IP", "index_type": "IVF_FLAT", "params": {"nlist": 1024}}
        self._backend.create_index("vector", index_params)
        self._backend.load()

    async def insert(self, vectors, texts, document_ids, kb_ids, chunk_indices,
                     page_numbers=None, metadata_list=None):
        if self._is_milvus:
            from pymilvus import Collection
            col: Collection = self._backend
            if page_numbers is None:
                page_numbers = [0] * len(texts)
            if metadata_list is None:
                metadata_list = [{}] * len(texts)
            entities = [vectors, texts, document_ids, kb_ids, chunk_indices, page_numbers, metadata_list]
            result = col.insert(entities)
            col.flush()
            return result.primary_keys
        else:
            return await self._backend.insert(
                vectors, texts, document_ids, kb_ids, chunk_indices,
                page_numbers, metadata_list
            )

    async def search(self, query_vector, knowledge_base_ids=None, top_k=5):
        if self._is_milvus:
            from pymilvus import Collection
            col: Collection = self._backend
            search_params = {"metric_type": "IP", "params": {"nprobe": 16}}
            expr = None
            if knowledge_base_ids:
                ids_str = ", ".join(str(kid) for kid in knowledge_base_ids)
                expr = f"knowledge_base_id in [{ids_str}]"
            results = col.search(
                data=[query_vector],
                anns_field="vector",
                param=search_params,
                limit=top_k,
                expr=expr,
                output_fields=["chunk_text", "document_id", "knowledge_base_id",
                               "chunk_index", "page_number", "metadata"],
            )
            hits = []
            for hit in results[0]:
                hits.append({
                    "id": hit.id,
                    "score": hit.score,
                    "chunk_text": hit.entity.get("chunk_text"),
                    "document_id": hit.entity.get("document_id"),
                    "knowledge_base_id": hit.entity.get("knowledge_base_id"),
                    "page_number": hit.entity.get("page_number"),
                    "metadata": hit.entity.get("metadata"),
                })
            return hits
        else:
            return await self._backend.search(query_vector, knowledge_base_ids, top_k)

    async def delete_by_document(self, document_id: int):
        if self._is_milvus:
            from pymilvus import Collection
            col: Collection = self._backend
            col.delete(f"document_id == {document_id}")
        else:
            await self._backend.delete_by_document(document_id)

    async def delete_by_knowledge_base(self, kb_id: int):
        if self._is_milvus:
            from pymilvus import Collection
            col: Collection = self._backend
            col.delete(f"knowledge_base_id == {kb_id}")
        else:
            await self._backend.delete_by_knowledge_base(kb_id)

    async def get_count(self, knowledge_base_id=None):
        if self._is_milvus:
            from pymilvus import Collection
            col: Collection = self._backend
            col.flush()
            expr = f"knowledge_base_id == {knowledge_base_id}" if knowledge_base_id else ""
            return col.query(expr=expr, output_fields=["count(*)"])[0]["count(*)"]
        else:
            return await self._backend.get_count(knowledge_base_id)

    async def close(self):
        if self._is_milvus:
            try:
                from pymilvus import connections
                connections.disconnect(settings.MILVUS_ALIAS)
            except:
                pass
        self._backend = None


# 全局单例
milvus_service = MilvusService()
