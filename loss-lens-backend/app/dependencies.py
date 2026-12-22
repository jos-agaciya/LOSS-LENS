from collections.abc import Generator
import jwt
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from app.database.connection import SessionLocal
from app.config import settings
from app.models.user import User


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


from fastapi import Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.enums import Role
from app.models import Ticket

bearer = HTTPBearer(auto_error=False)
managers = {Role.ADMIN, Role.ANALYST}
officers = {Role.DESK_OFFICER,Role.REGISTRY_OFFICER,Role.ENGINEERING_OFFICER,Role.VIGILANCE_OFFICER}
writers = managers | officers
readers = writers | {Role.AUDITOR}
policies = {
 **dict.fromkeys("me list_feeders feeder_detail feeder_transformers feeder_trend list_transformers transformer_detail transformer_history transformer_explanations inspections meter_next evaluation baselines coverage data_quality feeder_quality adjusted_loss feeder_adjusted_loss list_runs run_detail run_manifest".split(),readers|{Role.VIEWER}),
 **dict.fromkeys("list_tickets ticket_detail get_ticket evidence_list download_evidence queues queue_team".split(),readers),
 **dict.fromkeys("create_ticket update_ticket upload_evidence intervene request_verification".split(),writers),
 **dict.fromkeys("start_pipeline close_ticket reopen_ticket".split(),managers),
 "audit_list":{Role.ADMIN,Role.AUDITOR},"audit_resource":{Role.ADMIN,Role.AUDITOR},"demo_status":{Role.ADMIN}
}

def scope(user, team=None):
    if user.role in officers:
        if not user.team or user.role.value != user.team.value+"_OFFICER" or (team and team.upper()!=user.team.value):
            raise HTTPException(403,"Team access denied")
        return user.team.value
    return team

def authenticate(token,db,request):
    if not token: raise HTTPException(401,"Bearer token required",headers={"WWW-Authenticate":"Bearer"})
    try:
        payload=jwt.decode(token,settings.secret_key,algorithms=[settings.jwt_algorithm],options={"require":["sub","exp"]})
    except jwt.PyJWTError:
        raise HTTPException(401,"Invalid or expired token")
    user=db.query(User).filter_by(username=payload["sub"],is_active=True).first()
    if not user: raise HTTPException(401,"Unknown or inactive account")
    request.state.actor=user.id
    if user.role not in policies.get(request.scope["endpoint"].__name__,set()):
        raise HTTPException(403,"Role access denied")
    scope(user)
    if tid:=request.path_params.get("ticket_id"):
        ticket=db.get(Ticket,tid)
        if not ticket: raise HTTPException(404,"Ticket not found")
        scope(user,ticket.owner_team)
    return user

def get_current_user(request:Request,credentials:HTTPAuthorizationCredentials|None=Depends(bearer),db:Session=Depends(get_db)):
    return authenticate(credentials.credentials if credentials else None,db,request)
