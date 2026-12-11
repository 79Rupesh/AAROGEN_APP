"""Permanent numeric card format. Revision 0019 also uses this versioned codec."""

import re
import secrets


def check_digit(payload: str) -> str:
    """Luhn check digit for a 13-digit payload, including leading zeroes."""
    total = 0
    for index, char in enumerate(payload):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return str(-total % 10)


def generate() -> str:
    payload = f"{secrets.randbelow(10**13):013d}"
    return payload + check_digit(payload)


def valid(value: str) -> bool:
    return bool(re.fullmatch(r"[0-9]{14}", value)) and value[-1] == check_digit(value[:-1])
