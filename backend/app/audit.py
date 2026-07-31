"""Audit log helpers."""

from __future__ import annotations

from typing import Any, Dict, Optional, Union

from sqlalchemy.orm import Session

from app.models import AuditLog


def write_audit(
    db: Session,
    *,
    actor_email: str,
    action: str,
    entity: str,
    entity_id: Optional[Union[str, int]] = None,
    detail: Optional[Dict[str, Any]] = None,
    commit: bool = True,
) -> AuditLog:
    entry = AuditLog(
        actor_email=actor_email,
        action=action,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else None,
        detail=detail,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry
