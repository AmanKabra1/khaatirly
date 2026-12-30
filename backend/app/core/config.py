from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_JWT_SECRET = "local-dev-secret-change-before-deploying"
LOCAL_PUBLISH_SECRET = "local-publish-secret"


class Settings(BaseSettings):
    """Values come from environment variables or backend/.env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://khaatirly_app:local_app_pw@127.0.0.1:5440/khaatirly"
    migration_database_url: str = (
        "postgresql+psycopg://khaatirly_owner:local_owner_pw@127.0.0.1:5440/khaatirly"
    )
    cors_origins: list[str] = ["http://localhost:5173"]
    environment: str = "local"
    jwt_secret: str = LOCAL_JWT_SECRET
    hub_url: str = "http://127.0.0.1:8787"
    hub_publish_secret: str = LOCAL_PUBLISH_SECRET
    # Optional. Without a key the menu scanner uses the free reader in the browser.
    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.8-27b"
    anthropic_api_key: str = ""
    menu_ai_model: str = "claude-opus-5-6"

    @model_validator(mode="after")
    def no_local_secrets_outside_local(self) -> "Settings":
        if self.environment != "local" and (
            self.jwt_secret == LOCAL_JWT_SECRET or self.hub_publish_secret == LOCAL_PUBLISH_SECRET
        ):
            raise ValueError("set JWT_SECRET and HUB_PUBLISH_SECRET before deploying")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
