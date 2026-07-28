import os
import uuid
import cv2
import json
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from app.models.scene import Scene
from app.services.cache_manager import CacheManager
from app.core.config import settings
from app.services.storage import to_static_url
from app.services.storage import resolve_local_path

class ExportEngine:
    """
    Handles generation of final renders with watermarks, EXIF metadata, and multiple formats.
    """
    def __init__(self):
        self.cache_manager = CacheManager()
        self.export_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "exports")
        os.makedirs(self.export_dir, exist_ok=True)
        
    async def generate_export(self, scene: Scene, format: str = "png", watermark_text: str = None, quality: int = 95, dpi: int = 300) -> str:
        img_path = resolve_local_path(scene.composite_results.final_image_path)
        if not os.path.exists(img_path):
            raise FileNotFoundError("Rendered image not found")
            
        # We use PIL for easier metadata and watermarking
        img = Image.open(img_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
            
        if watermark_text:
            img = self._apply_watermark(img, watermark_text)
            
        export_id = str(uuid.uuid4())
        filename = f"{scene.id}_{export_id}.{format.lower()}"
        out_path = os.path.join(self.export_dir, filename)
        
        # Prepare metadata
        metadata = {
            "SceneID": scene.id,
            "Renderer": "SR Marble AI Platform",
            "HistoryIndex": str(scene.current_history_index)
        }
        
        if format.lower() == "png":
            meta = PngImagePlugin.PngInfo()
            for k, v in metadata.items():
                meta.add_text(k, v)
            img.save(out_path, format="PNG", pnginfo=meta, dpi=(dpi, dpi))
        elif format.lower() == "jpeg" or format.lower() == "jpg":
            # For EXIF in JPEG, piexif would be better, but we can write basic Pillow info
            img.save(out_path, format="JPEG", quality=quality, dpi=(dpi, dpi))
        elif format.lower() == "pdf":
            img.save(out_path, format="PDF", resolution=dpi)
        else:
            raise ValueError(f"Unsupported export format: {format}")
            
        return to_static_url(out_path)
        
    def _apply_watermark(self, img: Image.Image, text: str) -> Image.Image:
        # Simple text watermark in bottom right corner
        draw = ImageDraw.Draw(img)
        w, h = img.size
        # Fallback to default PIL font if no custom font
        font = ImageFont.load_default()
        
        # Estimate text bounding box
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        
        margin = 20
        x = w - tw - margin
        y = h - th - margin
        
        # Draw semi-transparent background box
        # Pillow draw.rectangle doesn't support alpha directly on RGB unless we use RGBA mode
        overlay = Image.new('RGBA', img.size, (255, 255, 255, 0))
        draw_overlay = ImageDraw.Draw(overlay)
        draw_overlay.rectangle([x-5, y-5, x+tw+5, y+th+5], fill=(0, 0, 0, 128))
        draw_overlay.text((x, y), text, font=font, fill=(255, 255, 255, 200))
        
        img = img.convert('RGBA')
        img = Image.alpha_composite(img, overlay)
        return img.convert('RGB')
