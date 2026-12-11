import uuid
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditEvent
from app.core.logging import logger, redact_sensitive_text


async def record_audit_event(
    session: AsyncSession,
    event_type: str,
    user_id: Optional[uuid.UUID] = None,
    laboratory_id: Optional[uuid.UUID] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> AuditEvent:
    """Records an immutable security audit trail event with automatic sanitization."""
    # Sanitize details dictionary to ensure no passwords/tokens/keys exist
    sanitized_details: Dict[str, Any] = {}
    if details:
        for k, v in details.items():
            if k.lower() in {"password", "token", "secret", "private_key", "access_token", "refresh_token"}:
                sanitized_details[k] = "[REDACTED]"
            elif isinstance(v, uuid.UUID):
                sanitized_details[k] = str(v)
            elif isinstance(v, str):
                try:
                    parsed = uuid.UUID(v)
                    sanitized_details[k] = v if str(parsed) == v.lower() else redact_sensitive_text(v)
                except ValueError:
                    sanitized_details[k] = redact_sensitive_text(v)
            else:
                sanitized_details[k] = v

    event = AuditEvent(
        laboratory_id=laboratory_id,
        user_id=user_id,
        event_type=event_type,
        ip_address=ip_address,
        user_agent=user_agent[:512] if user_agent else None,
        details=sanitized_details
    )
    session.add(event)
    await session.flush()

    # Log structured security audit
    logger.info(
        "AUDIT_EVENT: type=%s, user=%s, lab=%s, ip=%s",
        event_type,
        str(user_id) if user_id else "anonymous",
        str(laboratory_id) if laboratory_id else "global",
        ip_address or "unknown"
    )
    return event
