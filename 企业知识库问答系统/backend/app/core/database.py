"""
数据库连接与会话管理（懒加载）
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import create_engine
from app.config import settings
from app.models import Base

# 这些在首次使用前通过 init_db() 初始化
async_engine = None
AsyncSessionLocal = None
sync_engine = None


def _ensure_engine():
    """确保异步引擎已初始化（懒加载）"""
    global async_engine, AsyncSessionLocal
    if async_engine is None:
        try:
            async_engine = create_async_engine(
                settings.db_url,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
                echo=settings.DEBUG,
            )
            AsyncSessionLocal = async_sessionmaker(
                async_engine, class_=AsyncSession, expire_on_commit=False
            )
        except Exception as e:
            print(f"⚠️  数据库引擎初始化失败: {e}")
            async_engine = None
            AsyncSessionLocal = None


def _ensure_sync():
    """确保同步引擎已初始化（懒加载）"""
    global sync_engine
    if sync_engine is None:
        try:
            sync_engine = create_engine(
                settings.db_url_sync,
                pool_size=5,
                echo=settings.DEBUG,
            )
        except Exception as e:
            print(f"⚠️  同步数据库引擎初始化失败: {e}")
            sync_engine = None


async def get_db() -> AsyncSession:
    """FastAPI 依赖注入：获取数据库会话"""
    _ensure_engine()
    if AsyncSessionLocal is None:
        raise RuntimeError("数据库引擎未就绪，请检查数据库配置")
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """创建所有表"""
    _ensure_engine()
    if async_engine is None:
        print("⚠️  跳过数据库初始化（引擎未就绪）")
        return
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("✅ 数据库表创建完成")
    except Exception as e:
        print(f"⚠️  数据库表创建失败 (不影响启动): {e}")


async def close_db():
    """关闭数据库连接"""
    global async_engine
    if async_engine is not None:
        await async_engine.dispose()
        async_engine = None
