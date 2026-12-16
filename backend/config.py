from functools import lru_cache
from pathlib import Path
from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE_PATH = Path(__file__).resolve().parents[1] / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite+aiosqlite:///./aiva.db"
    firebase_cred_path: str = "secrets/firebase-service-account.json"

    # Required: app refuses to start if missing from .env / prod env vars
    livekit_internal_url: str = Field(
        validation_alias=AliasChoices(
            "LIVEKIT_INTERNAL_URL",
            "LIVEKIT_API_URL",
            "LIVEKIT_URL"
        )
    )
    livekit_public_url: str = Field(
        validation_alias=AliasChoices(
            "LIVEKIT_PUBLIC_URL",
            "LIVEKIT_WS_URL"
        )
    )
    livekit_api_key: str
    livekit_api_secret: SecretStr

    google_web_client_id: str
    google_web_client_secret: SecretStr
    google_cloud_project_id: str
    google_api_key: SecretStr

    gmail_mcp_url: str = "https://gmailmcp.googleapis.com/mcp/v1"
    livekit_docs_mcp_url: str = "https://docs.livekit.io/mcp"


@lru_cache
def get_settings() -> Settings:
    return Settings()