# AAROGEN BACKEND API GATEWAY

## 1. Reverse Proxy Routing (`infrastructure/docker/nginx/nginx.staging.conf` & `nginx.conf`)

- **TLS Edge:** Ports `80` (ACME + redirect to `443`) and `443` (TLS 1.2 / TLS 1.3, HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`).
- **Authentication Rate Limit (`5r/s`, `burst=5 nodelay`):** `/api/v1/auth/`, `/api/v1/patients/recovery`, `/api/v1/patients/otp`.
- **General API Rate Limit (`30r/s`, `burst=20 nodelay`):** `/api/` -> `backend:8000`.
- **Read-Only Parity Probe:** `/nest-health` -> `backend-nest:4000/api/v1/health` (staging config).
- **Request Correlation:** `proxy_set_header X-Request-ID $request_id;` forwarded to upstream FastAPI and NestJS.
- **Access Log Hygiene:** Custom Nginx `main` log format logs `id=$request_id group=$traffic_group method=$request_method status=$status bytes=$body_bytes_sent rt=$request_time` without query strings, patient IDs, or authorization headers.

## 2. Verification Status

- Both `nginx.conf` and `nginx.staging.conf` were updated and inspected.
- Live Nginx container execution was **NOT EXECUTED** on this Windows host because `nginx` and `docker` are not installed locally.
