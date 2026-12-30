from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Values come from the .env file in the project root, or from the environment."""

    model_config = SettingsConfigDict(
        env_file=ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    supabase_url: str = Field(min_length=1)
    supabase_publishable_key: str = Field(min_length=1)
    database_url: str = Field(min_length=1)
    # Optional. Without it GitHub allows 60 questions an hour for everyone together.
    github_token: str = ""
    # Optional. The GitHub App that lets a student share private repositories, read-only.
    # The key is the name of the .pem file, in the project folder or with its full path.
    github_app_id: str = ""
    github_app_name: str = ""
    github_app_key: str = ""
    # Optional. Without a key, everything that needs AI falls back to fixed rules.
    ai_base_url: str = "https://api.groq.com/openai/v1"
    ai_model: str = "openai/gpt-oss-120b"
    ai_api_key: str = ""
    # Optional. Contests are only collected when both are filled in.
    clist_username: str = ""
    clist_api_key: str = ""
    # The public page with Adzuna jobs. Off by default, because a new account has only 25 calls.
    adzuna_live: bool = False
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    # How long the lists of open jobs and opportunities stay in memory. 0 in tests.
    keep_lists_seconds: int = 60
    # Off in tests, so they never call other websites.
    collect_jobs: bool = True

    @field_validator("supabase_url")
    @classmethod
    def no_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, value: str) -> str:
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value

    @property
    def auth_issuer(self) -> str:
        return f"{self.supabase_url}/auth/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
