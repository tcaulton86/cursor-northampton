"""Idempotent credit mapping and reassignment."""

from __future__ import annotations

from typing import Dict, Union

from sqlalchemy.orm import Session

from app.models import Attendee, ReferralCode, utcnow


def map_credits(db: Session) -> Dict[str, Union[int, str]]:
    """Assign one available referral code to each unmapped attendee.

    Idempotent: attendees who already have a code are skipped.
    """
    already_mapped_ids = {
        r.attendee_id
        for r in db.query(ReferralCode).filter(ReferralCode.attendee_id.isnot(None)).all()
    }

    unmapped_query = db.query(Attendee)
    if already_mapped_ids:
        unmapped_query = unmapped_query.filter(~Attendee.id.in_(already_mapped_ids))
    unmapped = unmapped_query.order_by(Attendee.id.asc()).all()

    available = (
        db.query(ReferralCode)
        .filter(ReferralCode.status == "available", ReferralCode.attendee_id.is_(None))
        .order_by(ReferralCode.id.asc())
        .all()
    )

    assigned = 0
    for attendee, code in zip(unmapped, available):
        code.attendee_id = attendee.id
        code.status = "assigned"
        code.assigned_at = utcnow()
        assigned += 1

    db.commit()

    remaining_unmapped = len(unmapped) - assigned
    unused = (
        db.query(ReferralCode)
        .filter(ReferralCode.status == "available", ReferralCode.attendee_id.is_(None))
        .count()
    )
    skipped = len(already_mapped_ids)

    return {
        "assigned": assigned,
        "skipped_already_mapped": skipped,
        "unmapped_attendees": remaining_unmapped,
        "unused_codes": unused,
        "message": (
            f"Assigned {assigned} code(s); {remaining_unmapped} attendee(s) still "
            f"unmapped; {unused} code(s) unused."
        ),
    }


def release_code(code: ReferralCode) -> None:
    code.attendee_id = None
    code.status = "available"
    code.assigned_at = None


def reassign_code(db: Session, attendee_id: int, referral_code_id: int) -> ReferralCode:
    attendee = db.query(Attendee).filter(Attendee.id == attendee_id).first()
    if not attendee:
        raise ValueError("Attendee not found")

    new_code = db.query(ReferralCode).filter(ReferralCode.id == referral_code_id).first()
    if not new_code:
        raise ValueError("Referral code not found")

    if new_code.attendee_id is not None and new_code.attendee_id != attendee_id:
        raise ValueError("Referral code is already assigned to another attendee")

    current = db.query(ReferralCode).filter(ReferralCode.attendee_id == attendee_id).first()
    if current and current.id != new_code.id:
        release_code(current)

    new_code.attendee_id = attendee_id
    new_code.status = "assigned"
    new_code.assigned_at = utcnow()
    db.commit()
    db.refresh(new_code)
    return new_code


def free_attendee_code(db: Session, attendee_id: int) -> None:
    code = db.query(ReferralCode).filter(ReferralCode.attendee_id == attendee_id).first()
    if code:
        release_code(code)
