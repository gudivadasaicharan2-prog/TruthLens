from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "sqlite:///./truthlens.db"
    SECRET_KEY: str = "supersecretjwtkey123"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    UPLOAD_DIR: str = "./uploads"
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001"
    GOOGLE_CLIENT_ID: str = ""
    NEWS_API_KEY: str = ""
    GNEWS_API_KEY: str = ""
    HF_TOKEN: str = ""
    
    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]


settings = Settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
