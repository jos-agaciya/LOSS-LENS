from fastapi import APIRouter, Depends
from app.dependencies import get_current_user
from app.api.routes import health, feeders, transformers, queues, inspections, meter_next, evaluation, data_quality, pipeline, tickets, adjusted_loss, audit, auth, demo

router = APIRouter()
router.include_router(health.router)
router.include_router(feeders.router,dependencies=[Depends(get_current_user)])
router.include_router(transformers.router,dependencies=[Depends(get_current_user)])
router.include_router(queues.router,dependencies=[Depends(get_current_user)])
router.include_router(inspections.router,dependencies=[Depends(get_current_user)])
router.include_router(meter_next.router,dependencies=[Depends(get_current_user)])
router.include_router(evaluation.router,dependencies=[Depends(get_current_user)])
router.include_router(data_quality.router,dependencies=[Depends(get_current_user)])
router.include_router(pipeline.router,dependencies=[Depends(get_current_user)])
router.include_router(tickets.router,dependencies=[Depends(get_current_user)])
router.include_router(adjusted_loss.router,dependencies=[Depends(get_current_user)])
router.include_router(audit.router,dependencies=[Depends(get_current_user)])
router.include_router(auth.router)
router.include_router(demo.router,dependencies=[Depends(get_current_user)])
