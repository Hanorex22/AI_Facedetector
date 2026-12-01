import os
from typing import List, Dict, Any
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Spectacle Advisor API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-production-quality-spectacle-key-change-in-prod-78921")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 # 24 hours
    ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "1287")
    ADMIN_PASSWORD_HASH: str = os.getenv("ADMIN_PASSWORD_HASH", "")
    
    # Database: Supports SQLite (aiosqlite) locally out-of-the-box and PostgreSQL (asyncpg/psycopg) in Docker/Prod
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./spectacle_advisor.db")
    
    # Redis Cache (Optional)
    REDIS_URL: str = os.getenv("REDIS_URL", "")
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "*"
    ]
    
    # Storage
    STORAGE_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../storage"))
    MAX_UPLOAD_SIZE_BYTES: int = 15 * 1024 * 1024 # 15 MB
    
    # Recommendation Weights
    WEIGHT_FACE_SHAPE: float = 0.30
    WEIGHT_PROPORTION: float = 0.20
    WEIGHT_SIZE: float = 0.15
    WEIGHT_EYEBROW: float = 0.10
    WEIGHT_SKIN_TONE: float = 0.10
    WEIGHT_CONTRAST: float = 0.10
    WEIGHT_STYLE: float = 0.05

    def get_recommendation_weights(self) -> Dict[str, float]:
        return {
            "faceShape": self.WEIGHT_FACE_SHAPE,
            "proportion": self.WEIGHT_PROPORTION,
            "size": self.WEIGHT_SIZE,
            "eyebrow": self.WEIGHT_EYEBROW,
            "skinTone": self.WEIGHT_SKIN_TONE,
            "contrast": self.WEIGHT_CONTRAST,
            "style": self.WEIGHT_STYLE
        }

    class Config:
        case_sensitive = True
        env_file = ".env"
        extra = "ignore"

settings = Settings()
