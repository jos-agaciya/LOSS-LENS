import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from app.models import AuditLog

correlation=ContextVar("request_id",default=None)

def event(db,actor,action,kind,key,new,previous=None):
    db.add(AuditLog(id=str(uuid.uuid4()),actor_id=actor,action=action,resource_type=kind,
        resource_id=key,previous_state=previous,new_state=new,request_id=correlation.get() or str(uuid.uuid4()),
        timestamp=datetime.now(timezone.utc)))
