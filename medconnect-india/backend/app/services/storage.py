import json
import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional

# Base directory for local encrypted report storage
STORAGE_ROOT = Path(__file__).resolve().parent.parent.parent / "data" / "reports"
STORAGE_ROOT.mkdir(parents=True, exist_ok=True)


def save_encrypted_report_payload(
    report_id: uuid.UUID,
    ciphertext_b64: str,
    nonce_b64: str,
    signer_public_key_hex: str = "",
    signed_payload: str = ""
) -> str:
    """Persists encrypted report payload (AES-256-GCM ciphertext + nonce + signer public key + canonical payload) to storage.
    
    Returns the relative storage key.
    """
    key = f"reports/{report_id}.json"
    file_path = STORAGE_ROOT / f"{report_id}.json"
    
    payload = {
        "report_id": str(report_id),
        "ciphertext": ciphertext_b64,
        "nonce": nonce_b64,
        "signer_public_key_hex": signer_public_key_hex,
        "signed_payload": signed_payload,
    }
    
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(payload, f)
        
    return key


def load_encrypted_report_payload(storage_key: str) -> Optional[Dict[str, Any]]:
    """Loads encrypted report payload from storage key with strict path-traversal prevention."""
    # Check if direct inline enc: payload
    if storage_key.startswith("enc:"):
        parts = storage_key.split(":")
        if len(parts) >= 3:
            return {
                "ciphertext": parts[1],
                "nonce": parts[2],
                "signer_public_key_hex": parts[3] if len(parts) > 3 else ""
            }
            
    # Resolve file path safely and prevent directory traversal
    clean_name = os.path.basename(storage_key)
    file_path = (STORAGE_ROOT / clean_name).resolve()
    
    # Path traversal check: must reside strictly within STORAGE_ROOT
    root_resolved = STORAGE_ROOT.resolve()
    try:
        file_path.relative_to(root_resolved)
    except ValueError:
        return None
        
    if not file_path.exists() or not file_path.is_file():
        return None
        
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return {
            "ciphertext": data.get("ciphertext", ""),
            "nonce": data.get("nonce", ""),
            "signer_public_key_hex": data.get("signer_public_key_hex", ""),
            "signed_payload": data.get("signed_payload", ""),
        }
