import logging
import sys
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Tile Visualizer Backend"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    
    # Secrets
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    AI_API_BEARER_TOKEN: str = ""

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000", "http://127.0.0.1:3000"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Storage
    STORAGE_PROVIDER: str = "local" # 'local' or 'supabase'
    LOCAL_STORAGE_DIR: str = "../tmp/storage"
    TILES_DIR: str = "./frontend/public/tiles"
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

settings = Settings()

# Validate production requirements
if settings.ENVIRONMENT == "production":
    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        logging.critical("Missing required Supabase configuration in production environment.")
        sys.exit(1)
    if not settings.AI_API_BEARER_TOKEN:
        logging.critical("Missing required AI_API_BEARER_TOKEN in production environment.")
        sys.exit(1)
    if settings.STORAGE_PROVIDER != "supabase":
        logging.warning("STORAGE_PROVIDER is not set to 'supabase' in production.")
