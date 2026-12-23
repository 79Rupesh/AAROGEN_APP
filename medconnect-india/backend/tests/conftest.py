import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
import sys
import os

# Put backend root on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app


@pytest.fixture(autouse=True)
def qa_final_contract_observer(request, monkeypatch):
    """Opt-in disposable tests only. Count templates, never request data or parameters."""
    target = os.environ.get("QA_FINAL_TRACE")
    if not target:
        yield
        return
    from collections import Counter
    from pathlib import Path
    from urllib.parse import urlsplit
    from fastapi.routing import APIRoute
    import json

    db = urlsplit(os.environ["DATABASE_URL"])
    assert os.environ.get("ENVIRONMENT") == "testing"
    assert db.hostname == "127.0.0.1" and db.path == "/aarogen_auth004_test"
    root = Path(target).resolve(strict=True)
    assert root.name == "qa-final-traces"
    seen = Counter()
    original = APIRoute.handle

    async def observed(route, scope, receive, send):
        async def forward(event):
            if event["type"] == "http.response.start":
                seen[(scope["method"], route.path_format, route.endpoint.__module__,
                      route.name, int(event["status"]))] += 1
            await send(event)
        return await original(route, scope, receive, forward)

    monkeypatch.setattr(APIRoute, "handle", observed)
    yield
    with (root / f"qa-{os.getpid()}.jsonl").open("a", encoding="utf8") as out:
        for key, count in seen.items():
            out.write(json.dumps([*key, count, request.node.originalname]) + "\n")


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture
def reset_outbox(monkeypatch):
    from app.api.v1 import auth
    sent = []
    monkeypatch.setattr(auth.settings, "SMTP_HOST", "localhost")
    monkeypatch.setattr(auth.settings, "SMTP_FROM", "support@example.in")
    monkeypatch.setattr(auth, "send_reset_code", lambda email, code: sent.append((email, code)))
    return sent


@pytest.fixture(autouse=True)
def isolate_report_storage(tmp_path, monkeypatch):
    from app.services import storage
    monkeypatch.setattr(storage, "STORAGE_ROOT", tmp_path)
