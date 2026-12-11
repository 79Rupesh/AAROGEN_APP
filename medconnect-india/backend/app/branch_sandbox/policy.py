from datetime import datetime, timedelta
from decimal import Decimal
from fastapi import HTTPException, status


STEP_UP_MAX_AGE_SECONDS = 300  # D7: 5 minutes
SMALL_CELL_MIN_COUNT = 5       # D2: suppress counts below 5
MAX_TEMP_PATHOLOGIST_DAYS = 7  # D4: max 7 days


def require_fresh_step_up(step_up_at: datetime | None, now: datetime) -> None:
    """D7: Privileged mutations require step-up authentication within 5 minutes."""
    if not step_up_at:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Step-up authentication within 5 minutes is required.",
        )
    if step_up_at.tzinfo is None or step_up_at > now or (now - step_up_at) > timedelta(seconds=STEP_UP_MAX_AGE_SECONDS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Step-up authentication expired; please re-authenticate.",
        )


def suppress_small_cell(count: int) -> int | str:
    """D2: Small-cell suppression for patient-derived breakdowns (< 5)."""
    return "<5 (suppressed)" if 0 < count < SMALL_CELL_MIN_COUNT else count


def validate_pathologist_term(is_temporary: bool, starts_at: datetime, ends_at: datetime | None, cred_valid_until: datetime) -> None:
    """D4: Temporary pathologist assignments max 7 days and bounded by credential validity."""
    if cred_valid_until <= starts_at:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Pathologist credential is expired.")
    if is_temporary:
        if not ends_at or (ends_at - starts_at) > timedelta(days=MAX_TEMP_PATHOLOGIST_DAYS):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Temporary pathologist assignment cannot exceed 7 days.",
            )
    if ends_at and ends_at > cred_valid_until:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Assignment cannot extend beyond credential validity.",
        )


def validate_invoice_void_d5(
    *,
    invoice_status: str,
    paid_amount: Decimal,
    reason: str,
) -> str:
    """D5 clarification:
    - Only UNPAID invoices (paid_amount == 0) may be voided.
    - Mandatory reason required.
    - Paid or partially paid invoices cannot be voided.
    """
    clean_reason = (reason or "").strip()
    if len(clean_reason) < 5:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="A mandatory reason (minimum 5 characters) is required to void an unpaid invoice.",
        )
    if invoice_status in {"PAID", "PARTIALLY_PAID"} or Decimal(str(paid_amount)) > Decimal("0"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Paid or partially paid invoices cannot be voided. Refunds and settlements require separate authorization.",
        )
    if invoice_status == "VOIDED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Invoice is already voided.",
        )
    if invoice_status != "UNPAID":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invoice in status '{invoice_status}' cannot be voided.",
        )
    return clean_reason
