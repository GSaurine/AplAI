from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="APLAI_", extra="ignore")

    db_path: Path = Path(".aplai/aplai.db")
    master_key_path: Path = Path(".aplai/secret.key")
    master_key: str | None = None
    uploads_dir: Path = Path(".aplai/uploads")

    send_delay_minutes: int = 15
    daily_send_limit: int = 25
    per_domain_cooldown_minutes: int = 60

    # Bootstrap-only env vars for AI providers / job sources; unprefixed
    # since they're shared conventions (e.g. ANTHROPIC_API_KEY). Once a
    # value is saved via the Settings UI it lives encrypted in the DB and
    # takes precedence over these.
    anthropic_api_key: str | None = Field(default=None, validation_alias="ANTHROPIC_API_KEY")
    openai_api_key: str | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    ollama_base_url: str = Field(default="http://localhost:11434", validation_alias="OLLAMA_BASE_URL")
    adzuna_app_id: str | None = Field(default=None, validation_alias="ADZUNA_APP_ID")
    adzuna_app_key: str | None = Field(default=None, validation_alias="ADZUNA_APP_KEY")


@lru_cache
def get_settings() -> Settings:
    return Settings()
