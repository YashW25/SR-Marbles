import io
import logging
from PIL import Image, ImageOps
from app.core.exceptions import DomainException

logger = logging.getLogger(__name__)

class ImageProcessor:
    """Handles normalizing images before AI processing."""
    
    MAX_WORKING_DIMENSION = 2048
    
    @classmethod
    def preprocess(cls, file_bytes: bytes) -> bytes:
        """
        Normalizes the image:
        - Corrects orientation based on EXIF
        - Converts to RGB (removes alpha)
        - Resizes maintaining aspect ratio if larger than MAX_WORKING_DIMENSION
        
        Returns working image bytes (JPEG).
        """
        try:
            logger.info("Preprocessing: Opening image")
            img = Image.open(io.BytesIO(file_bytes))
            
            # 1. Correct Orientation
            logger.info("Preprocessing: Correcting orientation")
            img = ImageOps.exif_transpose(img)
            
            # 2. Convert to RGB (drops alpha if PNG)
            logger.info(f"Preprocessing: Converting to RGB from {img.mode}")
            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[3]) # paste using alpha as mask
                img = background
            else:
                img = img.convert('RGB')
                
            # 3. Resize if too large
            logger.info(f"Preprocessing: Resizing (current size: {img.size})")
            if max(img.size) > cls.MAX_WORKING_DIMENSION:
                img.thumbnail((cls.MAX_WORKING_DIMENSION, cls.MAX_WORKING_DIMENSION), Image.Resampling.LANCZOS)
                
            # Save to bytes
            logger.info("Preprocessing: Saving to JPEG bytes")
            output_io = io.BytesIO()
            img.save(output_io, format="JPEG", quality=90)
            result_bytes = output_io.getvalue()
            logger.info(f"Preprocessing: Success ({len(result_bytes)} bytes generated)")
            return result_bytes
            
        except Exception as e:
            raise DomainException("PREPROCESSING_FAILED", f"Failed to normalize image: {str(e)}", 500)
