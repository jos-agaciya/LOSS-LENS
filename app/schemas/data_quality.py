from pydantic import BaseModel


class DataQualityRead(BaseModel):
    feeder_id: str
    record_count: int
    missing_value_counts: dict[str, int] = {}
    missing_value_percentage: float
    invalid_records: int
    duplicate_records: int
    billing_alignment_status: str
    estimated_bill_count: int
    catch_up_bill_count: int
    mapping_issue_count: int
    dtr_metering_coverage_pct: float
    quality_score: float
    warnings: list[str] = []
    run_id: str
