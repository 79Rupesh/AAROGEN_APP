#!/bin/bash
set -e

# Generate Self-Signed TLS Certificates for Development / Testing
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CERTS_DIR="$SCRIPT_DIR/certs"

mkdir -p "$CERTS_DIR"

KEY_FILE="$CERTS_DIR/medconnect.key"
CRT_FILE="$CERTS_DIR/medconnect.crt"

if [ -f "$KEY_FILE" ] && [ -f "$CRT_FILE" ]; then
    echo "[INFO] Certificates already exist in $CERTS_DIR. Skipping generation."
    exit 0
fi

echo "Generating self-signed TLS certificates for localhost, 127.0.0.1, and medconnect.local..."

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout "$KEY_FILE" \
    -out "$CRT_FILE" \
    -subj "/CN=localhost/O=MedConnect India/C=IN" \
    -addext "subjectAltName=DNS:localhost,DNS:medconnect.local,IP:127.0.0.1"

chmod 600 "$KEY_FILE"
chmod 644 "$CRT_FILE"

echo "[SUCCESS] Generated self-signed TLS certificates:"
echo "  Private Key: $KEY_FILE"
echo "  Certificate: $CRT_FILE"
