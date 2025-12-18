"""Application configuration."""

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 获取项目根目录
_BASE_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _BASE_DIR / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API settings
    api_title: str = "Video Download API"
    api_version: str = "1.0.0"
    debug: bool = False

    # Tencent Cloud COS settings
    cos_secret_id: str = ""
    cos_secret_key: str = ""
    cos_region: str = "ap-guangzhou"
    cos_bucket: str = ""

    # Download settings
    download_dir: str = "/tmp/downloads"
    max_file_size_mb: int = 2048  # 2GB max


settings = Settings()
