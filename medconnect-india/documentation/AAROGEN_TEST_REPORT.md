# AAROGEN test report

## [✓] Passed

- `npx tsc --noEmit` in `frontend`: completed successfully.
- `python -m compileall app` in `backend`: completed successfully.
- FastAPI CORS configuration import/assertion: passed; allowed headers include `X-CSRF-Token` and wildcard origins are rejected for string configuration.
- FastAPI `OPTIONS /api/v1/auth/me` preflight from `http://localhost:3000`: passed with the expected credentialed origin response.
- Source search: no browser-side `127.0.0.1:8000` or `NEXT_PUBLIC_API_URL` fallback remains under `frontend/src`.

## [~] Environment-blocked

- `npm run build`: started but failed while Next attempted to fetch the Google-hosted Inter font, ending with `EACCES`; this is an environment/network permission failure rather than a TypeScript error.
- `pytest tests/test_auth.py -q`: did not return within the available test window. It requires the configured database/test service; no test data or database was reset.

## Commands

Backend:

```powershell
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:

```powershell
cd frontend
npm run dev -- -H 0.0.0.0
```

Required development variables are documented in `backend/.env.example` and `frontend/.env.example`. Production still requires strong `SECRET_KEY`, `OTP_PEPPER`, a real SMS provider, and its provider credentials.
