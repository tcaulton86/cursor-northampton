"""HTTP API routes."""

from __future__ import annotations

import csv
import io
from typing import Annotated, Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from app.audit import write_audit
from app.auth import (
    ROLE_ADMIN,
    ROLE_ATTENDEE,
    create_access_token,
    require_admin,
    require_attendee,
    verify_password,
)
from app.csv_import import (
    import_attendees,
    import_referral_codes,
    preview_attendees,
    preview_referral_codes,
)
from app.database import get_db
from app.mapping import free_attendee_code, map_credits, reassign_code
from app.models import AdminUser, Attendee, AuditLog, ReferralCode
from app.schemas import (
    AdminLoginRequest,
    AttendeeLoginRequest,
    AttendeeOut,
    AttendeeReferralResponse,
    AttendeeUpdate,
    AuditLogOut,
    ImportCommitResponse,
    ImportPreviewResponse,
    MappingResult,
    MessageResponse,
    ReassignRequest,
    ReferralCodeOut,
    ReferralCodeUpdate,
    StatsResponse,
    TokenResponse,
)

router = APIRouter()


def _attendee_out(attendee: Attendee) -> AttendeeOut:
    return AttendeeOut.model_validate(attendee)


# ── Auth ─────────────────────────────────────────────────────────────────────


@router.post("/auth/admin/login", response_model=TokenResponse)
def admin_login(body: AdminLoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    email = body.email.lower().strip()
    admin = db.query(AdminUser).filter(AdminUser.email == email).first()
    if not admin or not verify_password(body.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(subject=admin.email, role=ROLE_ADMIN)
    return TokenResponse(access_token=token, role=ROLE_ADMIN, email=admin.email, name="Admin")


@router.post("/auth/attendee/login", response_model=TokenResponse)
def attendee_login(
    body: AttendeeLoginRequest, db: Annotated[Session, Depends(get_db)]
) -> TokenResponse:
    email = body.email.lower().strip()
    attendee = db.query(Attendee).filter(Attendee.email == email).first()
    if not attendee:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No attendee found with that email",
        )
    token = create_access_token(
        subject=attendee.email,
        role=ROLE_ATTENDEE,
        extra={"attendee_id": attendee.id},
    )
    return TokenResponse(
        access_token=token,
        role=ROLE_ATTENDEE,
        email=attendee.email,
        name=attendee.name,
    )


@router.post("/auth/logout", response_model=MessageResponse)
def logout() -> MessageResponse:
    return MessageResponse(message="Logged out")


# ── Attendee portal ──────────────────────────────────────────────────────────


@router.get("/attendee/me", response_model=AttendeeReferralResponse)
def attendee_me(attendee: Annotated[Attendee, Depends(require_attendee)], db: Annotated[Session, Depends(get_db)]) -> AttendeeReferralResponse:
    code = (
        db.query(ReferralCode)
        .filter(ReferralCode.attendee_id == attendee.id)
        .first()
    )
    if not code:
        return AttendeeReferralResponse(
            name=attendee.name,
            email=attendee.email,
            assigned=False,
        )
    return AttendeeReferralResponse(
        name=attendee.name,
        email=attendee.email,
        code=code.code,
        url=code.url,
        status=code.status,
        assigned=True,
    )


# ── Admin stats ──────────────────────────────────────────────────────────────


@router.get("/admin/stats", response_model=StatsResponse)
def admin_stats(
    _: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> StatsResponse:
    total_attendees = db.query(Attendee).count()
    total_codes = db.query(ReferralCode).count()
    assigned = db.query(ReferralCode).filter(ReferralCode.status == "assigned").count()
    remaining = db.query(ReferralCode).filter(
        ReferralCode.status == "available", ReferralCode.attendee_id.is_(None)
    ).count()
    redeemed = db.query(ReferralCode).filter(ReferralCode.status == "redeemed").count()
    mapped_ids = {
        r.attendee_id
        for r in db.query(ReferralCode).filter(ReferralCode.attendee_id.isnot(None)).all()
    }
    unmapped = total_attendees - len(mapped_ids)
    return StatsResponse(
        total_attendees=total_attendees,
        total_referral_credits=total_codes,
        assigned_credits=assigned,
        remaining_credits=remaining,
        redeemed_credits=redeemed,
        unmapped_attendees=unmapped,
    )


# ── CSV import ───────────────────────────────────────────────────────────────


@router.post("/admin/attendees/preview", response_model=ImportPreviewResponse)
async def attendees_preview(
    _: Annotated[AdminUser, Depends(require_admin)],
    file: UploadFile = File(...),
) -> ImportPreviewResponse:
    content = await file.read()
    try:
        result = preview_attendees(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ImportPreviewResponse(**result)


@router.post("/admin/attendees/import", response_model=ImportCommitResponse)
async def attendees_import(
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
) -> ImportCommitResponse:
    content = await file.read()
    try:
        result = import_attendees(db, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    write_audit(
        db,
        actor_email=admin.email,
        action="import",
        entity="attendees",
        detail=result,
    )
    return ImportCommitResponse(**result)


@router.post("/admin/referral-codes/preview", response_model=ImportPreviewResponse)
async def referral_codes_preview(
    _: Annotated[AdminUser, Depends(require_admin)],
    file: UploadFile = File(...),
) -> ImportPreviewResponse:
    content = await file.read()
    try:
        result = preview_referral_codes(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ImportPreviewResponse(**result)


@router.post("/admin/referral-codes/import", response_model=ImportCommitResponse)
async def referral_codes_import(
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
) -> ImportCommitResponse:
    content = await file.read()
    try:
        result = import_referral_codes(db, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    write_audit(
        db,
        actor_email=admin.email,
        action="import",
        entity="referral_codes",
        detail=result,
    )
    return ImportCommitResponse(**result)


# ── Mapping ──────────────────────────────────────────────────────────────────


@router.post("/admin/map-credits", response_model=MappingResult)
def admin_map_credits(
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> MappingResult:
    result = map_credits(db)
    write_audit(
        db,
        actor_email=admin.email,
        action="map_credits",
        entity="referral_codes",
        detail=dict(result),
    )
    return MappingResult(**result)  # type: ignore[arg-type]


@router.post("/admin/reassign", response_model=ReferralCodeOut)
def admin_reassign(
    body: ReassignRequest,
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> ReferralCodeOut:
    try:
        code = reassign_code(db, body.attendee_id, body.referral_code_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    write_audit(
        db,
        actor_email=admin.email,
        action="reassign",
        entity="referral_codes",
        entity_id=code.id,
        detail={"attendee_id": body.attendee_id, "referral_code_id": body.referral_code_id},
    )
    return ReferralCodeOut.model_validate(code)


# ── Attendees CRUD ───────────────────────────────────────────────────────────


@router.get("/admin/attendees", response_model=List[AttendeeOut])
def list_attendees(
    _: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    q: Optional[str] = Query(default=None),
    mapped: Optional[str] = Query(default=None, pattern="^(mapped|unmapped|all)?$"),
) -> List[AttendeeOut]:
    query = db.query(Attendee).options(joinedload(Attendee.referral_code)).order_by(Attendee.name)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter((Attendee.name.ilike(like)) | (Attendee.email.ilike(like)))
    attendees = query.all()
    if mapped == "mapped":
        attendees = [a for a in attendees if a.referral_code is not None]
    elif mapped == "unmapped":
        attendees = [a for a in attendees if a.referral_code is None]
    return [_attendee_out(a) for a in attendees]


@router.patch("/admin/attendees/{attendee_id}", response_model=AttendeeOut)
def update_attendee(
    attendee_id: int,
    body: AttendeeUpdate,
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AttendeeOut:
    attendee = db.query(Attendee).options(joinedload(Attendee.referral_code)).filter(Attendee.id == attendee_id).first()
    if not attendee:
        raise HTTPException(status_code=404, detail="Attendee not found")
    data = body.model_dump(exclude_unset=True)
    if "email" in data and data["email"]:
        data["email"] = data["email"].lower().strip()
        clash = (
            db.query(Attendee)
            .filter(Attendee.email == data["email"], Attendee.id != attendee_id)
            .first()
        )
        if clash:
            raise HTTPException(status_code=400, detail="Email already in use")
    for key, value in data.items():
        setattr(attendee, key, value)
    db.commit()
    db.refresh(attendee)
    write_audit(
        db,
        actor_email=admin.email,
        action="update",
        entity="attendee",
        entity_id=attendee.id,
        detail=data,
    )
    return _attendee_out(attendee)


@router.delete("/admin/attendees/{attendee_id}", response_model=MessageResponse)
def delete_attendee(
    attendee_id: int,
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    attendee = db.query(Attendee).filter(Attendee.id == attendee_id).first()
    if not attendee:
        raise HTTPException(status_code=404, detail="Attendee not found")
    free_attendee_code(db, attendee_id)
    db.delete(attendee)
    db.commit()
    write_audit(
        db,
        actor_email=admin.email,
        action="delete",
        entity="attendee",
        entity_id=attendee_id,
    )
    return MessageResponse(message="Attendee deleted")


# ── Referral codes CRUD ──────────────────────────────────────────────────────


@router.get("/admin/referral-codes", response_model=List[ReferralCodeOut])
def list_referral_codes(
    _: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    status_filter: Optional[str] = Query(default=None, alias="status"),
) -> List[ReferralCodeOut]:
    query = db.query(ReferralCode).order_by(ReferralCode.id)
    if status_filter:
        query = query.filter(ReferralCode.status == status_filter)
    return [ReferralCodeOut.model_validate(c) for c in query.all()]


@router.patch("/admin/referral-codes/{code_id}", response_model=ReferralCodeOut)
def update_referral_code(
    code_id: int,
    body: ReferralCodeUpdate,
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> ReferralCodeOut:
    code = db.query(ReferralCode).filter(ReferralCode.id == code_id).first()
    if not code:
        raise HTTPException(status_code=404, detail="Referral code not found")
    data = body.model_dump(exclude_unset=True)
    if "code" in data and data["code"]:
        clash = (
            db.query(ReferralCode)
            .filter(ReferralCode.code == data["code"], ReferralCode.id != code_id)
            .first()
        )
        if clash:
            raise HTTPException(status_code=400, detail="Code already exists")
    for key, value in data.items():
        setattr(code, key, value)
    db.commit()
    db.refresh(code)
    write_audit(
        db,
        actor_email=admin.email,
        action="update",
        entity="referral_code",
        entity_id=code.id,
        detail=data,
    )
    return ReferralCodeOut.model_validate(code)


@router.delete("/admin/referral-codes/{code_id}", response_model=MessageResponse)
def delete_referral_code(
    code_id: int,
    admin: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    code = db.query(ReferralCode).filter(ReferralCode.id == code_id).first()
    if not code:
        raise HTTPException(status_code=404, detail="Referral code not found")
    db.delete(code)
    db.commit()
    write_audit(
        db,
        actor_email=admin.email,
        action="delete",
        entity="referral_code",
        entity_id=code_id,
    )
    return MessageResponse(message="Referral code deleted")


# ── Export + audit ───────────────────────────────────────────────────────────


@router.get("/admin/export")
def export_mappings(
    _: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> StreamingResponse:
    attendees = (
        db.query(Attendee)
        .options(joinedload(Attendee.referral_code))
        .order_by(Attendee.name)
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["attendee_id", "name", "email", "referral_code", "referral_url", "status"]
    )
    for a in attendees:
        rc = a.referral_code
        writer.writerow(
            [
                a.id,
                a.name,
                a.email,
                rc.code if rc else "",
                rc.url if rc else "",
                rc.status if rc else "unmapped",
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=credit_mappings.csv"},
    )


@router.get("/admin/audit", response_model=List[AuditLogOut])
def list_audit(
    _: Annotated[AdminUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    limit: int = Query(default=100, ge=1, le=500),
) -> List[AuditLogOut]:
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [AuditLogOut.model_validate(r) for r in rows]


@router.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "ok"}
