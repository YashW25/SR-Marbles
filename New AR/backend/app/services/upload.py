import hashlib
from typing import Tuple
from app.core.exceptions import DomainException
from app.services.storage import storage_client

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "image/webp"]

async def process_upload(file_bytes: bytes, content_type: str) -> Tuple[str, str]:
    """
    Validates and uploads an image.
    Returns (image_hash, image_url).
    """
    # Size validation
    if len(file_bytes) > MAX_FILE_SIZE:
        raise DomainException(
            code="FILE_TOO_LARGE",
            message="Image exceeds 5MB limit.",
            status_code=413
        )
        
    # MIME type validation (from header)
    if content_type not in ALLOWED_MIME_TYPES:
        raise DomainException(
            code="INVALID_FILE_TYPE",
            message="Only JPEG, PNG, and WebP are allowed.",
            status_code=415
        )
        
    # Content-based format validation via magic bytes
    img_format = None
    if file_bytes.startswith(b'\xFF\xD8\xFF'):
        img_format = "jpeg"
    elif file_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
        img_format = "png"
    elif file_bytes.startswith(b'RIFF') and file_bytes[8:12] == b'WEBP':
        img_format = "webp"
        
    if not img_format:
        raise DomainException(
            code="INVALID_IMAGE_CONTENT",
            message="File content does not match allowed image formats.",
            status_code=415
        )
        
    # Generate hash for the first 100KB (or entire file if smaller)
    hash_chunk = file_bytes[:102400]
    image_hash = hashlib.sha256(hash_chunk).hexdigest()
    
    # Extension mapping
    ext = "jpg" if img_format == "jpeg" else img_format
    filename = f"{image_hash}.{ext}"
    
    # Upload
    url = await storage_client.upload_file("user_uploads", filename, file_bytes, content_type)
    
    return image_hash, url
