"""Fixtures for the five historical BRANCH-002 policy tests only."""

import os
from contextvars import ContextVar
from datetime import datetime
from uuid import UUID

import pytest
from fastapi import Depends, Request
from httpx import ASGITransport
from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.branch_sandbox.integration import SandboxActor, authenticated_actor
from app.core.database import get_db


def sandbox_urls():
    writer, admin = os.getenv("AUTH004_WRITER"), os.getenv("AUTH004_ADMIN_URL")
    if not writer or not admin:
        pytest.skip("Run the disposable --auth004 integration suite")
    for address in (writer, admin):
        url = make_url(address)
        assert url.host == "127.0.0.1" and url.database == "aarogen_auth004_test"
    return writer, admin


def legacy_transport(app):
    # The old tests describe synthetic identities. Strip their fixture labels before HTTP
    # delivery and inject the Python value only in this test instance. Integration tests
    # call the actual factory directly with its unmodified authentication dependency.
    value = ContextVar("policy_fixture_actor")

    async def fixture_identity(request: Request, db=Depends(get_db)):
        actor = value.get()
        request.state.authenticated_user = actor.user_id
        request.state.trusted_lab = True
        await db.execute(
            text("SELECT set_config('app.actor_id',:id,true)"),
            {"id": str(actor.user_id)},
        )
        return actor

    app.dependency_overrides[authenticated_actor] = fixture_identity

    class FixtureTransport(ASGITransport):
        async def handle_async_request(self, request):
            labels = {
                k: request.headers.pop(k)
                for k in list(request.headers)
                if k.startswith("x-sandbox-")
            }
            stamp = labels.get("x-sandbox-step-up-at")
            actor = SandboxActor(
                user_id=UUID(labels["x-sandbox-user-id"]),
                is_platform_reviewer=labels.get("x-sandbox-platform-reviewer")
                == "true",
                step_up_at=datetime.fromisoformat(stamp) if stamp else None,
            )
            token = value.set(actor)
            try:
                return await super().handle_async_request(request)
            finally:
                value.reset(token)

    return FixtureTransport(app=app)
