from datetime import datetime
from pydantic import BaseModel
from app.schemas.finding import FindingRead
from app.core.enums import PipelineStatus

class Token(BaseModel):
    access_token:str
    token_type:str
    expires_in_minutes:int

class Health(BaseModel):
    status:str
    version:str
    database:str
    integration_mode:str
    is_mock:bool

class Demo(BaseModel):
    demo_mode:bool
    dataset_mode:str
    integration_mode:str
    is_mock:bool
    demo_seed:int

class Accepted(BaseModel):
    run_id:str
    status:PipelineStatus

class Artifact(BaseModel):
    file:str
    sha256:str
    rows:int|None=None
    schema_version:str|None=None

class Manifest(BaseModel):
    run_id:str
    schema_version:str
    files:dict[str,Artifact]
    manifest_sha256:str
    manifest_file_sha256:str|None=None

class Attachment(BaseModel):
    id:str
    sha256:str
    original_filename:str
    uploaded_at:datetime|None=None
    evidence_type:str|None=None
    version:int|None=None

class Summary(BaseModel):
    id:str
    ticket_number:str
    status:str

class Queue(BaseModel):
    finding:FindingRead
    ticket:Summary|None

class Trend(BaseModel):
    analysis_start:datetime
    analysis_end:datetime
    atc_loss_pct:float|None
    trend:str
    run_id:str

class Explanation(BaseModel):
    dtr_id:str
    cause_hypotheses:list[str]
    explanations:list[str]

class Baselines(BaseModel):
    feeder_balance_baseline:dict
    proportional_allocation_baseline:dict
    random_inspection_baseline:dict

class Coverage(BaseModel):
    empirical_90_interval_coverage:float|None
    error_vs_metering_coverage:list[dict]
    ground_truth_available:bool
