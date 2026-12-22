from datetime import datetime
from pydantic import BaseModel


class AuditRead(BaseModel):
    id: str
    actor_id: str | None
    action: str
    resource_type: str
    resource_id: str
    previous_state: dict | None
    new_state: dict | None
    request_id: str | None
    timestamp: datetime
