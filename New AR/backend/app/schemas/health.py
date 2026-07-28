from typing import List
from pydantic import BaseModel

class HealthResponse(BaseModel):
    status: str
    version: str
    gpu_available: bool
    models_loaded: List[str]
