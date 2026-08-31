"""应用配置 - 环境变量管理"""
from pydantic_settings import BaseSettings
from typing import List

# 通过 python-dotenv 加载 .env 文件到 os.environ
# find_dotenv 自动向上搜索目录树，确保无论从哪个目录启动都能找到 .env
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "CreatVault"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # 数据库
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/creatvault"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT
    SECRET_KEY: str = "change-me-in-production-use-a-random-secret"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # 文件存储
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 0  # 0 = 无上限
    ALLOWED_MIME_TYPES: List[str] = [
        "image/jpeg", "image/png", "image/gif", "image/webp", "image/svg+xml",
        "video/mp4", "video/webm", "video/quicktime",
        "audio/mpeg", "audio/wav", "audio/ogg",
        "application/pdf",
        "application/zip", "application/x-zip-compressed", "application/x-rar-compressed",
    ]

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # 存储配额 (MB)
    DEFAULT_STORAGE_QUOTA_MB: int = 51200  # 50 GB

    # 分页
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = {"case_sensitive": True}


settings = Settings()
