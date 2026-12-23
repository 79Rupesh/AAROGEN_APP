"""No real credentials, live endpoints or approval substitutes."""

import pytest
from fastapi.testclient import TestClient
from app.core.config import settings, Settings
from app.core.release_gate import evaluate, require_runtime, REQUIRED
from app.main import create_application


@pytest.mark.parametrize(
    "target,environment",
    [
        ("development", "development"),
        ("demonstration", "testing"),
        ("sandbox", "testing"),
    ],
)
def test_isolation(target, environment):
    result = evaluate(target, environment)
    assert result["status"] == "LOCAL_ONLY" and not result["deployment_authorized"]
    for risky in ("", "production", "staging", "prod"):
        assert evaluate(target, risky)["status"] == "BLOCKED"


@pytest.mark.parametrize("target", ["staging", "production"])
def test_no_runtime_or_administrative_override(monkeypatch, target):
    for key in REQUIRED:
        monkeypatch.setenv(key.upper(), "APPROVED")
    result = evaluate(target, target)
    assert result["status"] == "BLOCKED" and not result["deployment_authorized"]
    if target == "production":
        assert set(REQUIRED) <= set(result["missing"]) and len(set(REQUIRED)) == 15
    monkeypatch.setattr(settings, "ENVIRONMENT", target)
    app = create_application()
    assert "/api/v1/auth/login" not in app.openapi()["paths"]
    with pytest.raises(RuntimeError, match="deployment blocked"):
        with TestClient(app):
            pytest.fail("Unauthorized deployment started")


@pytest.mark.parametrize("mode", ["prod", "production", "staging"])
def test_missing_secrets(mode):
    with pytest.raises(ValueError):
        Settings(
            _env_file=None, ENVIRONMENT=mode, SECRET_KEY="", OTP_PEPPER="", DEBUG=False
        )


def test_unknown_mode():
    with pytest.raises(ValueError):
        evaluate("released", "testing")
    with pytest.raises(RuntimeError):
        require_runtime("unknown")
