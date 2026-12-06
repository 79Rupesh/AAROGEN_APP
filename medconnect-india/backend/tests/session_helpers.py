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


