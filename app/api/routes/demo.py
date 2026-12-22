from app.schemas.common import ApiResponse
from app.schemas.responses import Demo
from fastapi import APIRouter
from app.config import settings

router = APIRouter(prefix="/demo", tags=["demo"])


@router.get("/status",response_model=ApiResponse[Demo],response_model_exclude_unset=True)
def demo_status():
    return {"success": True, "data": {"demo_mode": settings.demo_mode, "dataset_mode": settings.dataset_mode, "integration_mode": settings.integration_mode, "is_mock": settings.integration_mode == "mock", "demo_seed": settings.demo_seed}}
