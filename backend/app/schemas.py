"""Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str


class AttendeeLoginRequest(BaseModel):
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    email: str
    name: Optional[str] = None


class MessageResponse(BaseModel):
    message: str


class AttendeeReferralResponse(BaseModel):
    name: str
    email: str
    code: Optional[str] = None
    url: Optional[str] = None
    status: Optional[str] = None
    assigned: bool = False


class StatsResponse(BaseModel):
    total_attendees: int
    total_referral_credits: int
    assigned_credits: int
    remaining_credits: int
    redeemed_credits: int
    unmapped_attendees: int


class ReferralCodeOut(BaseModel):
    id: int
    code: str
    url: str
    status: str
    attendee_id: Optional[int] = None
    assigned_at: Optional[datetime] = None
    redeemed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AttendeeOut(BaseModel):
    id: int
    guest_id: Optional[str] = None
    name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: str
    phone: Optional[str] = None
    approval_status: Optional[str] = None
    checked_in_at: Optional[str] = None
    ticket_name: Optional[str] = None
    linkedin: Optional[str] = None
    source: Optional[str] = None
    referral_code: Optional[ReferralCodeOut] = None
    created_at: Optional[datetime] = None
    imported_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AttendeeUpdate(BaseModel):
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    approval_status: Optional[str] = None
    ticket_name: Optional[str] = None
    linkedin: Optional[str] = None
    source: Optional[str] = None


class ReferralCodeUpdate(BaseModel):
    code: Optional[str] = None
    url: Optional[str] = None
    status: Optional[str] = Field(default=None, pattern="^(available|assigned|redeemed)$")


class ReassignRequest(BaseModel):
    attendee_id: int
    referral_code_id: int


class MappingResult(BaseModel):
    assigned: int
    skipped_already_mapped: int
    unmapped_attendees: int
    unused_codes: int
    message: str


class ImportPreviewRow(BaseModel):
    row_number: int
    data: Dict[str, Any]
    valid: bool
    errors: List[str] = []
    action: Optional[str] = None


class ImportPreviewResponse(BaseModel):
    total_rows: int
    valid_rows: int
    invalid_rows: int
    rows: List[ImportPreviewRow]


class ImportCommitResponse(BaseModel):
    imported: int
    updated: int
    skipped: int
    errors: List[Dict[str, Any]] = []


class AuditLogOut(BaseModel):
    id: int
    actor_email: str
    action: str
    entity: str
    entity_id: Optional[str] = None
    detail: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}
