"""
Database connection and session management for the Urban Civic Issue Prioritization System.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import create_engine, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .config import get_settings
from .models.base import SQLAlchemyBase

settings = get_settings()

# Synchronous database engine and session
sync_engine = create_engine(
    settings.database.url,
    echo=settings.database.echo,
    pool_size=settings.database.pool_size,
    max_overflow=settings.database.max_overflow,
    pool_timeout=settings.database.pool_timeout,
    # Enable PostGIS extension
    connect_args={"options": "-c timezone=utc"},
)

SyncSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=sync_engine,
)

# Asynchronous database engine and session (for async services)
async_database_url = settings.database.url.replace("postgresql://", "postgresql+asyncpg://")

async_engine = create_async_engine(
    async_database_url,
    echo=settings.database.echo,
    pool_size=settings.database.pool_size,
    max_overflow=settings.database.max_overflow,
    pool_timeout=settings.database.pool_timeout,
    # Enable PostGIS extension
    connect_args={"server_settings": {"timezone": "utc"}},
)

AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


def get_sync_db() -> Session:
    """Get synchronous database session."""
    db = SyncSessionLocal()
    try:
        return db
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """Get asynchronous database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


@asynccontextmanager
async def get_async_db_context() -> AsyncGenerator[AsyncSession, None]:
    """Get asynchronous database session as context manager."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def create_tables():
    """Create all database tables."""
    SQLAlchemyBase.metadata.create_all(bind=sync_engine)


async def create_tables_async():
    """Create all database tables asynchronously."""
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLAlchemyBase.metadata.create_all)


def drop_tables():
    """Drop all database tables."""
    SQLAlchemyBase.metadata.drop_all(bind=sync_engine)


async def drop_tables_async():
    """Drop all database tables asynchronously."""
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLAlchemyBase.metadata.drop_all)


# Database health check
def check_database_health() -> bool:
    """Check if database is healthy."""
    try:
        with sync_engine.connect() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


async def check_database_health_async() -> bool:
    """Check if database is healthy asynchronously."""
    try:
        async with async_engine.begin() as conn:
            await conn.execute("SELECT 1")
        return True
    except Exception:
        return False


# Event listeners for database optimization
@event.listens_for(sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Set SQLite pragmas for better performance (if using SQLite)."""
    if "sqlite" in settings.database.url:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA cache_size=1000")
        cursor.execute("PRAGMA temp_store=MEMORY")
        cursor.close()


@event.listens_for(sync_engine, "connect")
def set_postgresql_settings(dbapi_connection, connection_record):
    """Set PostgreSQL settings for better performance."""
    if "postgresql" in settings.database.url:
        cursor = dbapi_connection.cursor()
        # Enable PostGIS extension if not already enabled
        cursor.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        cursor.execute("CREATE EXTENSION IF NOT EXISTS postgis_topology;")
        cursor.close()


# Database migration utilities
class DatabaseManager:
    """Database management utilities."""

    def __init__(self):
        self.sync_engine = sync_engine
        self.async_engine = async_engine

    def init_db(self):
        """Initialize database with tables and extensions."""
        create_tables()

    async def init_db_async(self):
        """Initialize database with tables and extensions asynchronously."""
        await create_tables_async()

    def reset_db(self):
        """Reset database by dropping and recreating all tables."""
        drop_tables()
        create_tables()

    async def reset_db_async(self):
        """Reset database by dropping and recreating all tables asynchronously."""
        await drop_tables_async()
        await create_tables_async()

    def get_table_info(self):
        """Get information about database tables."""
        inspector = create_engine(settings.database.url).inspect()
        tables = {}
        for table_name in inspector.get_table_names():
            columns = inspector.get_columns(table_name)
            tables[table_name] = {
                "columns": [col["name"] for col in columns],
                "column_info": columns,
            }
        return tables


# Global database manager instance
db_manager = DatabaseManager()