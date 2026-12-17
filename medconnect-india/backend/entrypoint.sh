#!/bin/bash
set -e

echo "=== MedConnect India Backend Container Initializing ==="

# Wait for PostgreSQL to be ready
echo "Probing PostgreSQL connectivity..."
python - << 'EOF'
import os
import sys
import time
import socket
from urllib.parse import urlparse

db_url = os.getenv("DATABASE_URL") or os.getenv("MIGRATION_DATABASE_URL")
if not db_url:
    print("[ERROR] DATABASE_URL or MIGRATION_DATABASE_URL is not set.")
    sys.exit(1)

parsed = urlparse(db_url.replace("postgresql+psycopg://", "postgresql://"))
host = parsed.hostname or "127.0.0.1"
port = parsed.port or 5432

max_retries = 30
retry_delay = 2

for i in range(1, max_retries + 1):
    try:
        sock = socket.create_connection((host, port), timeout=3)
        sock.close()
        print(f"[OK] PostgreSQL is reachable at {host}:{port}")
        sys.exit(0)
    except Exception as exc:
        print(f"[WAIT] PostgreSQL at {host}:{port} not ready yet (attempt {i}/{max_retries}): {exc}")
        time.sleep(retry_delay)

print("[FATAL] Could not connect to PostgreSQL within timeout.")
sys.exit(1)
EOF

# Run database migrations using dedicated DDL migration credentials if provided
if [ -n "$MIGRATION_DATABASE_URL" ]; then
    echo "Executing Alembic database migrations with dedicated migration role..."
    DATABASE_URL="$MIGRATION_DATABASE_URL" alembic upgrade head
    unset MIGRATION_DATABASE_URL
    echo "[OK] Database migrations completed successfully."
else
    echo "[WARN] MIGRATION_DATABASE_URL not set. Skipping automatic in-container migration."
fi

echo "=== Starting MedConnect Application Service ==="
exec "$@"
