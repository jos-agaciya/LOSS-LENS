from app.schemas.common import ApiResponse
from app.schemas.responses import Token
from app.schemas.user import UserRead
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.dependencies import get_db, get_current_user
from app.schemas.user import LoginRequest
from app.models import User
from app.core.security import verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login",response_model=ApiResponse[Token],response_model_exclude_unset=True)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username, User.is_active == True).first()
    if (not settings.demo_mode and payload.password==payload.username.title()+"@123") or not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid username or password")
    token = create_access_token(user.username, user.role.value, user.team.value if user.team else None)
    return {"success": True, "data": {"access_token": token, "token_type": "bearer", "expires_in_minutes": settings.access_token_expire_minutes}, "meta": {"is_mock": False}}


@router.get("/me",response_model=ApiResponse[UserRead],response_model_exclude_unset=True)
def me(user: User = Depends(get_current_user)):
    return {"success": True, "data": {"id": user.id, "username": user.username, "role": user.role.value, "team": user.team.value if user.team else None, "is_active": user.is_active}, "meta": {"is_mock": False}}
