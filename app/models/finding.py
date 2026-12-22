from app.database.utc import UTCDateTime
from datetime import datetime
from sqlalchemy import DateTime, Float, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(36), index=True)
    feeder_id: Mapped[str] = mapped_column(String(36), index=True)
    dtr_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    group_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    cause_category: Mapped[str] = mapped_column(String(64))
    assigned_team: Mapped[str] = mapped_column(String(20))
    conservative_energy_kwh: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    priority: Mapped[int] = mapped_column()
    description: Mapped[str] = mapped_column(Text)
    analysis_start: Mapped[datetime] = mapped_column(UTCDateTime())
    analysis_end: Mapped[datetime] = mapped_column(UTCDateTime())
    provenance: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime())
