from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CanonicalConsumerRecord(BaseModel):
    model_config = ConfigDict(extra="allow")

    consumer_id: str
    transformer_id: Optional[str] = None
    feeder_id: Optional[str] = None
    billing_start: Optional[date] = None
    billing_end: Optional[date] = None
    billed_kwh: Optional[float] = Field(default=None)
    reading_type: Optional[str] = "normal"
    consumer_class: str = "unknown"
    source_type: Literal["real", "simulated"] = "real"
    feeder_input_kwh: Optional[float] = None
    metered_status: Optional[str] = None
    smart_meter_profile: Optional[str] = None
    asset_rating: Optional[float] = None
