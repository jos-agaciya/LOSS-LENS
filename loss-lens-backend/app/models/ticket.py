from app.database.utc import UTCDateTime
from datetime import datetime
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    ticket_number: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    stable_case_key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    feeder_id: Mapped[str] = mapped_column(String(36), index=True)
    dtr_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    group_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    owner_team: Mapped[str] = mapped_column(String(20), index=True)
    assigned_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, default="OPEN")
    priority: Mapped[int] = mapped_column(Integer, default=3)
    baseline_gap_kwh: Mapped[float] = mapped_column(Float)
    latest_gap_kwh: Mapped[float | None] = mapped_column(Float, nullable=True)
    attached_energy_kwh: Mapped[float] = mapped_column(Float)
    verified_gap_reduction_kwh: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime())
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime())
    intervention_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    closure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    verification_run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


    __mapper_args__ = {"version_id_col": version}

class TicketFinding(Base):
    __tablename__ = "ticket_findings"
    ticket_id: Mapped[str] = mapped_column(String(36), ForeignKey("tickets.id", ondelete="CASCADE"), primary_key=True)
    finding_id: Mapped[str] = mapped_column(String(36), ForeignKey("findings.id", ondelete="CASCADE"), primary_key=True)

class Recovery(Base):
    __tablename__="recoveries"
    ticket_id: Mapped[str]=mapped_column(ForeignKey("tickets.id"),primary_key=True)
    scope: Mapped[str]=mapped_column(String,unique=True)
    observation_id: Mapped[str]=mapped_column(String,unique=True)
    run_id: Mapped[str]=mapped_column(ForeignKey("pipeline_runs.id"))
    amount: Mapped[float]=mapped_column(Float)
