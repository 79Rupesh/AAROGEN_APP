"""Run the test API with a local SMS mailbox for Playwright's recovery scenario."""

import asyncio
import os
import re
import sys
from pathlib import Path

import uvicorn
from sqlalchemy.engine import make_url

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    from app.core.config import settings
    from app.services import otp_service

    database = make_url(os.environ["DATABASE_URL"])
    if (settings.ENVIRONMENT != "testing" or settings.SMS_PROVIDER != "mock"
            or database.host not in {"localhost", "127.0.0.1", "::1"}
            or not (database.database or "").endswith("_test")):
        raise RuntimeError("Browser fixture requires a local testing database and mock SMS provider")
    outbox = Path(os.environ["E2E_SMS_OUTBOX"])
    outbox.mkdir(mode=0o700, exist_ok=False)

    def capture(name, code):
        target = outbox / name
        staged = outbox / (name + ".tmp")
        staged.write_text(code, encoding="ascii")
        staged.replace(target)

    class BrowserSMS(otp_service.MockSMSProvider):
        async def send_otp(self, phone_number, otp_code, purpose):
            if re.fullmatch(r"\+9198[0-9]{8}", phone_number) and purpose in {"REGISTRATION", "ID_RECOVERY"}:
                capture(f"{phone_number[1:]}-{purpose}", otp_code)
            return await super().send_otp(phone_number, otp_code, purpose)

    otp_service._mock_provider = BrowserSMS()
    if os.environ.get("E2E_ANDROID_RESET_CAPTURE") == "1":
        from app.api.v1 import auth

        def capture_reset(recipient, code):
            if recipient in {"android002-host@example.com", "android002-device@example.com"}:
                capture(recipient.split("@")[0] + "-RESET", code)

        auth.send_reset_code = capture_reset
    server = uvicorn.Server(uvicorn.Config("app.main:app", host="127.0.0.1",
                                          port=int(os.getenv("E2E_API_PORT", "8000"))))
    try:
        if sys.platform == "win32":
            asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)
        else:
            asyncio.run(server.serve())
    finally:
        for file in outbox.iterdir():
            if re.fullmatch(r"(?:9198[0-9]{8}-(?:REGISTRATION|ID_RECOVERY)|android002-(?:host|device)-RESET)(?:\.tmp)?", file.name):
                file.unlink(missing_ok=True)
        outbox.rmdir()


if __name__ == "__main__":
    main()
