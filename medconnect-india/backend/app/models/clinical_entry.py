import uuid
from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class ClinicalEntry(Base, TimestampMixin):
    __tablename__ = "clinical_entries"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    consent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consent_grants.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    encrypted_details: Mapped[dict] = mapped_column(JSONB)
