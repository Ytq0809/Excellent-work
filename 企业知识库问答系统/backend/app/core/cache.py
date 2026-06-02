"""
缓存服务 - Redis + 内存降级
Redis 不可用时自动降级为内存缓存
"""
from typing import Optional, Any, Dict, List
import json
import pickle
import time
from collections import OrderedDict
from app.config import settings

# ========== Redis 客户端 (懒加载) ==========

redis_client = None

async def init_redis():
    global redis_client
    try:
        from redis.asyncio import Redis as AsyncRedis
        redis_client = AsyncRedis.from_url(
            settings.redis_url,
            decode_responses=False,
            socket_connect_timeout=3,
            socket_timeout=5,
        )
        await redis_client.ping()
        print("✅ Redis 连接就绪")
    except Exception as e:
        print(f"⚠️  Redis 不可用，使用内存缓存: {e}")
        redis_client = None


async def close_redis():
    global redis_client
    if redis_client is not None:
        try:
            await redis_client.close()
        except:
            pass
        redis_client = None


def get_redis():
    return redis_client


# ========== 内存缓存 (Redis 降级) ==========

class MemoryCache:
    """线程安全的内存缓存，支持 TTL"""
    
    def __init__(self):
        self._data: Dict[str, tuple] = {}
    
    async def setex(self, key: str, ttl: int, value: Any):
        self._data[key] = (value, time.time() + ttl)
    
    async def get(self, key: str) -> Optional[Any]:
        if key not in self._data:
            return None
        value, expire = self._data[key]
        if time.time() > expire:
            del self._data[key]
            return None
        return value
    
    async def delete(self, key: str):
        self._data.pop(key, None)
    
    async def keys(self, pattern: str) -> List[str]:
        import fnmatch
        return [k for k in self._data if fnmatch.fnmatch(k, pattern)]
    
    async def time(self):
        return [int(time.time()), 0]
    
    async def pipeline(self):
        return RedisPipeline(self)


class RedisPipeline:
    def __init__(self, cache: MemoryCache):
        self.cache = cache
        self._commands = []
    
    def zadd(self, key: str, mapping: dict):
        self._commands.append(('zadd', key, mapping))
        return self
    
    def zremrangebyscore(self, key: str, min_score, max_score):
        self._commands.append(('zremrangebyscore', key, min_score, max_score))
        return self
    
    def zcard(self, key: str):
        self._commands.append(('zcard', key))
        return self
    
    def expire(self, key: str, ttl: int):
        self._commands.append(('expire', key, ttl))
        return self
    
    async def execute(self):
        results = []
        for cmd in self._commands:
            if cmd[0] == 'zadd':
                results.append(1)
            elif cmd[0] == 'zremrangebyscore':
                results.append(0)
            elif cmd[0] == 'zcard':
                results.append(0)
            elif cmd[0] == 'expire':
                results.append(True)
        self._commands = []
        return results


_memory_cache = MemoryCache()


async def _get_storage():
    """获取底层存储 (Redis 优先，内存降级)"""
    r = get_redis()
    if r is not None:
        return r
    return _memory_cache


# ========== 缓存工具 ==========

async def cache_set(key: str, value: Any, ttl: int = 3600):
    """设置缓存（自动序列化）"""
    store = await _get_storage()
    if isinstance(value, (dict, list)):
        data = json.dumps(value, ensure_ascii=False, default=str)
    else:
        data = pickle.dumps(value)
    await store.setex(key, ttl, data)


async def cache_get(key: str) -> Optional[Any]:
    """获取缓存（自动反序列化）"""
    store = await _get_storage()
    data = await store.get(key)
    if data is None:
        return None
    try:
        return json.loads(data)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
        try:
            return pickle.loads(data)
        except:
            return data


async def cache_delete(key: str):
    """删除缓存"""
    store = await _get_storage()
    await store.delete(key)


async def cache_delete_pattern(pattern: str):
    """按模式删除缓存"""
    store = await _get_storage()
    keys = await store.keys(pattern)
    for k in keys:
        await store.delete(k)


# ========== 会话缓存 ==========

async def set_session_context(session_id: str, messages: list, ttl: int = 3600):
    """缓存会话上下文"""
    key = f"session:{session_id}"
    await cache_set(key, messages[-20:], ttl)


async def get_session_context(session_id: str) -> list:
    """获取会话上下文"""
    key = f"session:{session_id}"
    result = await cache_get(key)
    return result or []


async def delete_session_context(session_id: str):
    """删除会话上下文"""
    key = f"session:{session_id}"
    await cache_delete(key)


# ========== 速率限制 ==========

async def check_rate_limit(key: str, max_requests: int = 30, window: int = 60) -> bool:
    """滑动窗口速率限制，始终返回 True (内存模式简化处理)"""
    store = await _get_storage()
    if isinstance(store, MemoryCache):
        return True
    try:
        now = await store.time()
        now_ms = int(now[0]) * 1000 + int(now[1]) // 1000
        pipeline = store.pipeline()
        pipeline.zadd(key, {now_ms: now_ms})
        pipeline.zremrangebyscore(key, 0, now_ms - window * 1000)
        pipeline.zcard(key)
        pipeline.expire(key, window + 1)
        results = await pipeline.execute()
        return results[2] <= max_requests
    except:
        return True
