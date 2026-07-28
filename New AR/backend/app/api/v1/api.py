from fastapi import APIRouter

from app.api.v1.endpoints import (
    health, upload, scenes, analysis, geometry,
    render, composite, interactive,
    projects, export, batch, share,
)

api_router = APIRouter()

# Core endpoints
api_router.include_router(health.router, tags=["health"])
api_router.include_router(upload.router, tags=["upload"])
api_router.include_router(scenes.router, prefix="/scenes", tags=["scenes"])
api_router.include_router(analysis.router, prefix="/scenes", tags=["analysis"])
api_router.include_router(geometry.router, prefix="/scenes", tags=["geometry"])
api_router.include_router(render.router, prefix="/scenes", tags=["render"])
api_router.include_router(composite.router, prefix="/scenes", tags=["composite"])
api_router.include_router(interactive.router, prefix="/scenes", tags=["interactive"])

# Phase 8 endpoints
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(export.router, prefix="/scenes", tags=["export"])
api_router.include_router(batch.router, prefix="/scenes", tags=["batch"])
api_router.include_router(share.router, prefix="", tags=["share"])
