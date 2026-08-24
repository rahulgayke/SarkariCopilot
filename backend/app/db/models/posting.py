import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base


class Posting(Base):
    __tablename__ = "postings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("sources.id"), index=True)
    external_id: Mapped[str | None] = mapped_column(String(200), index=True)
    post_name: Mapped[str] = mapped_column(String(500), nullable=False)
    department: Mapped[str | None] = mapped_column(String(300))
    state: Mapped[str | None] = mapped_column(String(80))
    total_vacancies: Mapped[int | None] = mapped_column(Integer)
    category_wise_vacancies: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    min_age: Mapped[int | None] = mapped_column(Integer)
    max_age: Mapped[int | None] = mapped_column(Integer)
    age_relaxation: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    qualification_codes: Mapped[list[dict]] = mapped_column(JSONB, default=list, nullable=False)
    application_start: Mapped[date | None] = mapped_column(Date)
    application_end: Mapped[date | None] = mapped_column(Date, index=True)
    fee: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    official_url: Mapped[str] = mapped_column(Text, nullable=False)
    notification_url: Mapped[str | None] = mapped_column(Text)
    extraction_confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    extraction_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    raw_document_path: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
