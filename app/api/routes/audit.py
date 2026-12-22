from app.schemas.common import ApiResponse
from app.schemas.audit import AuditRead
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db, get_current_user
from app.models import AuditLog
from app.core.enums import Role

router = APIRouter(prefix="/audit", tags=["audit"])


def read_allowed(user):
    return user.role in (Role.ADMIN, Role.AUDITOR)


@router.get("",response_model=ApiResponse[list[AuditRead]],response_model_exclude_unset=True)
def audit_list(resource_type: str | None = None, resource_id: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if not read_allowed(user): raise HTTPException(403, "Auditor or administrator access required")
    query = db.query(AuditLog)
    if resource_type: query = query.filter(AuditLog.resource_type == resource_type)
    if resource_id: query = query.filter(AuditLog.resource_id == resource_id)
    rows = query.order_by(AuditLog.timestamp.desc()).all()
    return {"success": True, "data": [{"id": r.id, "actor_id": r.actor_id, "action": r.action, "resource_type": r.resource_type, "resource_id": r.resource_id, "previous_state": r.previous_state, "new_state": r.new_state, "request_id": r.request_id, "timestamp": r.timestamp} for r in rows], "meta": {"is_mock": False}}


@router.get("/{resource_type}/{resource_id}",response_model=ApiResponse[list[AuditRead]],response_model_exclude_unset=True)
def audit_resource(resource_type: str, resource_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return audit_list(resource_type, resource_id, db, user)
