import pytest
from pathlib import Path
import re
from app.core.logging import redact_sensitive_text


def test_redact_phone_number():
    text = "Patient phone is +91 9876543210 and alternate is 8877665544"
    sanitized = redact_sensitive_text(text)
    assert "9876543210" not in sanitized
    assert "8877665544" not in sanitized
    assert "[REDACTED_PHONE]" in sanitized


def test_redact_aadhaar_number():
    text = "Aadhaar UID: 4567 8901 2345 registered to patient"
    sanitized = redact_sensitive_text(text)
    assert "4567 8901 2345" not in sanitized
    assert "[REDACTED_AADHAAR]" in sanitized


def test_redact_bearer_token():
    text = "Header Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.t-IDcSemACt8x4iTMCda8Yhe3iZaWbvV5XKSTbuAn0M"
    sanitized = redact_sensitive_text(text)
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in sanitized
    assert "[REDACTED_JWT]" in sanitized


def test_redact_password():
    text = '{"username": "dr_patel", "password": "SuperSecretPassword123"}'
    sanitized = redact_sensitive_text(text)
    assert "SuperSecretPassword123" not in sanitized
    assert "[REDACTED]" in sanitized


def test_health_id_redaction_preserves_leading_zero_privacy():
    assert redact_sensitive_text("card=00000000000000") == "card=[REDACTED_HEALTH_ID]"
    assert redact_sensitive_text("card=MC-P-22222-22222-22222-22222-222222-2") == "card=[REDACTED_HEALTH_ID]"


def test_http_access_log_uses_route_template(monkeypatch):
    import asyncio
    from types import SimpleNamespace

    from app.main import SafeLoggingMiddleware, logger

    logs = []
    monkeypatch.setattr(logger, "info", lambda message, *args: logs.append(message % args))

    async def routed(scope, receive, send):
        scope["route"] = SimpleNamespace(path="/api/v1/consent/{consent_id}/revoke")
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def unused(*args):
        return None

    raw_path = "/api/v1/consent/TEST-ONLY-identifier/revoke"
    asyncio.run(SafeLoggingMiddleware(routed)(
        {"type": "http", "method": "POST", "path": raw_path}, unused, unused,
    ))
    assert "POST /api/v1/consent/{consent_id}/revoke -> 200" in logs[0]
    assert "TEST-ONLY-identifier" not in logs[0]


def test_proxy_access_log_uses_only_nonidentifying_fields():
    config_path = Path(__file__).resolve().parents[2] / "infrastructure/docker/nginx/nginx.conf"
    config = config_path.read_text(encoding="utf-8")
    log_fields = re.search(r"\blog_format\s+main\s+(.*?);", config, re.S).group(1)
    assert set(re.findall(r"\$(\w+)", log_fields)) == {
        "time_local", "request_id", "traffic_group", "request_method", "status", "body_bytes_sent", "request_time",
    }
    groups = re.search(r"\bmap\s+\$uri\s+\$traffic_group\s*\{([^}]+)\}", config).group(1)
    assert {line.split()[1] for line in groups.split(";") if line.strip()} == {"web", "auth", "api", "static"}
    for destination in re.findall(r"\baccess_log\s+([^;]+);", config):
        assert destination == "off" or destination.split()[1:] == ["main"]
