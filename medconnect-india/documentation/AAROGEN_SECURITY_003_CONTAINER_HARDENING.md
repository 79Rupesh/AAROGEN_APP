# AAROGEN — SECURITY-003 Container Hardening

- **`infrastructure/docker/docker-compose.yml` Hardened:**
  - Removed `MIGRATION_DATABASE_URL` (`medconnect_migrator`) from the runtime `backend` service so runtime containers hold only `medconnect_app_user` (`NOBYPASSRLS`).
  - Added `cap_drop: [ALL]` to `postgres` alongside `no-new-privileges:true`.
  - Verified valid YAML syntax via `yaml.safe_load`.
- **`infrastructure/docker/docker-compose.staging.yml` Verified:**
  - Uses `postgres:18.4-bookworm`, `redis:7.4-alpine` (non-root `user: redis`, `requirepass`), `cap_drop: [ALL]`, `no-new-privileges:true`, `read_only: true`, `tmpfs: [/tmp]`, `init: true`, and separate `migrate` job (`restart: "no"`).
- **Live Docker / WSL Runtime:** **BLOCKED** (`docker` `NOT_FOUND`; WSL administrator installation previously canceled).
