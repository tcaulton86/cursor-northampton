"""Application configuration and database URL resolution."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import List, Optional
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse


DB_URL_ENV_KEYS = (
    "DATABASE_URL",
    "POSTGRES_URL",
    "DATABASE_URL_UNPOOLED",
    "POSTGRES_URL_NON_POOLING",
    "POSTGRES_PRISMA_URL",
)


def _first_nonempty(*keys: str) -> Optional[str]:
    for key in keys:
        value = os.getenv(key, "").strip()
        if value:
            return value
    return None


def normalize_database_url(raw: str) -> str:
    """Normalize postgres:// / postgresql:// to SQLAlchemy psycopg2 form."""
    url = raw.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://") and "+psycopg2" not in url.split("://", 1)[0]:
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]

    parsed = urlparse(url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    if "sslmode" not in query and parsed.scheme.startswith("postgresql"):
        query["sslmode"] = ["require"]
    new_query = urlencode({k: v[0] if len(v) == 1 else v for k, v in query.items()}, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


def resolve_database_url() -> Optional[str]:
    raw = _first_nonempty(*DB_URL_ENV_KEYS)
    if not raw:
        return None
    return normalize_database_url(raw)


def is_vercel() -> bool:
    return bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))


class Settings:
    def __init__(self) -> None:
        self.database_url = resolve_database_url()
        self.jwt_secret = os.getenv("JWT_SECRET", "dev-insecure-secret-change-me")
        self.jwt_algorithm = "HS256"
        self.jwt_expire_hours = int(os.getenv("JWT_EXPIRE_HOURS", "72"))
        self.admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com").strip().lower()
        self.admin_password = os.getenv("ADMIN_PASSWORD", "changeme")
        origins = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
        self.frontend_origins: List[str] = [o.strip() for o in origins.split(",") if o.strip()]
        self.is_vercel = is_vercel()

        if self.is_vercel and not self.database_url:
            raise RuntimeError(
                "No Postgres URL found on Vercel. Attach Neon via Vercel Storage "
                "or set DATABASE_URL / POSTGRES_URL."
            )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
