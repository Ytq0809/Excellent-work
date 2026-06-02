"""
LLM 适配层 — Chat (OpenAI/DeepSeek) + 本地 TF-IDF Embedding
由于 HuggingFace 不可达，使用 sklearn TfidfVectorizer 做本地向量化
"""
from typing import Optional, AsyncGenerator, List
from langchain_openai import ChatOpenAI
from app.config import settings

# 本地 embedding（懒加载）
_tfidf_vectorizer = None
_tfidf_matrix_pool = []  # 累积已索引的文本，用于 fit


def create_llm(**kwargs) -> ChatOpenAI:
    """创建 LLM 实例（统一入口）"""
    params = {
        "model": kwargs.get("model", settings.LLM_MODEL),
        "temperature": kwargs.get("temperature", settings.LLM_TEMPERATURE),
        "max_tokens": kwargs.get("max_tokens", settings.LLM_MAX_TOKENS),
        "openai_api_key": settings.OPENAI_API_KEY,
        "timeout": 60,
    }

    if settings.OPENAI_API_BASE:
        params["openai_api_base"] = settings.OPENAI_API_BASE
    if settings.LLM_PROVIDER == "deepseek":
        params["openai_api_base"] = params.get("openai_api_base") or "https://api.deepseek.com"

    return ChatOpenAI(**params)


def _get_vectorizer():
    """获取/初始化 TF-IDF 向量化器"""
    global _tfidf_vectorizer
    if _tfidf_vectorizer is None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        _tfidf_vectorizer = TfidfVectorizer(
            max_features=384,  # 固定维度 384
            ngram_range=(1, 2),
            analyzer="word",
            token_pattern=r"(?u)\b\w+\b",
        )
    return _tfidf_vectorizer


def _fit_vectorizer(texts: List[str]):
    """用文本集合拟合向量化器（文档插入时调用）"""
    vec = _get_vectorizer()
    if not hasattr(vec, "vocabulary_"):
        vec.fit(texts)


async def embed_documents(texts: List[str]) -> List[List[float]]:
    """批量文本向量化"""
    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = _get_vectorizer()
    if not hasattr(vec, "vocabulary_"):
        vec.fit(texts)
    _tfidf_matrix_pool.extend(texts)
    result = vec.transform(texts).toarray()
    return result.tolist()


async def embed_query(text: str) -> List[float]:
    """单条查询向量化"""
    vec = _get_vectorizer()
    if not hasattr(vec, "vocabulary_"):
        vec.fit(["默认文档占位符", "系统初始化", text])
    result = vec.transform([text]).toarray()
    return result[0].tolist()


# ========== LLM 调用封装 ==========

async def llm_generate(
    messages: list,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
) -> str:
    """调用 LLM 生成"""
    llm = create_llm(model=model or settings.LLM_MODEL, temperature=temperature)
    result = await llm.ainvoke(messages)
    return result.content


async def llm_generate_stream(
    messages: list,
    model: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """流式生成"""
    llm = create_llm(model=model or settings.LLM_MODEL, streaming=True)
    async for chunk in llm.astream(messages):
        yield chunk.content
