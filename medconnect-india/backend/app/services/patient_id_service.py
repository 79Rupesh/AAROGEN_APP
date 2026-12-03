"""MedConnect India — Permanent Patient Health ID Service.

Provides cryptographically secure, permanent, globally unique Patient ID generation
derived from 17 bytes (136 bits) of CSPRNG randomness, encoded into 26 Crockford Base32
characters (130 bits entropy >= 128 bits requirement), with Modulo-32 weighted checksum.

Mathematical Properties:
1. Entropy:
   - Source: `secrets.token_bytes(17)` provides 136 bits of cryptographically secure pseudo-randomness.
   - Slicing: 26 characters in Crockford Base32 (32 = 2^5) represent exactly 130 bits (26 * 5 = 130 bits).
   - Uniformity & Unbiasedness: 2^136 = 2^6 * 2^130 = 64 * 32^26. Because 2^136 is an exact integer multiple
     of 2^130, each 130-bit value corresponds to exactly 64 values in the 136-bit space.
     Therefore, extracting the 130-bit integer from 17 bytes has ZERO modulo bias.
2. Checksum Algorithm:
   - Modulo-32 weighted sum using odd weights coprime to 32: gcd(w_i, 32) = 1.
   - Single-Character Substitution: 100% detection rate. Any single-character alteration
     produces Delta = (v' - v) * w_i != 0 (mod 32) since gcd(w_i, 32) = 1 and 0 < |v' - v| < 32.
   - Adjacent Transposition: 96.77% detection rate (960 out of 992 distinct adjacent pairs).
     Fails only when |v_{i+1} - v_i| = 16, where Delta = 2 * (v_{i+1} - v_i) = 32 = 0 (mod 32).
   - Security Limitation: The checksum is an error-detecting code for manual transcription errors,
     NOT a cryptographic authentication tag or MAC.
"""

import re
import secrets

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

    PREFIX = "MC-P"

    @classmethod
    def generate_permanent_patient_id(cls) -> str:
        """Generates a permanent Patient ID containing 130 bits of cryptographic entropy.

        Derived from 17 bytes (136 bits) of CSPRNG randomness from secrets.token_bytes(17).
        Unbiased 130-bit projection into 26 Crockford Base32 characters.

        Returns:
            Formatted string: e.g. MC-P-7K9AB-3D2EF-8X4GH-1J5KL-9M2NPQ-R
        """
        # 1. Generate 17 bytes (136 bits) from OS CSPRNG
        raw_bytes = secrets.token_bytes(17)

        # 2. Extract 130 bits with zero modulo bias: 2^136 = 64 * 2^130
        rand_int = int.from_bytes(raw_bytes, "big") & ((1 << 130) - 1)

        # 3. Project into 26 Crockford Base32 characters (5 bits each: 26 * 5 = 130 bits)
        chars = []
        for _ in range(26):
            chars.append(CROCKFORD_ALPHABET[rand_int & 0x1F])
            rand_int >>= 5

        data_string = "".join(chars)
        checksum_char = compute_checksum(data_string)

        part1 = data_string[0:5]
        part2 = data_string[5:10]
        part3 = data_string[10:15]
        part4 = data_string[15:20]
        part5 = data_string[20:26]  # 6 chars

        return f"{cls.PREFIX}-{part1}-{part2}-{part3}-{part4}-{part5}-{checksum_char}"

    @classmethod
    def validate_patient_id(cls, patient_id: str) -> bool:
        """Validates that a Patient ID conforms to format, regex, and mod-32 checksum.

        Returns:
            True if valid, False otherwise.
        """
        if not patient_id or not isinstance(patient_id, str):
            return False

        clean_id = patient_id.strip().upper()
        if not PATIENT_ID_REGEX.match(clean_id):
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
