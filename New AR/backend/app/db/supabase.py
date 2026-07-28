import logging
from supabase import create_client, Client
from app.core.config import settings

logger = logging.getLogger(__name__)

class SupabaseClientManager:
    _client: Client = None

    @classmethod
    def get_client(cls) -> Client:
        if cls._client is None:
            if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
                logger.warning("Supabase credentials not configured. DB connections will fail.")
                return None
                
            cls._client = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_SERVICE_ROLE_KEY
            )
            logger.info("Supabase client initialized.")
        return cls._client

def get_db() -> Client:
    """Dependency to get Supabase client."""
    client = SupabaseClientManager.get_client()
    if not client:
        raise Exception("Database not configured")
    return client
