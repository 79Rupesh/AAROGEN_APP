import logging
import re
import json
import sys
from typing import Any, Dict


# Regex patterns for sensitive medical and personal data
PATTERNS_TO_REDACT = [
    # Authorization / Bearer tokens
    (re.compile(r'(Bearer\s+)[A-Za-z0-9\-_=]+\.[A-Za-z0-9\-_=]+\.?[A-Za-z0-9\-_.+/=]*', re.IGNORECASE), r'\1[REDACTED_JWT]'),
    # Passwords in JSON / query / form
    (re.compile(r'("(?:password|secret|key|private_key|token)":\s*")([^"]+)(")', re.IGNORECASE), r'\1[REDACTED]\3'),
    (re.compile(r'((?:password|secret|key|token)=)([^&\s]+)', re.IGNORECASE), r'\1[REDACTED]'),
    # Printed AAROGEN Health IDs.
    (re.compile(r'\b(?:[0-9]{14}|MC-P-(?:[A-Z2-9]{5}-){4}[A-Z2-9]{6}-[A-Z2-9])\b'), '[REDACTED_HEALTH_ID]'),
    # Indian Aadhaar number (xxxx xxxx xxxx or 12 continuous digits)
    (re.compile(r'\b[2-9]{1}[0-9]{3}[-\s]?[0-9]{4}[-\s]?[0-9]{4}\b'), r'[REDACTED_AADHAAR]'),
    # Indian Phone numbers (+91 xxxxx xxxxx or 10-digit mobile starting with 6-9)
    (re.compile(r'(?<![A-Za-z0-9])(?:\+91[-\s]?)?[6-9]\d{9}\b'), r'[REDACTED_PHONE]'),
    # Email addresses
    (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'), r'[REDACTED_EMAIL]')
]


def redact_sensitive_text(text: str) -> str:
    """Applies sanitization regexes across any log string."""
    sanitized = text
    for pattern, replacement in PATTERNS_TO_REDACT:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class SensitiveDataFilter(logging.Filter):
    """Log filter that redacts sensitive healthcare and auth information."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_sensitive_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: (redact_sensitive_text(str(v)) if isinstance(v, str) else v)
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_sensitive_text(str(arg)) if isinstance(arg, str) else arg
                    for arg in record.args
                )
        return True


class JSONFormatter(logging.Formatter):
    """Structured JSON formatter for production log aggregation."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
        }
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_obj)


def setup_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """Configures root and application loggers with redaction and formatting."""
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Clear existing handlers
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(SensitiveDataFilter())

    if log_format.lower() == "json":
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s")
        )

    root_logger.addHandler(handler)

    # Silence verbose 3rd party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


logger = logging.getLogger("medconnect")
