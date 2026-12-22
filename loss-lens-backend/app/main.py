from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.core.logging import configure_logging
from app.database.init_db import init_db
from app.database.connection import engine
from app.database.base import Base
from app.api.router import router
from app.core.exceptions import AppException


@asynccontextmanager
async def lifespan(app: FastAPI):
    _ = settings.secret_key
    configure_logging()
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    openapi_url=f"{settings.api_prefix}/openapi.json",
    docs_url="/docs",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    expose_headers=["X-Request-ID"],
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type","If-Match"],
)
app.include_router(router, prefix=settings.api_prefix)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content={"success": False, "error": {"code": exc.code, "message": exc.message, "details": exc.details}})

import uuid, logging
from app.core.events import correlation
from sqlalchemy.orm.exc import StaleDataError
from sqlalchemy.exc import IntegrityError
from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    return JSONResponse({"detail":[{"loc":err["loc"],"type":err["type"]} for err in exc.errors()]},422)

@app.exception_handler(IntegrityError)
@app.exception_handler(StaleDataError)
async def conflict(request,exc):
    return JSONResponse({"detail":"Concurrent or duplicate update"},409)

@app.middleware("http")
async def correlate(request,call_next):
    key=str(uuid.uuid4())
    token=correlation.set(key)
    try:
        response=await call_next(request)
        response.headers["X-Request-ID"]=key
        if response.status_code in (401,403):
            logging.warning("Denied %s actor=%s route=%s request=%s",response.status_code,getattr(request.state,"actor","anonymous"),getattr(request.scope.get("route"),"path","unknown"),key)
        return response
    finally:
        correlation.reset(token)

from fastapi.routing import APIRoute
from app.dependencies import authenticate,policies
from app.database.connection import SessionLocal
from starlette.concurrency import run_in_threadpool

def guard(inner):
    # Check access before Starlette parses or spools multipart bodies.
    async def protected(scope,receive,send):
        request=Request(scope)
        def check_access():
            scheme,_,token=request.headers.get("Authorization","").partition(" ")
            with SessionLocal() as db:
                authenticate(token if scheme.lower()=="bearer" else None,db,request)
        await run_in_threadpool(check_access)
        await inner(scope,receive,send)
    return protected

for route in app.routes:
    if isinstance(route,APIRoute) and route.name not in {"health","login"}:
        route.app=guard(route.app)
        route.description+=" Allowed roles - "+", ".join(sorted(r.value for r in policies.get(route.name,())))
        if route.name=="upload_evidence": route.responses[413]={"description":"File too large"}
        if route.name=="start_pipeline": route.responses[503]={"description":"Adapter unavailable"}
        route.responses.update({401:{"description":"Missing or invalid token"},403:{"description":"Role or team denied"},404:{"description":"Resource unavailable"},409:{"description":"State, version, integrity or reconciliation conflict"}})
