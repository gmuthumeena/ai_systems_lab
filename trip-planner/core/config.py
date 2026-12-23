"""Settings, read from environment variables or the .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # Without hide_input_in_errors, a missing LLM_MODEL would print the API key.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True)

    # SecretStr keeps the key out of logs and error messages.
    # GEMINI_API_KEY is the old name, still accepted.
    llm_api_key: SecretStr = Field(
        min_length=1, validation_alias=AliasChoices("llm_api_key", "gemini_api_key")
    )
    llm_model: str = Field(min_length=1)
    llm_base_url: str = Field(
        default="https://generativelanguage.googleapis.com/v1beta/openai/", min_length=1
    )
    llm_timeout_seconds: int = Field(default=60, ge=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
