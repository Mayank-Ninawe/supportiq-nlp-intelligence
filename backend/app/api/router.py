\
from fastapi import APIRouter

from app.api.routes import analysis, capabilities, decision, extraction, health, system

api_router = APIRouter()
api_router.include_router(health.router)

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(system.router)
v1_router.include_router(capabilities.router)
v1_router.include_router(analysis.router)
v1_router.include_router(extraction.router)
v1_router.include_router(decision.router)

api_router.include_router(v1_router)
