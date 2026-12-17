"""Issue an authenticated session for a test account created by a fixture."""
import uuid
from datetime import datetime, timedelta, timezone
from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token, generate_secure_token, hash_token
from app.models.auth import UserSession


async def issue_test_token(subject: str, claims=None):
    async with AsyncSessionLocal() as db:
        login = UserSession(user_id=uuid.UUID(str(subject)), session_token_hash=hash_token(generate_secure_token()),
                            expires_at=datetime.now(timezone.utc) + timedelta(hours=1))
        db.add(login)
        await db.commit()
        return create_access_token(str(subject), {**(claims or {}), "session_id": str(login.id)})


async def enroll_doctor_key(client, headers: dict, user_id: str, priv: bytes, pub: bytes):
    import base64
    from app.core import crypto
    pub_b64 = base64.b64encode(pub).decode("ascii")
    ch_res = await client.post("/api/v1/doctors/encryption-key/challenge", headers=headers, json={"public_key_b64": pub_b64})
    assert ch_res.status_code == 200
    ch = ch_res.json()
    pop_mac = crypto.compute_doctor_key_pop_mac(
        private_raw=priv,
        peer_public_raw=base64.b64decode(ch["server_ephemeral_public_key_b64"]),
        user_id=user_id,
        doctor_public_b64=pub_b64,
        challenge_nonce_b64=ch["challenge_nonce_b64"],
    )
    enr_res = await client.post(
        "/api/v1/doctors/encryption-key",
        headers=headers,
        json={"public_key_b64": pub_b64, "challenge_id": ch["challenge_id"], "pop_mac_b64": pop_mac},
    )
    return enr_res




async def activate_test_factor(client, headers, password, prefix="/api/v1", *, test_clock=None):
    """TEST ONLY. Use the real enrollment and activation endpoints."""
    from app.core.mfa import _totp_at_step
    from app.core.config import settings
    assert settings.ENVIRONMENT == "testing"
    base = prefix + "/auth/mfa/"
    enrolled = await client.post(base + "enroll", json={"password": password}, headers=headers)
    assert enrolled.status_code == 201
    data = enrolled.json()
    code = _totp_at_step(data["secret"], int(datetime.now(timezone.utc).timestamp() // 30))
    activated = await client.post(base + "activate", json={"code": code}, headers=headers)
    assert activated.status_code == 200
    if test_clock is not None:
        # TEST ONLY. Model the authenticator at enrollment without reading a
        # stored secret or sending one to the desktop or test driver.
        def current_code():
            return _totp_at_step(data["secret"], int(datetime.now(timezone.utc).timestamp() // 30))
        test_clock.append(current_code)
    return data["recovery_codes"]
