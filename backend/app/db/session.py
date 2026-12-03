from collections.abc import Generator
from functools import lru_cache

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings


@lru_cache
def get_engine(database_url: str) -> Engine:
    """Verilen veritabanı URL'si için önbelleğe alınmış SQLAlchemy Engine döndürür."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )


@lru_cache
def get_session_factory(database_url: str) -> sessionmaker[Session]:
    """Verilen veritabanı URL'si için sessionmaker döndürür."""
    return sessionmaker(
        bind=get_engine(database_url),
        autocommit=False,
        autoflush=False,
        class_=Session,
    )


def get_db(settings: Settings = Depends(get_settings)) -> Generator[Session, None, None]:
    """FastAPI bağımlılığı olarak veritabanı oturumu sağlar."""
    session_factory = get_session_factory(settings.database_url)
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
