import abc
import os
import logging
from app.core.config import settings


logger = logging.getLogger(__name__)

class StorageProvider(abc.ABC):
    @abc.abstractmethod
    async def upload_file(self, bucket: str, path: str, file_bytes: bytes, content_type: str) -> str:
        """Uploads a file and returns its URL."""
        pass
    
    @abc.abstractmethod
    async def delete_file(self, bucket: str, path: str) -> bool:
        pass

class LocalStorageProvider(StorageProvider):
    def __init__(self):
        self.base_dir = os.path.abspath(settings.LOCAL_STORAGE_DIR)
        os.makedirs(self.base_dir, exist_ok=True)
        
    async def upload_file(self, bucket: str, path: str, file_bytes: bytes, content_type: str) -> str:
        bucket_dir = os.path.join(self.base_dir, bucket)
        
        file_path = os.path.join(bucket_dir, path)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, "wb") as f:
            f.write(file_bytes)
            
        logger.debug(f"Saved file locally at {file_path}")
        return f"/static/{bucket}/{path}"
        
    async def delete_file(self, bucket: str, path: str) -> bool:
        file_path = os.path.join(self.base_dir, bucket, path)
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False

class SupabaseStorageProvider(StorageProvider):
    # This will be fully implemented in Phase 3/4 when we connect Supabase client
    async def upload_file(self, bucket: str, path: str, file_bytes: bytes, content_type: str) -> str:
        logger.warning("Supabase storage upload not yet implemented.")
        # Placeholder for actual supabase logic
        return f"https://mock-supabase.com/storage/v1/object/public/{bucket}/{path}"
        
    async def delete_file(self, bucket: str, path: str) -> bool:
        return True

def get_storage_provider() -> StorageProvider:
    if settings.STORAGE_PROVIDER == "supabase":
        return SupabaseStorageProvider()
    return LocalStorageProvider()

storage_client = get_storage_provider()

def resolve_local_path(url: str) -> str:
    """Resolves a static URL or generic path to an absolute system path for OpenCV."""
    if not url:
        return ""
    # Strip any file:// prefix if somehow still present
    if url.startswith("file://"):
        url = url[7:]
    
    # If it's our static route, map it back to the local storage dir
    if url.startswith("/static/"):
        rel_path = url[len("/static/"):]
        abs_path = os.path.join(os.path.abspath(settings.LOCAL_STORAGE_DIR), rel_path)
        return abs_path
        
    if url.startswith("/tiles/"):
        rel_path = url[len("/tiles/"):]
        abs_path = os.path.join(os.path.abspath(settings.TILES_DIR), rel_path)
        return abs_path
        
    return url


def to_static_url(abs_path: str) -> str:
    """Converts an absolute filesystem path back to a /static/ URL that can be served by FastAPI."""
    if not abs_path:
        return ""
    # Strip file:// prefix if present
    if abs_path.startswith("file://"):
        abs_path = abs_path[7:]
    
    # Normalize to forward slashes for comparison
    storage_root = os.path.abspath(settings.LOCAL_STORAGE_DIR).replace("\\", "/")
    normalized = os.path.abspath(abs_path).replace("\\", "/")
    
    if normalized.startswith(storage_root):
        rel = normalized[len(storage_root):]
        if not rel.startswith("/"):
            rel = "/" + rel
        return f"/static{rel}"
    
    # If it's already a /static/ URL, return as-is
    if abs_path.startswith("/static/"):
        return abs_path
        
    # Fallback: return as-is (shouldn't happen in normal flow)
    logger.warning(f"to_static_url: path not under storage root: {abs_path}")
    return abs_path

