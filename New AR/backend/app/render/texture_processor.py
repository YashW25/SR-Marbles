import cv2
import numpy as np
from typing import Tuple
from app.services.storage import resolve_local_path

class TextureProcessor:
    @staticmethod
    def load_and_normalize_texture(path: str) -> np.ndarray:
        """
        Loads an image texture, normalizes it to RGB.
        Supports PNG, JPEG, WEBP.
        """
        path = resolve_local_path(path)
        img = cv2.imread(path, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"Failed to load texture at {path}")
            
        # Convert BGR to RGB
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        return img
