"""CSV parsing and import helpers for attendees and referral codes."""

from __future__ import annotations

import csv
import io
from typing import Any, Dict, List, Optional, Union

from sqlalchemy.orm import Session

from app.models import Attendee, ReferralCode, utcnow

LINKEDIN_HEADER = "What is your Linkedin profile?"
SOURCE_HEADER = "How did you hear about this event?"

ATTENDEE_KNOWN_HEADERS = {
    "guest_id",
    "name",
    "first_name",
    "last_name",
    "email",
    "phone_number",
    "phone",
    "created_at",
    "approval_status",
    "checked_in_at",
    "utm_source",
    "qr_code_url",  # Luma check-in — IGNORED for referral QR
    "amount",
    "amount_tax",
    "amount_discount",
    "currency",
    "coupon_code",
    "eth_address",
    "solana_address",
    "survey_response_rating",
    "survey_response_feedback",
    "ticket_type_id",
    "ticket_name",
    LINKEDIN_HEADER,
    SOURCE_HEADER,
}


def _normalize_header(name: str) -> str:
    return (name or "").strip()


def _read_csv_dicts(content: Union[bytes, str]) -> List[Dict[str, str]]:
    if isinstance(content, bytes):
        text = content.decode("utf-8-sig")
    else:
        text = content
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    rows: List[Dict[str, str]] = []
    for raw in reader:
        rows.append(
            {_normalize_header(k): (v or "").strip() for k, v in raw.items() if k is not None}
        )
    return rows


def _display_name(row: Dict[str, str]) -> str:
    name = row.get("name", "").strip()
    if name:
        return name
    first = row.get("first_name", "").strip()
    last = row.get("last_name", "").strip()
    return f"{first} {last}".strip()


def _extra_columns(row: Dict[str, str]) -> Optional[Dict[str, Any]]:
    extra: Dict[str, Any] = {}
    for key, value in row.items():
        if key in ATTENDEE_KNOWN_HEADERS:
            continue
        if key in (LINKEDIN_HEADER, SOURCE_HEADER):
            continue
        if value:
            extra[key] = value
    for key in (
        "utm_source",
        "amount",
        "amount_tax",
        "amount_discount",
        "currency",
        "coupon_code",
        "eth_address",
        "solana_address",
        "survey_response_rating",
        "survey_response_feedback",
        "ticket_type_id",
        "created_at",
    ):
        if row.get(key):
            extra[key] = row[key]
    return extra or None


def preview_attendees(content: Union[bytes, str]) -> Dict[str, Any]:
    rows = _read_csv_dicts(content)
    seen_emails = set()  # type: set
    seen_guest_ids = set()  # type: set
    preview_rows: List[Dict[str, Any]] = []

    for idx, row in enumerate(rows, start=2):
        errors: List[str] = []
        email = row.get("email", "").strip().lower()
        name = _display_name(row)
        guest_id = row.get("guest_id", "").strip()

        if not email:
            errors.append("email is required")
        if not name:
            errors.append("name or first_name+last_name is required")
        if email and email in seen_emails:
            errors.append("duplicate email within file")
        if guest_id and guest_id in seen_guest_ids:
            errors.append("duplicate guest_id within file")

        if email:
            seen_emails.add(email)
        if guest_id:
            seen_guest_ids.add(guest_id)

        preview_rows.append(
            {
                "row_number": idx,
                "data": {
                    "guest_id": guest_id or None,
                    "name": name,
                    "first_name": row.get("first_name") or None,
                    "last_name": row.get("last_name") or None,
                    "email": email or None,
                    "phone": row.get("phone_number") or row.get("phone") or None,
                    "approval_status": row.get("approval_status") or None,
                    "checked_in_at": row.get("checked_in_at") or None,
                    "ticket_name": row.get("ticket_name") or None,
                    "linkedin": row.get(LINKEDIN_HEADER) or None,
                    "source": row.get(SOURCE_HEADER) or None,
                },
                "valid": len(errors) == 0,
                "errors": errors,
                "action": None if errors else "upsert",
            }
        )

    valid = sum(1 for r in preview_rows if r["valid"])
    return {
        "total_rows": len(preview_rows),
        "valid_rows": valid,
        "invalid_rows": len(preview_rows) - valid,
        "rows": preview_rows,
    }


def import_attendees(db: Session, content: Union[bytes, str]) -> Dict[str, Any]:
    preview = preview_attendees(content)
    imported = 0
    updated = 0
    skipped = 0
    errors: List[Dict[str, Any]] = []

    raw_rows = _read_csv_dicts(content)
    raw_by_email: Dict[str, Dict[str, str]] = {}
    for row in raw_rows:
        email = row.get("email", "").strip().lower()
        if email and email not in raw_by_email:
            raw_by_email[email] = row

    for item in preview["rows"]:
        if not item["valid"]:
            skipped += 1
            errors.append({"row_number": item["row_number"], "errors": item["errors"]})
            continue

        data = item["data"]
        email = data["email"]
        raw = raw_by_email.get(email, {})
        extra = _extra_columns(raw)

        existing = db.query(Attendee).filter(Attendee.email == email).first()
        if not existing and data.get("guest_id"):
            existing = db.query(Attendee).filter(Attendee.guest_id == data["guest_id"]).first()

        if existing:
            existing.guest_id = data.get("guest_id") or existing.guest_id
            existing.name = data["name"]
            existing.first_name = data.get("first_name")
            existing.last_name = data.get("last_name")
            existing.email = email
            existing.phone = data.get("phone")
            existing.approval_status = data.get("approval_status")
            existing.checked_in_at = data.get("checked_in_at")
            existing.ticket_name = data.get("ticket_name")
            existing.linkedin = data.get("linkedin")
            existing.source = data.get("source")
            existing.extra = extra
            existing.imported_at = utcnow()
            updated += 1
        else:
            db.add(
                Attendee(
                    guest_id=data.get("guest_id"),
                    name=data["name"],
                    first_name=data.get("first_name"),
                    last_name=data.get("last_name"),
                    email=email,
                    phone=data.get("phone"),
                    approval_status=data.get("approval_status"),
                    checked_in_at=data.get("checked_in_at"),
                    ticket_name=data.get("ticket_name"),
                    linkedin=data.get("linkedin"),
                    source=data.get("source"),
                    extra=extra,
                )
            )
            imported += 1

    db.commit()
    return {"imported": imported, "updated": updated, "skipped": skipped, "errors": errors}


def preview_referral_codes(content: Union[bytes, str]) -> Dict[str, Any]:
    rows = _read_csv_dicts(content)
    seen = set()  # type: set
    preview_rows: List[Dict[str, Any]] = []

    for idx, row in enumerate(rows, start=2):
        errors: List[str] = []
        code = (row.get("Code") or row.get("code") or "").strip()
        url = (row.get("URL") or row.get("url") or "").strip()

        if not code:
            errors.append("Code is required")
        if code and code in seen:
            errors.append("duplicate code within file")
        if code:
            seen.add(code)
        if not url and code:
            url = "https://cursor.com/referral?code={0}".format(code)

        preview_rows.append(
            {
                "row_number": idx,
                "data": {"code": code or None, "url": url or None},
                "valid": len(errors) == 0,
                "errors": errors,
                "action": None if errors else "upsert",
            }
        )

    valid = sum(1 for r in preview_rows if r["valid"])
    return {
        "total_rows": len(preview_rows),
        "valid_rows": valid,
        "invalid_rows": len(preview_rows) - valid,
        "rows": preview_rows,
    }


def import_referral_codes(db: Session, content: Union[bytes, str]) -> Dict[str, Any]:
    preview = preview_referral_codes(content)
    imported = 0
    updated = 0
    skipped = 0
    errors: List[Dict[str, Any]] = []

    for item in preview["rows"]:
        if not item["valid"]:
            skipped += 1
            errors.append({"row_number": item["row_number"], "errors": item["errors"]})
            continue

        code = item["data"]["code"]
        url = item["data"]["url"]
        existing = db.query(ReferralCode).filter(ReferralCode.code == code).first()
        if existing:
            existing.url = url
            existing.imported_at = utcnow()
            updated += 1
        else:
            db.add(ReferralCode(code=code, url=url, status="available"))
            imported += 1

    db.commit()
    return {"imported": imported, "updated": updated, "skipped": skipped, "errors": errors}
