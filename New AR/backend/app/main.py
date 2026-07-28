import os
import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import setup_middleware
from app.core.exceptions import setup_exception_handlers
from app.api.v1.api import api_router

# Initialize logging
setup_logging(settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        description="AI Tile Visualizer Backend API",
        version="1.0.0",
    )

    # Setup Middleware
    setup_middleware(app)

    # Setup Exception Handlers
    setup_exception_handlers(app)

    # Mount static files directory
    os.makedirs(settings.LOCAL_STORAGE_DIR, exist_ok=True)
    app.mount("/static", StaticFiles(directory=settings.LOCAL_STORAGE_DIR), name="static")

    # Include routers
    app.include_router(api_router, prefix=settings.API_V1_STR)

    return app

app = create_app()

@app.on_event("startup")
async def startup_event():
    logger.info(f"Starting up {settings.PROJECT_NAME} in {settings.ENVIRONMENT} mode.")
    # Initialize DB connections, models, etc. here later

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down application.")
    # Cleanup resources here
