from fastapi import APIRouter
from app.schemas.health import HealthResponse

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
async def check_health():
    """
    Check backend health status.
    Returns general app status and loaded AI models (none loaded in Phase 1).
    """
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        gpu_available=False, # Placeholder for Phase 4
        models_loaded=[] # Placeholder for Phase 4
    )
