import uuid
from typing import Dict, Any, Optional
from app.core.logging import logger


class NotificationService:
    """Zero-PHI notification service dispatching opaque secure access tokens."""

    @staticmethod
    def generate_report_notification_message(
        laboratory_name: str,
        access_token: str,
        base_url: str = "https://medconnect.in/r"
    ) -> Dict[str, Any]:
        """Formats compliant SMS / WhatsApp message with ZERO medical details or patient names."""
        secure_link = f"{base_url}/{access_token}"
        message_body = (
            f"Hello. A new verified diagnostic document has been issued by {laboratory_name}. "
            f"Access your secure health vault using your registered mobile number: {secure_link} "
            f"(Link valid for 48 hours. MedConnect National Pathology Network)."
        )

        # Log audit without PII
        logger.info(
            "NOTIFICATION_DISPATCHED: channel=WhatsApp/SMS, lab=%s, token_prefix=%s",
            laboratory_name,
            access_token[:8]
        )

        return {
            "channel": "WHATSAPP_BUSINESS",
            "message": message_body,
            "secure_url": secure_link,
            "status": "QUEUED"
        }
