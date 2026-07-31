"""Authentication helpers and FastAPI dependencies."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import AdminUser, Attendee

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)

ROLE_ADMIN = "admin"
ROLE_ATTENDEE = "attendee"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(
    *, subject: str, role: str, extra: Optional[Dict[str, Any]] = None
) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expire_hours)
    payload: Dict[str, Any] = {"sub": subject, "role": role, "exp": expire}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc


def seed_admin_if_needed(db: Session) -> None:
    settings = get_settings()
    existing = db.query(AdminUser).filter(AdminUser.email == settings.admin_email).first()
    if existing:
        return
    if db.query(AdminUser).count() > 0:
        return
    admin = AdminUser(
        email=settings.admin_email,
        password_hash=hash_password(settings.admin_password),
    )
    db.add(admin)
    db.commit()


def _credentials_token(
    credentials: Optional[HTTPAuthorizationCredentials],
) -> str:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return credentials.credentials


def get_current_claims(
    credentials: Annotated[
        Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)
    ],
) -> Dict[str, Any]:
    token = _credentials_token(credentials)
    return decode_token(token)


def require_admin(
    claims: Annotated[Dict[str, Any], Depends(get_current_claims)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminUser:
    if claims.get("role") != ROLE_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    email = (claims.get("sub") or "").lower()
    admin = db.query(AdminUser).filter(AdminUser.email == email).first()
    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin not found")
    return admin


def require_attendee(
    claims: Annotated[Dict[str, Any], Depends(get_current_claims)],
    db: Annotated[Session, Depends(get_db)],
) -> Attendee:
    if claims.get("role") != ROLE_ATTENDEE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Attendee access required")
    email = (claims.get("sub") or "").lower()
    attendee = db.query(Attendee).filter(Attendee.email == email).first()
    if not attendee:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Attendee not found")
    return attendee
