from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Data Pipeline API"
    debug: bool = False
    database_url: str = f"sqlite:///{PROJECT_ROOT / 'data' / 'pipeline.db'}"

    llm_provider: str = "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash-lite"

    telegram_api_id: str = ""
    telegram_api_hash: str = ""

    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "pipeline-demo/1.0"

    @property
    def has_telegram_creds(self) -> bool:
        return bool(self.telegram_api_id and self.telegram_api_hash)

    @property
    def has_reddit_creds(self) -> bool:
        return bool(
            self.reddit_client_id
            and self.reddit_client_secret
            and self.reddit_user_agent
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
