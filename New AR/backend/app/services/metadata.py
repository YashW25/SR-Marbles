import io
from PIL import Image, ExifTags
import cv2
import numpy as np
from typing import Dict, Any, Tuple
from app.models.scene import SceneMetadata

class MetadataExtractor:
    
    @classmethod
    def extract(cls, file_bytes: bytes) -> SceneMetadata:
        """Extracts comprehensive metadata from an image."""
        
        metadata = SceneMetadata()
        metadata.file_size_bytes = len(file_bytes)
        
        # PIL for EXIF and basic dimensions
        try:
            img_pil = Image.open(io.BytesIO(file_bytes))
            metadata.width = img_pil.width
            metadata.height = img_pil.height
            metadata.resolution = img_pil.width * img_pil.height
            metadata.mime_type = Image.MIME.get(img_pil.format, "application/octet-stream")
            
            exif_data = img_pil.getexif()
            if exif_data:
                exif_dict = {}
                for tag_id, value in exif_data.items():
                    tag = ExifTags.TAGS.get(tag_id, tag_id)
                    # Filter out non-serializable bytes and IFDRationals
                    if not isinstance(value, bytes) and str(type(value)) != "<class 'PIL.TiffImagePlugin.IFDRational'>":
                        exif_dict[str(tag)] = value
                    elif str(type(value)) == "<class 'PIL.TiffImagePlugin.IFDRational'>":
                        exif_dict[str(tag)] = float(value)
                        
                    if tag == 'Orientation':
                        metadata.camera_orientation = int(value)
                        
                metadata.exif = exif_dict
        except Exception as e:
            pass # Fallback to OpenCV if PIL fails
            
        # OpenCV for histogram and brightness
        nparr = np.frombuffer(file_bytes, np.uint8)
        img_cv = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img_cv is not None:
            gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
            metadata.brightness = float(np.mean(gray))
            
            # YCrCb for luminance
            ycrcb = cv2.cvtColor(img_cv, cv2.COLOR_BGR2YCrCb)
            metadata.average_luminance = float(np.mean(ycrcb[:,:,0]))
            
            # Simple histogram (R,G,B)
            hist_dict = {}
            colors = ('b', 'g', 'r')
            for i, col in enumerate(colors):
                hist = cv2.calcHist([img_cv], [i], None, [8], [0, 256]) # 8 bins for compactness
                hist_dict[col] = [float(v) for v in hist.flatten()]
            metadata.color_histogram = hist_dict
            
            if not metadata.width:
                metadata.height, metadata.width, _ = img_cv.shape
                metadata.resolution = metadata.width * metadata.height
                
        return metadata
