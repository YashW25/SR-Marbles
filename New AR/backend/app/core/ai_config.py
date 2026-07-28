import os
from pydantic import BaseModel

class AIConfig(BaseModel):
    # Image Validation
    blur_threshold: float = 50.0  # Variance of Laplacian, lower is blurrier
    
    # Model Thresholds
    yolo_confidence_threshold: float = 0.5
    yolo_nms_threshold: float = 0.45
    
    segformer_confidence_threshold: float = 0.5
    
    # Instance Processing
    min_object_size_ratio: float = 0.01  # 1% of image area
    mask_smoothing_iterations: int = 2
    polygon_simplification_epsilon: float = 2.0

class DevelopmentAIConfig(AIConfig):
    blur_threshold: float = 10.0  # Relaxed for dummy images
    yolo_confidence_threshold: float = 0.2
    segformer_confidence_threshold: float = 0.1
    mask_smoothing_iterations: int = 1

class StagingAIConfig(AIConfig):
    blur_threshold: float = 30.0
    yolo_confidence_threshold: float = 0.4
    segformer_confidence_threshold: float = 0.2

class ProductionAIConfig(AIConfig):
    blur_threshold: float = 50.0
    yolo_confidence_threshold: float = 0.5
    segformer_confidence_threshold: float = 0.3
    mask_smoothing_iterations: int = 2

def get_ai_config(environment: str = None) -> AIConfig:
    if environment is None:
        try:
            from app.core.config import settings
            environment = settings.ENVIRONMENT
        except ImportError:
            environment = os.getenv("ENVIRONMENT", "development")
            
    environment = environment.lower()
    if environment == "production":
        return ProductionAIConfig()
    elif environment == "staging":
        return StagingAIConfig()
    else:
        return DevelopmentAIConfig()

ai_config = get_ai_config()
