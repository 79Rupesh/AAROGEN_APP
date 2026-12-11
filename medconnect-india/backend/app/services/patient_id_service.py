"""AAROGEN card issuance and printed legacy card validation."""

import re
import secrets

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditEvent
from app.models.patient import GlobalPatient
from app.services import health_id_v1

# Crockford / Base32 unambiguous alphabet (32 characters, 5 bits per character)
# Omits 0, 1, I, O to eliminate manual transcription and visual confusion errors.
CROCKFORD_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
ALPHABET_MAP = {char: idx for idx, char in enumerate(CROCKFORD_ALPHABET)}

# Format: MC-P-XXXXX-XXXXX-XXXXX-XXXXX-XXXXXX-C
# 4 groups of 5 chars + 1 group of 6 chars = 26 Crockford chars (130 bits entropy >= 128 bits)
# Followed by 1 mod-32 checksum character C. Total string length = 35 chars.
PATIENT_ID_REGEX = re.compile(
    r"^MC-P-[2-9A-HJ-NP-Z]{5}-[2-9A-HJ-NP-Z]{5}-[2-9A-HJ-NP-Z]{5}-[2-9A-HJ-NP-Z]{5}-[2-9A-HJ-NP-Z]{6}-[2-9A-HJ-NP-Z]$"
)


def compute_checksum(data_chars: str) -> str:
    """Computes a Mod-32 weighted checksum over the 26 data characters.

    Uses odd weights coprime to 32 (gcd(weight, 32) == 1) across all positions.
    This guarantees 100% mathematical detection of any single-character substitution error
    at every position in the identifier.
    """
    total = 0
    # Odd weights coprime to 32: gcd(w, 32) = 1 ensures an invertible map on Z_32
    weights = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31]
    for idx, char in enumerate(data_chars):
        val = ALPHABET_MAP.get(char, 0)
        weight = weights[idx % len(weights)]
        total = (total + val * weight) % 32
    return CROCKFORD_ALPHABET[total]


class PatientIDService:
    """Service for generating, validating, and formatting permanent MedConnect Patient IDs."""

    generate_permanent_patient_id = staticmethod(health_id_v1.generate)

    @staticmethod
    def matches_reference(value: str):
        reference = value.strip().upper()
        return or_(GlobalPatient.permanent_patient_id == reference,
                   GlobalPatient.legacy_patient_id == reference)

    @classmethod
    async def issue(cls, patient: GlobalPatient, session: AsyncSession, *, user_id=None) -> str:
        """Allocate once under a row lock and retry only the public ID unique index."""
        await session.flush()
        await session.refresh(patient, ["permanent_patient_id"], with_for_update=True)
        if patient.permanent_patient_id:
            return patient.permanent_patient_id

        for _ in range(8):
            try:
                async with session.begin_nested():
                    patient.permanent_patient_id = cls.generate_permanent_patient_id()
                    await session.flush()
                break
            except IntegrityError as exc:
                if getattr(exc.orig.diag, "constraint_name", None) != "ix_global_patients_permanent_patient_id":
                    raise
        else:
            raise HTTPException(503, "A Health ID could not be allocated. Please try again.")

        session.add(AuditEvent(user_id=user_id, event_type="HEALTH_ID_ISSUED",
                               details={"global_patient_id": str(patient.id)}))
        return patient.permanent_patient_id

    @classmethod
    def validate_patient_id(cls, patient_id: str) -> bool:
        """Validates that a Patient ID conforms to format, regex, and mod-32 checksum.

        Returns:
            True if valid, False otherwise.
        """
        if not patient_id or not isinstance(patient_id, str):
            return False

        clean_id = patient_id.strip().upper()
        if health_id_v1.valid(clean_id):
            return True
        if not PATIENT_ID_REGEX.fullmatch(clean_id):
            return False

        parts = clean_id.split("-")
        # ['MC', 'P', part1, part2, part3, part4, part5, checksum]
        if len(parts) != 8:
            return False

        data_payload = "".join(parts[2:7])
        if len(data_payload) != 26:
            return False

        checksum = parts[7]
        expected_checksum = compute_checksum(data_payload)
        return secrets.compare_digest(checksum, expected_checksum)

    @classmethod
    def generate_qr_payload(cls, patient_id: str, patient_name: str = "") -> dict:
        """Generates a secure, non-sensitive, versioned QR payload.
        
        CRITICAL PRIVACY GUARANTEE:
        Does NOT embed any patient names, phone numbers, medical records, or private keys.
        The QR code is strictly an opaque pointer to the verified Patient ID.
        """
        clean_id = patient_id.strip().upper()
        return {
            "v": 1,
            "type": "MEDCONNECT_PATIENT_CARD",
            "pid": clean_id,
            "issuer": "MedConnect India National Network"
        }
