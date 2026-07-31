"""SQLAlchemy engine and session management."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    if settings.database_url:
        return create_engine(
            settings.database_url,
            pool_pre_ping=True,
            poolclass=NullPool,
        )

    if settings.is_vercel:
        raise RuntimeError("SQLite is not allowed on Vercel; configure a Postgres URL.")

    db_path = Path(__file__).resolve().parent.parent / "local.db"
    return create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables idempotently."""
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
