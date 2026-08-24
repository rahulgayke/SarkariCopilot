import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    category: Mapped[str | None] = mapped_column(String(32))
    domicile_state: Mapped[str | None] = mapped_column(String(80))
    is_pwd: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    qualifications: Mapped[list[dict]] = mapped_column(JSONB, default=list, nullable=False)
    experience_months: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    preferred_states: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    preferred_departments: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User", back_populates="candidate_profile")
