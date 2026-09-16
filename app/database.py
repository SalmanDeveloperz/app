from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# pool_size/max_overflow kept modest on purpose: free-tier Postgres instances
# (Neon, Supabase, Render) cap total connections around 20-100. Raise these
# only alongside a real, paid database plan. These options don't apply to
# SQLite's pool, so they're only passed for server databases (Postgres/MySQL) -
# this keeps `DATABASE_URL=sqlite+aiosqlite:///./dev.db` usable for quick
# local smoke tests without a real server running.
_engine_kwargs = {"pool_pre_ping": True}
if not settings.database_url.startswith("sqlite"):
    _engine_kwargs.update(pool_size=5, max_overflow=10, pool_recycle=1800)

engine = create_async_engine(settings.database_url, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
