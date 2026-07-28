from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from datetime import datetime

class RenderStateHash(BaseModel):
    texture_hash: str = ""
    pattern_hash: str = ""
    warp_hash: str = ""
    composite_hash: str = ""

class RenderHistoryNode(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    render_config: Dict[str, Any] = Field(default_factory=dict)
    composite_config: Dict[str, Any] = Field(default_factory=dict)
