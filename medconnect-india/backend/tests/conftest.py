import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
import sys
import os

# Put backend root on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app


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
