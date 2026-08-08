"""Application configuration loaded from environment variables."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Settings loaded from .env file and environment variables."""

    gemini_api_key: str
    gemini_model: str = "gemini-3.5-flash"

    # Stage 2 — GitHub integration (optional for now)
    github_token: str = ""
    github_webhook_secret: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
