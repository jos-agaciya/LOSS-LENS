from app.schemas.common import ApiResponse
from app.schemas.responses import Health
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.config import settings

router = APIRouter(tags=["health"])


@router.get("/health",response_model=ApiResponse[Health],response_model_exclude_unset=True)
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"success": True, "data": {"status": "ok", "version": settings.app_version, "database": "available", "integration_mode": settings.integration_mode, "is_mock": settings.integration_mode == "mock"}, "meta": {"is_mock": settings.integration_mode == "mock"}}
