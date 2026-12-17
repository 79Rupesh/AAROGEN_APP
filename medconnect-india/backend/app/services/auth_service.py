import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.models.laboratory import LaboratoryMembership
from app.models.auth import UserSession, RefreshToken
from app.core.security import (
    hash_password,
    password_needs_rehash,
    verify_password,
    generate_secure_token,
    hash_token,
    create_access_token,
)
from app.schemas.auth import RegisterRequest, TokenResponse
from app.services.audit import record_audit_event
from app.core.logging import logger

# Constant time dummy hash for mitigation against user enumeration timing attacks
DUMMY_ARGON2_HASH = "$argon2id$v=19$m=65536,t=2,p=4$c29tZXNhbHQAAAAAAAAAAA$q7LzXp839R1Wk9fB0O8tZQ"


async def register_user(
    session: AsyncSession,
    data: RegisterRequest,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> User:
    """Registers a new user account with Argon2id password hashing."""
    # Check if email is already registered
    stmt = select(User).where(User.email == data.email.lower().strip())
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )

    user = User(
        email=data.email.lower().strip(),
        password_hash=hash_password(data.password),
        full_name=data.full_name.strip(),
        phone_number=data.phone_number.strip() if data.phone_number else None,
        is_active=True,
        account_type=data.account_type,
        is_platform_admin=False
    )
    session.add(user)
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(status_code=409, detail="Email is already registered") from exc
        raise

    await record_audit_event(
        session,
        event_type="USER_REGISTERED",
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"email": user.email}
    )
    return user


async def authenticate_user(
    session: AsyncSession,
    email: str,
    password: str,
    active_laboratory_id: Optional[uuid.UUID] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> Tuple[User, TokenResponse]:
    """Authenticates user credentials, enforces brute-force lockout, and issues rotating tokens."""
    clean_email = email.lower().strip()
    now = datetime.now(timezone.utc)

    # Fetch user by email
    stmt = select(User).where(User.email == clean_email).with_for_update().options(
        selectinload(User.memberships).selectinload(LaboratoryMembership.laboratory)
    )
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        # Perform constant-time verification against dummy hash
        verify_password("dummy_password", DUMMY_ARGON2_HASH)
        await record_audit_event(
            session,
            event_type="LOGIN_FAILED",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"email": clean_email, "reason": "user_not_found"}
        )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Check brute-force lockout
    if user.locked_until and user.locked_until > now:
        remaining_minutes = int((user.locked_until - now).total_seconds() / 60) + 1
        await record_audit_event(
            session,
            event_type="LOGIN_LOCKED",
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "account_locked", "remaining_minutes": remaining_minutes}
        )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is temporarily locked due to repeated failed attempts. Please try again in {remaining_minutes} minutes."
        )

    # Verify password with Argon2id
    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        lock_message = ""
        if user.failed_login_attempts >= 5:
            user.locked_until = now + timedelta(minutes=15)
            lock_message = " Account has been temporarily locked for 15 minutes."

        await record_audit_event(
            session,
            event_type="LOGIN_FAILED",
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"attempts": user.failed_login_attempts}
        )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid email or password.{lock_message}"
        )

    # Check activation status
    if not user.is_active:
        await record_audit_event(
            session,
            event_type="LOGIN_FAILED",
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "user_deactivated"}
        )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated. Please contact laboratory administrator."
        )

    # Reset failed attempts upon successful authentication & transparently rehash if parameters changed
    user.failed_login_attempts = 0
    user.locked_until = None
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)

    # Validate active_laboratory_id if supplied
    resolved_lab_id: Optional[uuid.UUID] = None
    if active_laboratory_id:
        if user.is_platform_admin:
            resolved_lab_id = active_laboratory_id
        else:
            active_memberships = [m for m in user.memberships if m.is_active and m.laboratory.is_active and m.laboratory_id == active_laboratory_id]
            if not active_memberships:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User is not an active member of the requested laboratory"
                )
            resolved_lab_id = active_laboratory_id
    elif user.memberships:
        active_memberships = [m for m in user.memberships if m.is_active and m.laboratory.is_active]
        if active_memberships:
            resolved_lab_id = active_memberships[0].laboratory_id

    # Create server-side UserSession
    raw_session_token = generate_secure_token(32)
    session_hash = hash_token(raw_session_token)
    session_expires = now + timedelta(days=7)

    user_session = UserSession(
        user_id=user.id,
        active_laboratory_id=resolved_lab_id,
        session_token_hash=session_hash,
        user_agent=user_agent[:512] if user_agent else None,
        ip_address=ip_address,
        is_revoked=False,
        expires_at=session_expires
    )
    session.add(user_session)
    await session.flush()

    # Create rotating RefreshToken
    raw_refresh_token = generate_secure_token(48)
    token_family = user_session.id
    refresh_hash = hash_token(raw_refresh_token)
    refresh_expires = now + timedelta(days=7)

    refresh_token_record = RefreshToken(
        user_id=user.id,
        token_family=token_family,
        token_hash=refresh_hash,
        is_revoked=False,
        expires_at=refresh_expires,
        created_at=now
    )
    session.add(refresh_token_record)
    await session.flush()

    # Create signed Access Token
    claims = {
        "session_id": str(user_session.id),
        "is_platform_admin": user.is_platform_admin,
    }
    if resolved_lab_id:
        claims["laboratory_id"] = str(resolved_lab_id)

    access_token = create_access_token(
        subject=str(user.id),
        claims=claims,
        expires_delta=timedelta(minutes=15)
    )

    await record_audit_event(
        session,
        event_type="LOGIN_SUCCESS",
        user_id=user.id,
        laboratory_id=resolved_lab_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"session_id": str(user_session.id)}
    )
    await session.commit()

    return user, TokenResponse(
        access_token=access_token,
        token_type="bearer",  # noqa: S106  # Standard OAuth2 token_type constant
        expires_in_seconds=900,
        refresh_token=raw_refresh_token,
        active_laboratory_id=resolved_lab_id
    )


async def refresh_user_tokens(
    session: AsyncSession,
    refresh_token_str: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> TokenResponse:
    """Rotates refresh token and issues a new access token; revokes family if reuse detected."""
    now = datetime.now(timezone.utc)
    token_h = hash_token(refresh_token_str)

    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_h).with_for_update()
    result = await session.execute(stmt)
    token_record = result.scalar_one_or_none()

    if not token_record:
        await record_audit_event(
            session,
            event_type="AUTHZ_FAILED",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "refresh_token_not_found"}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    # Reuse detection (Replay attack prevention)
    if token_record.is_revoked:
        await session.execute(
            update(UserSession).where(UserSession.id == token_record.token_family).values(is_revoked=True)
        )
        await session.execute(
            update(RefreshToken)
            .where(RefreshToken.token_family == token_record.token_family)
            .values(is_revoked=True)
        )
        await record_audit_event(
            session,
            event_type="SECURITY_ALERT_TOKEN_REUSE",
            user_id=token_record.user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"token_family": str(token_record.token_family)}
        )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Suspicious token reuse detected. All sessions in this chain have been terminated."
        )

    if token_record.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired"
        )

    login_session = await session.get(UserSession, token_record.token_family, with_for_update=True)
    if (not login_session or login_session.user_id != token_record.user_id
            or login_session.is_revoked or login_session.expires_at <= now):
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")

    # Invalidate current refresh token
    token_record.is_revoked = True

    # Validate user is still active
    user_stmt = select(User).where(User.id == token_record.user_id).options(selectinload(User.memberships).selectinload(LaboratoryMembership.laboratory))
    user_res = await session.execute(user_stmt)
    user = user_res.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )

    # Generate new refresh token in the same family
    new_raw_refresh = generate_secure_token(48)
    new_token_record = RefreshToken(
        user_id=user.id,
        token_family=token_record.token_family,
        token_hash=hash_token(new_raw_refresh),
        is_revoked=False,
        expires_at=login_session.expires_at,
        created_at=now
    )
    session.add(new_token_record)

    # Generate fresh access token
    claims = {"session_id": str(login_session.id), "is_platform_admin": user.is_platform_admin}
    active_mems = [m for m in user.memberships if m.is_active and m.laboratory.is_active]
    lab_id = next((m.laboratory_id for m in active_mems if m.laboratory_id == login_session.active_laboratory_id), None)
    if lab_id:
        claims["laboratory_id"] = str(lab_id)

    new_access_token = create_access_token(
        subject=str(user.id),
        claims=claims,
        expires_delta=timedelta(minutes=15)
    )

    await record_audit_event(
        session,
        event_type="TOKEN_ROTATED",
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"token_family": str(token_record.token_family)}
    )
    await session.commit()

    return TokenResponse(
        access_token=new_access_token,
        token_type="bearer",  # noqa: S106  # Standard OAuth2 token_type constant
        expires_in_seconds=900,
        refresh_token=new_raw_refresh,
        active_laboratory_id=lab_id
    )


async def revoke_user_session(
    session: AsyncSession,
    user_id: uuid.UUID,
    session_id: Optional[uuid.UUID] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> None:
    """Revokes active user session and associated tokens upon logout."""
    if session_id:
        await session.execute(
            update(UserSession)
            .where(UserSession.id == session_id, UserSession.user_id == user_id)
            .values(is_revoked=True)
        )
        await session.execute(
            update(RefreshToken)
            .where(RefreshToken.token_family == session_id, RefreshToken.user_id == user_id)
            .values(is_revoked=True)
        )
    else:
        # Revoke all sessions and active refresh tokens for this user
        await session.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id)
            .values(is_revoked=True)
        )
        await session.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.is_revoked == False)
            .values(is_revoked=True)
        )

    await record_audit_event(
        session,
        event_type="LOGOUT",
        user_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"session_id": str(session_id) if session_id else "all"}
    )
    await session.commit()
