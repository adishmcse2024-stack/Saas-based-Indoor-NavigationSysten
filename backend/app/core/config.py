from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-Powered Indoor Navigation & Location Intelligence Platform"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = "postgresql://postgres:password123@localhost:5432/indoor_nav"
    SECRET_KEY: str = "supersecretkeychangeinproduction123456789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Firebase settings (configured dynamically or through files)
    FIREBASE_CREDENTIALS_PATH: Optional[str] = None
    
    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()
