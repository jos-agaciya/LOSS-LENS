from datetime import datetime
from app.schemas.responses import Manifest
from pydantic import BaseModel,AwareDatetime
from app.config import settings
from app.core.enums import PipelineStatus


class PipelineRunRequest(BaseModel):
    dataset_mode: str = settings.dataset_mode
    integration_mode: str = settings.integration_mode
    dataset_version: str = "demo-1.0"
    analysis_start: AwareDatetime | None = None
    analysis_end: AwareDatetime | None = None
    seed: int = settings.demo_seed


class PipelineRunRead(BaseModel):
    run_id: str
    dataset_mode: str
    integration_mode: str
    dataset_version: str
    dataset_hash: str
    schema_version: str
    module_versions: dict[str, str]
    analysis_start: datetime
    analysis_end: datetime
    status: PipelineStatus
    current_stage: str | None
    progress_pct: float
    started_at: datetime
    completed_at: datetime | None
    error_message: str | None
    output_manifest: Manifest | None
    created_by: str | None
