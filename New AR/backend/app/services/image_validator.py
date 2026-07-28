import cv2
import numpy as np
from app.core.exceptions import DomainException

class ImageValidator:
    """Validates image quality constraints (resolution, blur, exposure)."""
    
    MIN_RESOLUTION = 256
    MAX_RESOLUTION = 8192
    
    @classmethod
    def get_blur_threshold(cls) -> float:
        from app.core.ai_config import ai_config
        return ai_config.blur_threshold
    
    @classmethod
    def validate_quality(cls, file_bytes: bytes) -> bool:
        """
        Validates image bytes for quality constraints.
        Raises DomainException if invalid.
        """
        nparr = np.frombuffer(file_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise DomainException("CORRUPTED_IMAGE", "The image file is corrupted or unsupported.", 415)
            
        height, width, _ = img.shape
        resolution = width * height
        
        if width < cls.MIN_RESOLUTION or height < cls.MIN_RESOLUTION:
            raise DomainException("RESOLUTION_TOO_LOW", f"Image must be at least {cls.MIN_RESOLUTION}x{cls.MIN_RESOLUTION}.", 400)
            
        if width > cls.MAX_RESOLUTION or height > cls.MAX_RESOLUTION:
            raise DomainException("RESOLUTION_TOO_HIGH", f"Image exceeds maximum dimensions ({cls.MAX_RESOLUTION}).", 400)
            
        # Blur detection using variance of Laplacian
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        if laplacian_var < cls.get_blur_threshold():
            raise DomainException("IMAGE_TOO_BLURRY", "The image is too blurry for accurate AI analysis.", 400)
            
        # Basic exposure check
        mean_brightness = np.mean(gray)
        if mean_brightness < 20:
            raise DomainException("IMAGE_UNDEREXPOSED", "The image is too dark.", 400)
        if mean_brightness > 240:
            raise DomainException("IMAGE_OVEREXPOSED", "The image is too bright.", 400)
            
        return True
