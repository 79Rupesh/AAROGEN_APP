"""Validation for standard padded and historical unpadded X25519 public keys."""
import base64
import binascii


def public_vault_key(value: str | None, *, preserve_encoding: bool = False) -> str | None:
    if not value:
        return None
    text = value.strip()
    if len(text) not in (43, 44):
        return None
    try:
        raw = base64.b64decode(text + ("=" if len(text) == 43 else ""), validate=True)
    except (ValueError, binascii.Error):
        return None
    canonical = base64.b64encode(raw).decode("ascii")
    if len(raw) != 32 or not any(raw) or text not in (canonical, canonical[:-1]):
        return None
    return text if preserve_encoding else canonical
