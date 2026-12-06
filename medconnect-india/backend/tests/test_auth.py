import uuid
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_user_registration_and_login_flow(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]
    email = f"dr_sharma_{uid}@medconnect.in"

    # 1. Register a new user
    reg_payload = {
        "email": email,
        "password": "StrongPassword!2026",
        "full_name": "Dr. Ramesh Sharma",
        "phone_number": "+919876543210"
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201, reg_res.text
    user_data = reg_res.json()
    assert user_data["email"] == email
    assert "password_hash" not in user_data  # Ensure hash is never exposed

    # 2. Login with valid credentials
    login_payload = {
        "email": email,
        "password": "StrongPassword!2026"
    }
    login_res = await client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200, login_res.text
    tokens = login_res.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    assert tokens["token_type"] == "bearer"

    # 3. Access protected /me endpoint
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me_res = await client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["email"] == email

    # 4. Refresh tokens
    refresh_payload = {"refresh_token": tokens["refresh_token"]}
    refresh_res = await client.post("/api/v1/auth/refresh", json=refresh_payload)
    assert refresh_res.status_code == 200
    new_tokens = refresh_res.json()
    assert new_tokens["access_token"] != tokens["access_token"]
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # 5. Logout
    new_headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
    logout_res = await client.post("/api/v1/auth/logout", headers=new_headers)
    assert logout_res.status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=new_headers)).status_code == 401


@pytest.mark.asyncio
async def test_invalid_login_and_generic_error(client: AsyncClient):
    # Non-existent user
    res1 = await client.post("/api/v1/auth/login", json={
        "email": f"nonexistent_{uuid.uuid4().hex[:6]}@medconnect.in",
        "password": "WrongPassword123"
    })
    assert res1.status_code == 401
    assert "Invalid email or password" in res1.json()["detail"]


@pytest.mark.asyncio
async def test_brute_force_lockout_protection(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]
    email = f"lockout_{uid}@medconnect.in"

    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "CorrectPassword123",
        "full_name": "Lockout Test User"
    })

    # Attempt 5 consecutive wrong passwords
    for i in range(5):
        res = await client.post("/api/v1/auth/login", json={
            "email": email,
            "password": f"WrongAttempt{i}"
        })
        assert res.status_code == 401, f"Attempt {i+1} failed with {res.status_code}"

    # 6th attempt should be blocked by account lockout (403)
    locked_res = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "CorrectPassword123"
    })
    assert locked_res.status_code == 403
    assert "temporarily locked" in locked_res.json()["detail"]


@pytest.mark.asyncio
async def test_refresh_token_reuse_detection(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]
    email = f"reuse_{uid}@medconnect.in"

    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password12345",
        "full_name": "Token Reuse User"
    })
    login_res = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password12345"
    })
    orig_refresh = login_res.json()["refresh_token"]

    # Legitimate first refresh
    ref1_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": orig_refresh})
    assert ref1_res.status_code == 200

    # Attacker tries to reuse the old revoked refresh token!
    replay_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": orig_refresh})
    assert replay_res.status_code == 401
    assert "reuse detected" in replay_res.json()["detail"]
